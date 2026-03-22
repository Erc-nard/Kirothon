from src.models import PlacedTask, SendResult
from src.messenger_gateway import MessengerGateway


class NotificationService:
    """일정 알림 전송 서비스"""

    def __init__(self, gateway: MessengerGateway):
        self._gateway = gateway

    def send_start_notification(self, task: PlacedTask) -> SendResult:
        content = (
            f"[시작] {task.task.name}\n"
            f"시작: {task.time_slot.start.strftime('%H:%M')} | "
            f"종료: {task.time_slot.end.strftime('%H:%M')}"
        )
        return self._gateway.send_message(
            task.user_id, task.task.location or "default", content
        )

    def send_end_notification(self, task: PlacedTask) -> SendResult:
        content = (
            f"[종료] {task.task.name}\n"
            f"시작: {task.time_slot.start.strftime('%H:%M')} | "
            f"종료: {task.time_slot.end.strftime('%H:%M')}"
        )
        return self._gateway.send_message(
            task.user_id, task.task.location or "default", content
        )

    def send_incomplete_notification(self, task: PlacedTask) -> SendResult:
        content = (
            f"[미완료] {task.task.name}\n"
            f"시작: {task.time_slot.start.strftime('%H:%M')} | "
            f"종료: {task.time_slot.end.strftime('%H:%M')}\n"
            "아직 완료되지 않았습니다."
        )
        return self._gateway.send_message(
            task.user_id, task.task.location or "default", content
        )
