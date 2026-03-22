# Feature: ai-scheduler-agent, Weather Service Unit Tests

import unittest
from unittest.mock import MagicMock, patch
from datetime import date

from src.models import WeatherInfo
from src.weather_service import WeatherService


class TestWeatherService(unittest.TestCase):
    """Weather Service 단위 테스트"""

    def setUp(self):
        self.weather_api = MagicMock()
        self.llm_client = MagicMock()
        self.service = WeatherService(self.weather_api, self.llm_client)

    def test_fetch_weather_success(self):
        """fetch_weather 정상 응답 시 WeatherInfo 반환"""
        self.weather_api.get_weather.return_value = {
            "temperature": 25.0,
            "feels_like": 27.0,
            "condition": "Sunny",
            "precipitation_probability": 10,
            "humidity": 50,
            "wind_speed": 3.5,
        }

        result = self.service.fetch_weather("Seoul", date(2024, 3, 22))

        self.assertIsNotNone(result)
        self.assertIsInstance(result, WeatherInfo)
        self.assertEqual(result.location, "Seoul")
        self.assertEqual(result.temperature, 25.0)
        self.assertEqual(result.condition, "Sunny")

    def test_fetch_weather_failure_returns_none(self):
        """fetch_weather 실패 시 None 반환"""
        self.weather_api.get_weather.side_effect = Exception("API Error")

        result = self.service.fetch_weather("Seoul", date(2024, 3, 22))

        self.assertIsNone(result)

    def test_fetch_weather_no_api_client(self):
        """weather_api_client가 None일 때 None 반환"""
        service_no_api = WeatherService(None, None)

        result = service_no_api.fetch_weather("Seoul", date(2024, 3, 22))

        self.assertIsNone(result)

    def test_recommend_clothing_calls_llm(self):
        """recommend_clothing 시 LLM.complete 호출"""
        weather_info = WeatherInfo(
            location="Seoul",
            date=date(2024, 3, 22),
            temperature=25.0,
            feels_like=27.0,
            condition="Sunny",
            precipitation_probability=10,
        )
        self.llm_client.complete.return_value = "반팔과 반바지를 추천합니다"

        result = self.service.recommend_clothing(weather_info)

        self.llm_client.complete.assert_called_once()
        self.assertEqual(result, "반팔과 반바지를 추천합니다")

    def test_recommend_clothing_no_llm(self):
        """llm_client가 None일 때 빈 문자열 반환"""
        service_no_llm = WeatherService(self.weather_api, None)
        weather_info = WeatherInfo(
            location="Seoul",
            date=date(2024, 3, 22),
            temperature=25.0,
            feels_like=27.0,
            condition="Sunny",
            precipitation_probability=10,
        )

        result = service_no_llm.recommend_clothing(weather_info)

        self.assertEqual(result, "")

    def test_recommend_clothing_llm_failure(self):
        """LLM 호출 실패 시 빈 문자열 반환"""
        weather_info = WeatherInfo(
            location="Seoul",
            date=date(2024, 3, 22),
            temperature=25.0,
            feels_like=27.0,
            condition="Sunny",
            precipitation_probability=10,
        )
        self.llm_client.complete.side_effect = Exception("LLM Error")

        result = self.service.recommend_clothing(weather_info)

        self.assertEqual(result, "")

    def test_serialize_weather(self):
        """serialize_weather가 JSON 문자열을 반환하는지 검증"""
        weather_info = WeatherInfo(
            location="Seoul",
            date=date(2024, 3, 22),
            temperature=25.0,
            feels_like=27.0,
            condition="Sunny",
            precipitation_probability=10,
            humidity=50,
            wind_speed=3.5,
        )

        result = self.service.serialize_weather(weather_info)

        self.assertIsInstance(result, str)
        self.assertIn("Seoul", result)
        self.assertIn("25.0", result)

    def test_deserialize_weather(self):
        """deserialize_weather가 WeatherInfo 객체를 반환하는지 검증"""
        json_str = '{"location": "Seoul", "date": "2024-03-22", "temperature": 25.0, "feels_like": 27.0, "condition": "Sunny", "precipitation_probability": 10, "humidity": 50, "wind_speed": 3.5, "fetched_at": "2024-03-22T10:00:00"}'

        result = self.service.deserialize_weather(json_str)

        self.assertIsInstance(result, WeatherInfo)
        self.assertEqual(result.location, "Seoul")
        self.assertEqual(result.temperature, 25.0)

    def test_serialize_deserialize_roundtrip(self):
        """serialize -> deserialize 왕복 시 원본과 동일"""
        original = WeatherInfo(
            location="Busan",
            date=date(2024, 3, 22),
            temperature=20.0,
            feels_like=18.0,
            condition="Cloudy",
            precipitation_probability=30,
            humidity=60,
            wind_speed=5.0,
        )

        serialized = self.service.serialize_weather(original)
        restored = self.service.deserialize_weather(serialized)

        self.assertEqual(restored.location, original.location)
        self.assertEqual(restored.date, original.date)
        self.assertEqual(restored.temperature, original.temperature)


if __name__ == "__main__":
    unittest.main()