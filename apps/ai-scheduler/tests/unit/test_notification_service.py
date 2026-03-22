# Feature: ai-scheduler-agent, Unit Tests for Notification Service

from datetime import datetime, date, timedelta
from unittest.mock import MagicMock
import pytest

from src.notification_service import NotificationService
from src.models import PlacedTask, Task, TimeSlot, SendResult


class TestNotificationService:
    """Notification Service 단위 테스트"""

    def _make_task(self, name: str = "테스트 과제") -> PlacedTask:
        task = Task(name=name, duration=timedelta(hours=1))
        time_slot = TimeSlot(
            start=datetime(2024, 1, 15, 10, 0),
            end=datetime(2024, 1, 15, 11, 0)
        )
        return PlacedTask(
            task=task,
            time_slot=time_slot,
            user_id="user123",
            date=date(2024, 1, 15)
        )

    def test_send_start_notification_calls_gateway(self):
        """Req 7.1: send_start_notification 시 gateway.send_message 호출"""
        mock_gateway = MagicMock()
        mock_gateway.send_message.return_value = SendResult(success=True)
        service = NotificationService(gateway=mock_gateway)
        placed_task = self._make_task("시작 알림 테스트")

        result = service.send_start_notification(placed_task)

        mock_gateway.send_message.assert_called_once()
        call_args = mock_gateway.send_message.call_args
        assert call_args[0][0] == "user123"
        assert "시작 알림 테스트" in call_args[0][2]
        assert "10:00" in call_args[0][2]
        assert "11:00" in call_args[0][2]
        assert result.success is True

    def test_send_end_notification_calls_gateway(self):
        """Req 7.2: send_end_notification 시 gateway.send_message 호출"""
        mock_gateway = MagicMock()
        mock_gateway.send_message.return_value = SendResult(success=True)
        service = NotificationService(gateway=mock_gateway)
        placed_task = self._make_task("종료 알림 테스트")

        result = service.send_end_notification(placed_task)

        mock_gateway.send_message.assert_called_once()
        call_args = mock_gateway.send_message.call_args
        assert call_args[0][0] == "user123"
        assert "종료 알림 테스트" in call_args[0][2]
        assert "10:00" in call_args[0][2]
        assert "11:00" in call_args[0][2]
        assert result.success is True

    def test_send_incomplete_notification_calls_gateway(self):
        """Req 7.3: send_incomplete_notification 시 gateway.send_message 호출"""
        mock_gateway = MagicMock()
        mock_gateway.send_message.return_value = SendResult(success=True)
        service = NotificationService(gateway=mock_gateway)
        placed_task = self._make_task("미완료 알림 테스트")

        result = service.send_incomplete_notification(placed_task)

        mock_gateway.send_message.assert_called_once()
        call_args = mock_gateway.send_message.call_args
        assert call_args[0][0] == "user123"
        assert "미완료 알림 테스트" in call_args[0][2]
        assert "10:00" in call_args[0][2]
        assert "11:00" in call_args[0][2]
        assert "완료되지 않았습니다" in call_args[0][2]
        assert result.success is True