import logging
from typing import Optional

from src.models import Message, MessengerPlatform, SendResult

logger = logging.getLogger(__name__)


class MessengerGateway:
    """멀티 메신저 양방향 통신 게이트웨이"""

    def __init__(self, clients: Optional[dict] = None, max_retries: int = 3):
        self._clients = clients or {}
        self._max_retries = max_retries

    def receive_message(self, platform: str, payload: dict) -> Message:
        p = MessengerPlatform(platform)
        return Message(
            user_id=payload.get("user_id", ""),
            platform=p,
            content=payload.get("content", ""),
        )

    def send_message(self, user_id: str, platform: str, content: str) -> SendResult:
        client = self._clients.get(platform)
        if not client:
            logger.error("No client for platform %s", platform)
            return SendResult(success=False, error=f"No client for {platform}")
        return self.retry_connection(platform, lambda: client.send(user_id, content))

    def retry_connection(self, platform: str, action=None, max_retries: int = None) -> SendResult:
        retries = max_retries if max_retries is not None else self._max_retries
        last_error = None
        for attempt in range(retries):
            try:
                if action:
                    result = action()
                    return SendResult(success=True, message_id=str(result))
                return SendResult(success=True)
            except Exception as e:
                last_error = str(e)
                logger.warning("Connection attempt %d failed for %s: %s", attempt + 1, platform, e)
        logger.error("All %d retries failed for %s: %s", retries, platform, last_error)
        return SendResult(success=False, error=last_error)
