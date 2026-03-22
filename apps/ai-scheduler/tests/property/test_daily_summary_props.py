# Feature: ai-scheduler-agent, Property 17: Daily Summary Sorting Invariant
# Feature: ai-scheduler-agent, Property 22: Weather Info Present on Success
# Feature: ai-scheduler-agent, Property 23: Daily Summary Works Without Weather

from datetime import datetime, date, timedelta
from hypothesis import given, settings, strategies as st
import unittest
from unittest.mock import MagicMock

from src.models import DailySummary, FixedSchedule, PlacedTask, Task, TimeSlot, WeatherInfo
from src.daily_summary_service import DailySummaryService
from src.scheduler import Scheduler
from src.messenger_gateway import MessengerGateway


fixed_schedule_st = st.builds(
    FixedSchedule,
    id=st.text(min_size=1, max_size=20),
    name=st.text(min_size=1, max_size=30),
    start_time=st.datetimes(min_value=datetime(2020, 1, 1, 0, 0), max_value=datetime(2030, 12, 31, 23, 59)),
    end_time=st.datetimes(min_value=datetime(2020, 1, 1, 0, 0), max_value=datetime(2030, 12, 31, 23, 59)),
    is_active=st.booleans(),
)

task_st = st.builds(
    Task,
    id=st.text(min_size=1, max_size=20),
    name=st.text(min_size=1, max_size=30),
    duration=st.integers(min_value=15, max_value=480).map(lambda m: timedelta(minutes=m)),
)

time_slot_st = st.builds(
    TimeSlot,
    start=st.datetimes(min_value=datetime(2020, 1, 1, 0, 0), max_value=datetime(2030, 12, 31, 23, 59)),
    end=st.datetimes(min_value=datetime(2020, 1, 1, 0, 0), max_value=datetime(2030, 12, 31, 23, 59)),
)

placed_task_st = st.builds(
    PlacedTask,
    task=task_st,
    time_slot=time_slot_st,
    user_id=st.text(min_size=1, max_size=20),
    date=st.dates(min_value=date(2020, 1, 1), max_value=date(2030, 12, 31)),
)


def _valid_time_range(dt):
    return datetime(2020, 1, 1, 0, 0) <= dt <= datetime(2030, 12, 31, 23, 59)


def _valid_time_slot(ts):
    return ts.start <= ts.end


fixed_schedule_st_valid = fixed_schedule_st.filter(
    lambda fs: _valid_time_range(fs.start_time) and _valid_time_range(fs.end_time) and fs.start_time <= fs.end_time
)

time_slot_st_valid = time_slot_st.filter(_valid_time_slot)

placed_task_st_valid = st.builds(
    PlacedTask,
    task=task_st,
    time_slot=time_slot_st_valid,
    user_id=st.text(min_size=1, max_size=20),
    date=st.dates(min_value=date(2020, 1, 1), max_value=date(2030, 12, 31)),
)


@settings(max_examples=100)
@given(fixed_schedules=st.lists(fixed_schedule_st_valid, min_size=0, max_size=10),
       placed_tasks=st.lists(placed_task_st_valid, min_size=0, max_size=10))
def test_daily_summary_sorting(fixed_schedules, placed_tasks):
    """Property 17: fixed_schedules와 placed_tasks가 시작 시간 기준 오름차순 정렬"""
    # Use DailySummaryService.generate_summary to get sorted data
    scheduler = MagicMock(spec=Scheduler)
    gateway = MagicMock(spec=MessengerGateway)
    weather_service = MagicMock()
    service = DailySummaryService(scheduler, gateway, weather_service)

    target_date = date.today()
    scheduler._schedules = {"test_user": fixed_schedules}
    scheduler.get_placed_tasks.return_value = placed_tasks

    summary = service.generate_summary("test_user", target_date)

    # Check fixed_schedules sorting
    if len(summary.fixed_schedules) > 1:
        for i in range(len(summary.fixed_schedules) - 1):
            assert summary.fixed_schedules[i].start_time <= summary.fixed_schedules[i + 1].start_time

    # Check placed_tasks sorting
    if len(summary.placed_tasks) > 1:
        for i in range(len(summary.placed_tasks) - 1):
            assert summary.placed_tasks[i].time_slot.start <= summary.placed_tasks[i + 1].time_slot.start


class TestWeatherInfoInDailySummary(unittest.TestCase):
    """Property 22, 23: Daily Summary에서 WeatherInfo 처리"""

    def setUp(self):
        self.scheduler = MagicMock(spec=Scheduler)
        self.gateway = MagicMock(spec=MessengerGateway)
        self.weather_service = MagicMock()
        self.service = DailySummaryService(self.scheduler, self.gateway, self.weather_service)
        # Set up scheduler's internal state
        self.scheduler._schedules = {}
        self.scheduler.get_placed_tasks.return_value = []

    def test_weather_info_present_on_success(self):
        """Property 22: Mock weather_api 정상 응답 시 weather_info != None, clothing_recommendation 비어있지 않음"""
        target_date = date.today()
        mock_weather = WeatherInfo(
            location="Seoul",
            date=target_date,
            temperature=25.0,
            feels_like=27.0,
            condition="Sunny",
            precipitation_probability=10,
        )
        self.weather_service.fetch_weather.return_value = mock_weather
        self.weather_service.recommend_clothing.return_value = "반팔과 반바지를 추천합니다"

        summary = self.service.generate_summary("user123", target_date)

        self.assertIsNotNone(summary.weather_info)
        self.assertIsNotNone(summary.clothing_recommendation)
        self.assertNotEqual(summary.clothing_recommendation, "")

    def test_daily_summary_works_without_weather(self):
        """Property 23: Mock weather_api 실패 시 weather_info == None이어도 DailySummary 정상 생성"""
        target_date = date.today()
        self.weather_service.fetch_weather.return_value = None

        summary = self.service.generate_summary("user123", target_date)

        self.assertIsNone(summary.weather_info)
        self.assertIsNone(summary.clothing_recommendation)
        self.assertEqual(summary.user_id, "user123")
        self.assertEqual(summary.date, target_date)


if __name__ == "__main__":
    unittest.main()