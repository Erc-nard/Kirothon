import json
import logging
import os

logger = logging.getLogger(__name__)


def create_dependencies():
    from src.messenger_gateway import MessengerGateway
    from src.notification_service import NotificationService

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
    notification_service = NotificationService(gateway=gateway)

    return notification_service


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


def lambda_handler(event, context):
    detail = event.get("detail", {})

    user_id = detail.get("user_id")
    task_id = detail.get("task_id")
    notification_type = detail.get("notification_type", "start")

    if not user_id or not task_id:
        logger.error("Missing user_id or task_id in event")
        return {"statusCode": 400, "body": json.dumps({"error": "Missing required fields"})}

    notification_service = create_dependencies()

    from src.models import Task, TimeSlot, PlacedTask
    from datetime import datetime

    task = Task(id=task_id, name=detail.get("task_name", "Task"))
    time_slot = TimeSlot(
        start=datetime.fromisoformat(detail.get("start_time")) if detail.get("start_time") else datetime.now(),
        end=datetime.fromisoformat(detail.get("end_time")) if detail.get("end_time") else datetime.now(),
    )
    placed_task = PlacedTask(
        task=task,
        time_slot=time_slot,
        user_id=user_id,
    )

    if notification_type == "start":
        result = notification_service.send_start_notification(placed_task)
    elif notification_type == "end":
        result = notification_service.send_end_notification(placed_task)
    elif notification_type == "incomplete":
        result = notification_service.send_incomplete_notification(placed_task)
    else:
        return {"statusCode": 400, "body": json.dumps({"error": "Invalid notification_type"})}

    return {
        "statusCode": 200 if result.success else 500,
        "body": json.dumps({"success": result.success, "error": result.error}),
    }