from datetime import date

from src.models import DailySummary, FixedSchedule, PlacedTask, SendResult
from src.messenger_gateway import MessengerGateway
from src.scheduler import Scheduler


class DailySummaryService:
    """일일 요약 생성 및 전송 서비스"""

    def __init__(self, scheduler: Scheduler, gateway: MessengerGateway,
                 weather_service=None, repository=None):
        self._scheduler = scheduler
        self._gateway = gateway
        self._weather = weather_service
        self._repository = repository

    def generate_summary(self, user_id: str, target_date: date) -> DailySummary:
        if self._repository:
            fixed = self._repository.list_fixed_schedules(user_id)
            fixed = [s for s in fixed if s.is_active and s.start_time.date() == target_date]
            placed = self._repository.list_placed_tasks(user_id, target_date)
        else:
            fixed = [
                s for s in self._scheduler._schedules.get(user_id, [])
                if s.is_active and s.start_time.date() == target_date
            ]
            placed = self._scheduler.get_placed_tasks(user_id, target_date)

        weather_info = None
        clothing = None
        if self._weather:
            weather_info = self._weather.fetch_weather("", target_date)
            if weather_info:
                clothing = self._weather.recommend_clothing(weather_info)

        # Sort all items by start time
        fixed_sorted = sorted(fixed, key=lambda s: s.start_time)
        placed_sorted = sorted(placed, key=lambda p: p.time_slot.start)

        return DailySummary(
            user_id=user_id,
            date=target_date,
            fixed_schedules=fixed_sorted,
            placed_tasks=placed_sorted,
            weather_info=weather_info,
            clothing_recommendation=clothing,
        )

    def send_summary(self, user_id: str, summary: DailySummary) -> SendResult:
        lines = [f"📅 {summary.date.strftime('%Y-%m-%d')} 일정 요약\n"]

        if summary.weather_info:
            wi = summary.weather_info
            lines.append(
                f"🌤 날씨: {wi.condition} {wi.temperature}°C (체감 {wi.feels_like}°C), "
                f"강수확률 {wi.precipitation_probability}%"
            )
        if summary.clothing_recommendation:
            lines.append(f"👔 옷차림: {summary.clothing_recommendation}")

        lines.append("")

        # Merge and sort all items
        items = []
        for fs in summary.fixed_schedules:
            items.append((fs.start_time, f"[고정] {fs.name} "
                          f"{fs.start_time.strftime('%H:%M')}~{fs.end_time.strftime('%H:%M')}"))
        for pt in summary.placed_tasks:
            items.append((pt.time_slot.start, f"[할일] {pt.task.name} "
                          f"{pt.time_slot.start.strftime('%H:%M')}~{pt.time_slot.end.strftime('%H:%M')}"))

        items.sort(key=lambda x: x[0])
        for _, text in items:
            lines.append(text)

        content = "\n".join(lines)
        return self._gateway.send_message(user_id, "default", content)
