# Feature: ai-scheduler-agent, TravelTimeCalculator Unit Tests

from datetime import timedelta
from unittest.mock import MagicMock

from src.travel_time_calculator import TravelTimeCalculator


class MockMapApi:
    def get_duration_minutes(self, origin, destination):
        return 45


def test_has_map_api_with_client():
    """단위 테스트: has_map_api() - map_api_client 있을 때 True"""
    ttc = TravelTimeCalculator(map_api_client=MockMapApi())
    assert ttc.has_map_api() is True


def test_has_map_api_without_client():
    """단위 테스트: has_map_api() - map_api_client 없을 때 False"""
    ttc = TravelTimeCalculator()
    assert ttc.has_map_api() is False


def test_calculate_with_map_api():
    """단위 테스트: map_api 설정 시 map_api.get_duration_minutes 호출"""
    mock_api = MagicMock()
    mock_api.get_duration_minutes.return_value = 45

    ttc = TravelTimeCalculator(map_api_client=mock_api)
    result = ttc.calculate("Office", "Home")

    mock_api.get_duration_minutes.assert_called_once_with("Office", "Home")
    assert result == timedelta(minutes=45)


def test_calculate_without_map_api_uses_default_table():
    """단위 테스트: map_api 미설정 시 default_table 참조"""
    table = {("A", "B"): 20, ("B", "A"): 20}
    ttc = TravelTimeCalculator(default_table=table)

    result = ttc.calculate("A", "B")
    assert result == timedelta(minutes=20)

    # Test reverse direction
    result2 = ttc.calculate("B", "A")
    assert result2 == timedelta(minutes=20)


def test_calculate_same_location_returns_zero():
    """단위 테스트: 같은 장소 이동 시 timedelta(0) 반환"""
    ttc = TravelTimeCalculator()
    result = ttc.calculate("Office", "Office")
    assert result == timedelta(0)


def test_calculate_no_table_entry_returns_default():
    """단위 테스트: 테이블에 없는 경우 기본값 반환"""
    ttc = TravelTimeCalculator()
    result = ttc.calculate("Unknown1", "Unknown2")
    # Default fallback is 30 minutes
    assert result == timedelta(minutes=30)