# Feature: ai-scheduler-agent, Unit Tests for Messenger Gateway

from unittest.mock import MagicMock
import pytest

from src.messenger_gateway import MessengerGateway
from src.models import Message, MessengerPlatform, SendResult


class TestMessengerGateway:
    """Messenger Gateway 단위 테스트"""

    def test_receive_message_returns_message_object(self):
        """Req 6.2: receive_message 시 Message 객체 반환 검증"""
        gateway = MessengerGateway()
        payload = {
            "user_id": "user123",
            "content": "테스트 메시지"
        }

        message = gateway.receive_message("slack", payload)

        assert isinstance(message, Message)
        assert message.user_id == "user123"
        assert message.content == "테스트 메시지"
        assert message.platform == MessengerPlatform.SLACK

    def test_send_message_calls_client_send(self):
        """Req 6.3: send_message 시 client.send 호출 검증 (Mock)"""
        mock_client = MagicMock()
        mock_client.send.return_value = "msg_123"
        gateway = MessengerGateway(clients={"slack": mock_client})

        result = gateway.send_message("user123", "slack", "테스트 내용")

        mock_client.send.assert_called_once_with("user123", "테스트 내용")
        assert result.success is True

    def test_retry_connection_on_failure(self):
        """Req 6.5: 연결 실패 시 max_retries만큼 재시도 후 SendResult(success=False) 반환"""
        mock_client = MagicMock()
        mock_client.send.side_effect = [Exception("Connection error")] * 3
        gateway = MessengerGateway(clients={"slack": mock_client}, max_retries=3)

        result = gateway.send_message("user123", "slack", "테스트")

        assert mock_client.send.call_count == 3
        assert result.success is False
        assert result.error is not None

    def test_send_message_no_client_returns_error(self):
        """클라이언트 없으면 오류 반환"""
        gateway = MessengerGateway()

        result = gateway.send_message("user123", "slack", "테스트")

        assert result.success is False
        assert "No client" in result.error