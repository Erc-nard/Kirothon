import json
import logging
import os

logger = logging.getLogger(__name__)


def create_dependencies():
    from src.messenger_gateway import MessengerGateway
    from src.mcp_server import MCPServer
    from src.nlp_engine import NLPEngine
    from src.scheduler import Scheduler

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
    nlp_engine = NLPEngine(llm_client=None)
    mcp_server = MCPServer(gateway=gateway, nlp_engine=nlp_engine, scheduler=scheduler)

    return gateway, mcp_server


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
    try:
        body = json.loads(event.get("body", "{}"))
    except json.JSONDecodeError:
        body = {}

    platform = event.get("pathParameters", {}).get("platform") or body.get("platform", "slack")
    payload = body.get("payload", body)

    gateway, mcp_server = create_dependencies()

    message = gateway.receive_message(platform, payload)
    response_text = mcp_server.handle_message(message)

    gateway.send_message(message.user_id, platform, response_text)

    return {
        "statusCode": 200,
        "body": json.dumps({"status": "ok", "response": response_text}),
    }