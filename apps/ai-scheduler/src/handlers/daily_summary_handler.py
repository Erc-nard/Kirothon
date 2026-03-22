import json
import logging
import os

logger = logging.getLogger(__name__)


def create_dependencies():
    from src.messenger_gateway import MessengerGateway
    from src.scheduler import Scheduler
    from src.daily_summary_service import DailySummaryService
    from src.weather_service import WeatherService

    mock_mode = os.environ.get("MOCK_MODE", "false").lower() == "true"

    clients = {}
    if not mock_mode:
        slack_token = os.environ.get("SLACK_BOT_TOKEN")
        discord_token = os.environ.get("DISCORD_BOT_TOKEN")
        telegram_token = os.environ.get("TELEGRAM_BOT_TOKEN")

        if slack_token:
            clients["slack"] = _create_slack_client(slack_token)
        if discord_token:
            clients["discord"] = _create_discord_client(discord_token)
        if telegram_token:
            clients["telegram"] = _create_telegram_client(telegram_token)

    gateway = MessengerGateway(clients=clients)
    scheduler = Scheduler()

    weather_service = None
    weather_api_key = os.environ.get("WEATHER_API_KEY")
    if weather_api_key:
        weather_service = _create_weather_service(weather_api_key)

    daily_summary_service = DailySummaryService(
        scheduler=scheduler,
        gateway=gateway,
        weather_service=weather_service,
    )

    return daily_summary_service, scheduler


def _create_slack_client(token):
    class SlackClient:
        def send(self, user_id, content):
            import requests
            url = "https://slack.com/api/chat.postMessage"
            headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
            data = {"channel": user_id, "text": content}
            resp = requests.post(url, headers=headers, json=data, timeout=10)
            return resp.json().get("ts", "")

    return SlackClient()


def _create_discord_client(token):
    class DiscordClient:
        def send(self, user_id, content):
            import requests
            url = f"https://discord.com/api/v10/channels/{user_id}/messages"
            headers = {"Authorization": f"Bot {token}", "Content-Type": "application/json"}
            data = {"content": content}
            resp = requests.post(url, headers=headers, json=data, timeout=10)
            return resp.json().get("id", "")

    return DiscordClient()


def _create_telegram_client(token):
    class TelegramClient:
        def send(self, user_id, content):
            import requests
            url = f"https://api.telegram.org/bot{token}/sendMessage"
            data = {"chat_id": user_id, "text": content}
            resp = requests.post(url, json=data, timeout=10)
            return resp.json().get("result", {}).get("message_id", "")

    return TelegramClient()


def _create_weather_service(api_key):
    class WeatherAPIClient:
        def get_weather(self, location, target_date):
            import requests
            url = f"https://api.openweathermap.org/data/2.5/weather"
            params = {"q": location, "appid": api_key, "units": "metric"}
            resp = requests.get(url, params=params, timeout=10)
            data = resp.json()
            return {
                "temperature": data["main"]["temp"],
                "feels_like": data["main"]["feels_like"],
                "condition": data["weather"][0]["main"],
                "precipitation_probability": data.get("rain", {}).get("1h", 0),
            }

    class LLMClient:
        def complete(self, prompt):
            return "날씨에 맞는 옷차림을 추천드립니다."

    return WeatherService(weather_api_client=WeatherAPIClient(), llm_client=LLMClient())


def lambda_handler(event, context):
    detail = event.get("detail", {})

    user_id = detail.get("user_id")
    date_str = detail.get("date")

    if not user_id:
        logger.error("Missing user_id in event")
        return {"statusCode": 400, "body": json.dumps({"error": "Missing user_id"})}

    from datetime import date
    target_date = date.fromisoformat(date_str) if date_str else date.today()

    daily_summary_service, scheduler = create_dependencies()

    summary = daily_summary_service.generate_summary(user_id, target_date)
    result = daily_summary_service.send_summary(user_id, summary)

    return {
        "statusCode": 200 if result.success else 500,
        "body": json.dumps({"success": result.success, "error": result.error}),
    }