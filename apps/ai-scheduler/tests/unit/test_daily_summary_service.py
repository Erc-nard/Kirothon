# Feature: ai-scheduler-agent, Daily Summary Service Unit Tests

import unittest
from unittest.mock import MagicMock, patch
from datetime import date, datetime, timedelta

from src.models import DailySummary, FixedSchedule, PlacedTask, Task, TimeSlot, SendResult
from src.daily_summary_service import DailySummaryService
from src.scheduler import Scheduler
from src.messenger_gateway import MessengerGateway


class TestDailySummaryService(unittest.TestCase):
    """Daily Summary Service 단위 테스트"""

    def setUp(self):
        self.scheduler = MagicMock(spec=Scheduler)
        self.gateway = MagicMock(spec=MessengerGateway)
        self.weather_service = MagicMock()
        self.service = DailySummaryService(self.scheduler, self.gateway, self.weather_service)

    def test_generate_summary_returns_daily_summary(self):
        """generate_summary가 DailySummary 객체를 반환하는지 검증"""
        target_date = date(2024, 3, 22)
        self.scheduler._schedules = {"user123": []}
        self.scheduler.get_placed_tasks.return_value = []

        summary = self.service.generate_summary("user123", target_date)

        self.assertIsInstance(summary, DailySummary)
        self.assertEqual(summary.user_id, "user123")
        self.assertEqual(summary.date, target_date)

    def test_generate_summary_with_fixed_schedules(self):
        """고정 일정이 있을 때 fixed_schedules에 포함되는지 검증"""
        target_date = date(2024, 3, 22)
        fixed = FixedSchedule(
            id="fs1",
            name="Meeting",
            start_time=datetime(2024, 3, 22, 10, 0),
            end_time=datetime(2024, 3, 22, 11, 0),
            is_active=True,
        )
        self.scheduler._schedules = {"user123": [fixed]}
        self.scheduler.get_placed_tasks.return_value = []

        summary = self.service.generate_summary("user123", target_date)

        self.assertEqual(len(summary.fixed_schedules), 1)
        self.assertEqual(summary.fixed_schedules[0].name, "Meeting")

    def test_generate_summary_with_placed_tasks(self):
        """배치된 작업이 있을 때 placed_tasks에 포함되는지 검증"""
        target_date = date(2024, 3, 22)
        task = Task(name="Task1", duration=timedelta(hours=1))
        placed = PlacedTask(
            task=task,
            time_slot=TimeSlot(
                start=datetime(2024, 3, 22, 14, 0),
                end=datetime(2024, 3, 22, 15, 0),
            ),
            user_id="user123",
            date=target_date,
        )
        self.scheduler._schedules = {"user123": []}
        self.scheduler.get_placed_tasks.return_value = [placed]

        summary = self.service.generate_summary("user123", target_date)

        self.assertEqual(len(summary.placed_tasks), 1)
        self.assertEqual(summary.placed_tasks[0].task.name, "Task1")

    def test_generate_summary_with_weather(self):
        """날씨 정보가 있을 때 weather_info와 clothing_recommendation이 포함되는지 검증"""
        from src.models import WeatherInfo
        target_date = date(2024, 3, 22)
        self.scheduler._schedules = {"user123": []}
        self.scheduler.get_placed_tasks.return_value = []

        mock_weather = WeatherInfo(
            location="Seoul",
            date=target_date,
            temperature=20.0,
            feels_like=18.0,
            condition="Cloudy",
            precipitation_probability=30,
        )
        self.weather_service.fetch_weather.return_value = mock_weather
        self.weather_service.recommend_clothing.return_value = " jacket를 추천합니다"

        summary = self.service.generate_summary("user123", target_date)

        self.assertIsNotNone(summary.weather_info)
        self.assertEqual(summary.weather_info.temperature, 20.0)
        self.assertIsNotNone(summary.clothing_recommendation)

    def test_send_summary_calls_gateway(self):
        """send_summary 호출 시 gateway.send_message가 호출되는지 검증"""
        target_date = date(2024, 3, 22)
        summary = DailySummary(
            user_id="user123",
            date=target_date,
            fixed_schedules=[],
            placed_tasks=[],
        )
        self.gateway.send_message.return_value = SendResult(success=True, message_id="msg123")

        result = self.service.send_summary("user123", summary)

        self.gateway.send_message.assert_called_once()
        self.assertTrue(result.success)

    def test_send_summary_includes_weather_in_message(self):
        """send_summary가 날씨 정보를 메시지에 포함하는지 검증"""
        from src.models import WeatherInfo
        target_date = date(2024, 3, 22)
        mock_weather = WeatherInfo(
            location="Seoul",
            date=target_date,
            temperature=25.0,
            feels_like=27.0,
            condition="Sunny",
            precipitation_probability=10,
        )
        summary = DailySummary(
            user_id="user123",
            date=target_date,
            fixed_schedules=[],
            placed_tasks=[],
            weather_info=mock_weather,
            clothing_recommendation="반팔 추천",
        )
        self.gateway.send_message.return_value = SendResult(success=True)

        self.service.send_summary("user123", summary)

        call_args = self.gateway.send_message.call_args
        content = call_args[0][2]
        self.assertIn("Sunny", content)
        self.assertIn("25", content)


if __name__ == "__main__":
    unittest.main()