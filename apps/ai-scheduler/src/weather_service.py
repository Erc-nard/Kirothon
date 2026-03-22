import json
import logging
from datetime import date
from typing import Optional

from src.models import WeatherInfo

logger = logging.getLogger(__name__)


class WeatherService:
    """날씨 정보 조회 및 옷차림 추천 서비스"""

    def __init__(self, weather_api_client=None, llm_client=None):
        self._api = weather_api_client
        self._llm = llm_client

    def fetch_weather(self, location: str, target_date: date) -> Optional[WeatherInfo]:
        if not self._api:
            logger.error("Weather API client not configured")
            return None
        try:
            raw = self._api.get_weather(location, target_date)
            return WeatherInfo(
                location=location,
                date=target_date,
                temperature=raw["temperature"],
                feels_like=raw["feels_like"],
                condition=raw["condition"],
                precipitation_probability=raw["precipitation_probability"],
                humidity=raw.get("humidity"),
                wind_speed=raw.get("wind_speed"),
            )
        except Exception as e:
            logger.error("Weather API call failed: %s", e)
            return None

    def recommend_clothing(self, weather_info: WeatherInfo) -> str:
        if not self._llm:
            return ""
        prompt = (
            f"날씨: {weather_info.condition}, 기온: {weather_info.temperature}°C, "
            f"체감: {weather_info.feels_like}°C, 강수확률: {weather_info.precipitation_probability}%\n"
            "위 날씨에 적합한 옷차림을 한 문장으로 추천해주세요."
        )
        try:
            return self._llm.complete(prompt)
        except Exception as e:
            logger.error("LLM clothing recommendation failed: %s", e)
            return ""

    def serialize_weather(self, weather_info: WeatherInfo) -> str:
        return json.dumps({
            "location": weather_info.location,
            "date": weather_info.date.isoformat(),
            "temperature": weather_info.temperature,
            "feels_like": weather_info.feels_like,
            "condition": weather_info.condition,
            "precipitation_probability": weather_info.precipitation_probability,
            "humidity": weather_info.humidity,
            "wind_speed": weather_info.wind_speed,
            "fetched_at": weather_info.fetched_at.isoformat(),
        }, ensure_ascii=False)

    def deserialize_weather(self, json_str: str) -> WeatherInfo:
        from datetime import datetime
        raw = json.loads(json_str)
        return WeatherInfo(
            location=raw["location"],
            date=date.fromisoformat(raw["date"]),
            temperature=raw["temperature"],
            feels_like=raw["feels_like"],
            condition=raw["condition"],
            precipitation_probability=raw["precipitation_probability"],
            humidity=raw.get("humidity"),
            wind_speed=raw.get("wind_speed"),
            fetched_at=datetime.fromisoformat(raw["fetched_at"]),
        )
