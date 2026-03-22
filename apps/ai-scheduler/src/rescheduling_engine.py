from datetime import timedelta
from typing import Optional

from src.models import (
    RescheduleIntent, RescheduleType, RescheduleResult, PlacedTask, Task,
    Priority,
)
from src.scheduler import Scheduler

_PRIORITY_ORDER = {Priority.HIGH: 0, Priority.MEDIUM: 1, Priority.LOW: 2}


class ReschedulingEngine:
    """일정 변경 시 자동 재배치 엔진"""

    def __init__(self, scheduler: Scheduler):
        self._scheduler = scheduler

    def reschedule(self, user_id: str, intent: RescheduleIntent,
                   target_date) -> RescheduleResult:
        placed = self._scheduler.get_placed_tasks(user_id, target_date)

        # Find target task
        target_placed = next(
            (p for p in placed if p.task.id == intent.target_task_id), None
        )

        if intent.type == RescheduleType.CANCEL:
            remaining = [p for p in placed if p.task.id != intent.target_task_id]
        elif intent.type in (RescheduleType.EXTEND, RescheduleType.SHORTEN):
            remaining = []
            for p in placed:
                if p.task.id == intent.target_task_id and intent.new_duration:
                    p.task.duration = intent.new_duration
                remaining.append(p)
        else:
            remaining = placed

        tasks_to_place = [p.task for p in remaining]
        result = self._scheduler.place_tasks(user_id, tasks_to_place, target_date)

        summary_parts = []
        if intent.type == RescheduleType.CANCEL and target_placed:
            summary_parts.append(f"'{target_placed.task.name}' 일정이 취소되었습니다.")
        elif intent.type == RescheduleType.EXTEND and target_placed:
            summary_parts.append(f"'{target_placed.task.name}' 일정이 연장되었습니다.")
        elif intent.type == RescheduleType.SHORTEN and target_placed:
            summary_parts.append(f"'{target_placed.task.name}' 일정이 단축되었습니다.")

        if result.unplaced_tasks:
            names = ", ".join(t.name for t in result.unplaced_tasks)
            summary_parts.append(f"배치하지 못한 작업: {names}")

        summary_parts.append(f"총 {len(result.placed_tasks)}개 작업이 재배치되었습니다.")

        return RescheduleResult(
            success=True,
            placed_tasks=result.placed_tasks,
            unplaced_tasks=result.unplaced_tasks,
            summary=" ".join(summary_parts),
        )
