from datetime import timedelta
from typing import Optional


# Fallback travel time table (minutes)
_DEFAULT_TABLE: dict[tuple[str, str], int] = {}


class TravelTimeCalculator:
    """장소 간 이동 시간 계산 모듈"""

    def __init__(self, map_api_client=None,
                 default_table: Optional[dict[tuple[str, str], int]] = None):
        self._map_api = map_api_client
        self._table = default_table or _DEFAULT_TABLE

    def has_map_api(self) -> bool:
        return self._map_api is not None

    def calculate(self, origin: str, destination: str) -> timedelta:
        if origin == destination:
            return timedelta(0)
        if self.has_map_api():
            try:
                minutes = self._map_api.get_duration_minutes(origin, destination)
                return timedelta(minutes=minutes)
            except Exception:
                pass
        # Fallback: check table both directions
        minutes = self._table.get((origin, destination)) or \
                  self._table.get((destination, origin))
        return timedelta(minutes=minutes) if minutes else timedelta(minutes=30)
