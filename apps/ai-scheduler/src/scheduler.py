from datetime import datetime, date, timedelta
from typing import Optional

from src.models import (
    FixedSchedule, Task, PlacedTask, TimeSlot, PlacementResult, Result,
    SpecialSituation, SpecialSituationType, Priority,
)


class FixedScheduleUpdate:
    def __init__(self, name=None, start_time=None, end_time=None,
                 recurrence=None, location=None, is_active=None):
        self.name = name
        self.start_time = start_time
        self.end_time = end_time
        self.recurrence = recurrence
        self.location = location
        self.is_active = is_active


_PRIORITY_ORDER = {Priority.HIGH: 0, Priority.MEDIUM: 1, Priority.LOW: 2}


class Scheduler:
    """고정 시간표 관리 및 Task 배치 엔진"""

    def __init__(self, repository=None):
        self._schedules: dict[str, list[FixedSchedule]] = {}
        self._placed: dict[str, list[PlacedTask]] = {}
        self._situations: dict[str, tuple[SpecialSituation, dict[str, bool]]] = {}
        self._exam_active: dict[str, bool] = {}
        self._repository = repository

    # ── Fixed Schedule CRUD ──────────────────────────────────────────────────

    def add_fixed_schedule(self, user_id: str, schedule: FixedSchedule) -> Result:
        schedules = self._schedules.setdefault(user_id, [])
        conflict = self._find_conflict(schedules, schedule)
        if conflict:
            return Result(success=False,
                          message=f"기존 일정 '{conflict.name}'과 시간이 겹칩니다. 시간을 조정해주세요.")
        schedules.append(schedule)
        if self._repository:
            self._repository.put_fixed_schedule(user_id, schedule)
        return Result(success=True, message="고정 일정이 등록되었습니다.", data={"id": schedule.id})

    def update_fixed_schedule(self, user_id: str, schedule_id: str,
                               updates: FixedScheduleUpdate) -> Result:
        schedules = self._schedules.get(user_id, [])
        target = next((s for s in schedules if s.id == schedule_id), None)
        if not target:
            return Result(success=False, message="일정을 찾을 수 없습니다.")

        updated = FixedSchedule(
            id=target.id,
            name=updates.name if updates.name is not None else target.name,
            start_time=updates.start_time if updates.start_time is not None else target.start_time,
            end_time=updates.end_time if updates.end_time is not None else target.end_time,
            recurrence=updates.recurrence if updates.recurrence is not None else target.recurrence,
            location=updates.location if updates.location is not None else target.location,
            is_active=updates.is_active if updates.is_active is not None else target.is_active,
        )
        others = [s for s in schedules if s.id != schedule_id]
        conflict = self._find_conflict(others, updated)
        if conflict:
            return Result(success=False,
                          message=f"기존 일정 '{conflict.name}'과 시간이 겹칩니다.")

        idx = schedules.index(target)
        schedules[idx] = updated
        if self._repository:
            self._repository.put_fixed_schedule(user_id, updated)
        self._reschedule_placed_tasks(user_id, updated.start_time.date())
        return Result(success=True, message="고정 일정이 수정되었습니다.")

    def delete_fixed_schedule(self, user_id: str, schedule_id: str) -> Result:
        schedules = self._schedules.get(user_id, [])
        target = next((s for s in schedules if s.id == schedule_id), None)
        if not target:
            return Result(success=False, message="일정을 찾을 수 없습니다.")
        schedules.remove(target)
        if self._repository:
            self._repository.delete_fixed_schedule(user_id, schedule_id)
        return Result(success=True, message="고정 일정이 삭제되었습니다.")

    def get_fixed_schedule(self, user_id: str, schedule_id: str) -> Optional[FixedSchedule]:
        return next(
            (s for s in self._schedules.get(user_id, []) if s.id == schedule_id), None
        )

    # ── Empty Slot Calculation ───────────────────────────────────────────────

    def calculate_empty_slots(self, user_id: str, target_date: date) -> list[TimeSlot]:
        day_start = datetime.combine(target_date, datetime.min.time())
        day_end = day_start + timedelta(hours=24)

        active = sorted(
            [s for s in self._schedules.get(user_id, [])
             if s.is_active and s.start_time.date() == target_date],
            key=lambda s: s.start_time,
        )

        slots: list[TimeSlot] = []
        cursor = day_start
        for sched in active:
            if sched.start_time > cursor:
                slots.append(TimeSlot(start=cursor, end=sched.start_time))
            cursor = max(cursor, sched.end_time)
        if cursor < day_end:
            slots.append(TimeSlot(start=cursor, end=day_end))
        return slots

    # ── Task Placement ───────────────────────────────────────────────────────

    def place_tasks(self, user_id: str, tasks: list[Task], target_date: date,
                    travel_time_fn=None) -> PlacementResult:
        slots = self.calculate_empty_slots(user_id, target_date)
        
        # Apply exam period priority boost for study tasks
        exam_active = self.is_exam_period_active(user_id)
        study_keywords = ['학습', '공부', '시험', '수학', '영어', '과목', '역사', '국어']
        
        def boosted_priority(task: Task) -> tuple:
            priority = task.priority
            if exam_active and any(kw in task.name for kw in study_keywords):
                if priority == Priority.LOW:
                    priority = Priority.MEDIUM
                elif priority == Priority.MEDIUM:
                    priority = Priority.HIGH
            return _PRIORITY_ORDER[priority]
        
        sorted_tasks = sorted(tasks, key=boosted_priority)

        placed: list[PlacedTask] = []
        unplaced: list[Task] = []
        slot_cursors = [(s.start, s.end) for s in slots]
        last_placed_location = None

        for task in sorted_tasks:
            remaining = task.duration
            task_slots: list[TimeSlot] = []

            for i, (slot_start, slot_end) in enumerate(slot_cursors):
                # Apply travel time buffer if location differs from previous task
                if travel_time_fn and last_placed_location and task.location:
                    if last_placed_location != task.location:
                        travel_time = travel_time_fn(last_placed_location, task.location)
                        slot_start = slot_start + travel_time
                        slot_end = slot_end + travel_time
                        slot_cursors = [(s[0] + travel_time, s[1] + travel_time) if j <= i 
                                        else s for j, s in enumerate(slot_cursors)]

                available = slot_end - slot_start
                if available <= timedelta(0):
                    continue

                if remaining <= available:
                    task_slots.append(TimeSlot(start=slot_start, end=slot_start + remaining))
                    slot_cursors[i] = (slot_start + remaining, slot_end)
                    remaining = timedelta(0)
                    break
                elif task.is_splittable:
                    task_slots.append(TimeSlot(start=slot_start, end=slot_end))
                    remaining -= available
                    slot_cursors[i] = (slot_end, slot_end)

            if remaining == timedelta(0):
                for ts in task_slots:
                    placed.append(PlacedTask(
                        task=task, time_slot=ts,
                        user_id=user_id, date=target_date,
                    ))
                last_placed_location = task.location
            else:
                unplaced.append(task)

        existing = [p for p in self._placed.get(user_id, []) if p.date != target_date]
        self._placed[user_id] = existing + placed

        if self._repository:
            for pt in placed:
                self._repository.put_placed_task(user_id, pt)

        return PlacementResult(
            placed_tasks=placed,
            unplaced_tasks=unplaced,
            has_time_shortage=len(unplaced) > 0,
        )

    def validate_no_overlap(self, user_id: str, target_date: date) -> bool:
        schedules = [s for s in self._schedules.get(user_id, [])
                     if s.is_active and s.start_time.date() == target_date]
        placed = [p for p in self._placed.get(user_id, []) if p.date == target_date]
        for pt in placed:
            for fs in schedules:
                if pt.time_slot.start < fs.end_time and pt.time_slot.end > fs.start_time:
                    return False
        return True

    def get_placed_tasks(self, user_id: str, target_date: date) -> list[PlacedTask]:
        return [p for p in self._placed.get(user_id, []) if p.date == target_date]

    # ── Special Situations ───────────────────────────────────────────────────

    def apply_special_situation(self, user_id: str, situation: SpecialSituation) -> Result:
        schedules = self._schedules.get(user_id, [])
        original: dict[str, bool] = {}

        for s in schedules:
            if situation.start_date <= s.start_time.date() <= situation.end_date:
                original[s.id] = s.is_active
                s.is_active = False
                if s.id not in situation.affected_schedule_ids:
                    situation.affected_schedule_ids.append(s.id)

        if situation.type == SpecialSituationType.EXAM_PERIOD:
            self._exam_active[user_id] = True

        self._situations[situation.id] = (situation, original)
        return Result(success=True, message="특수 상황이 등록되었습니다.", data={"id": situation.id})

    def restore_from_special_situation(self, user_id: str, situation_id: str) -> Result:
        entry = self._situations.get(situation_id)
        if not entry:
            return Result(success=False, message="특수 상황을 찾을 수 없습니다.")
        situation, original = entry
        schedules = self._schedules.get(user_id, [])
        for s in schedules:
            if s.id in original:
                s.is_active = original[s.id]

        if situation.type == SpecialSituationType.EXAM_PERIOD:
            self._exam_active[user_id] = False

        del self._situations[situation_id]
        return Result(success=True, message="특수 상황이 종료되었습니다.")

    def is_exam_period_active(self, user_id: str) -> bool:
        return self._exam_active.get(user_id, False)

    # ── Helpers ──────────────────────────────────────────────────────────────

    def _find_conflict(self, schedules: list[FixedSchedule],
                       new: FixedSchedule) -> Optional[FixedSchedule]:
        for s in schedules:
            if not s.is_active:
                continue
            if new.start_time < s.end_time and new.end_time > s.start_time:
                return s
        return None

    def _reschedule_placed_tasks(self, user_id: str, target_date: date) -> None:
        tasks_to_replace = [
            p.task for p in self._placed.get(user_id, []) if p.date == target_date
        ]
        if tasks_to_replace:
            self.place_tasks(user_id, tasks_to_replace, target_date)
