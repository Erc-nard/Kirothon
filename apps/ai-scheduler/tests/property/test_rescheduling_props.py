# Feature: ai-scheduler-agent, Property 13: Travel Time Buffer Guarantee
# Feature: ai-scheduler-agent, Property 16: Reschedule Summary Generation

from datetime import datetime, date, timedelta
from hypothesis import given, settings, strategies as st, HealthCheck

from src.models import Task, Priority, FixedSchedule, PlacedTask, TimeSlot, RescheduleIntent, RescheduleType
from src.scheduler import Scheduler
from src.rescheduling_engine import ReschedulingEngine
from src.travel_time_calculator import TravelTimeCalculator


USER = "test_user"
BASE_DATE = date(2026, 3, 22)
BASE_DT = datetime(2026, 3, 22, 0, 0, 0)


def make_schedule(start_hour: int, end_hour: int, name: str = "일정") -> FixedSchedule:
    return FixedSchedule(
        name=name,
        start_time=BASE_DT.replace(hour=start_hour),
        end_time=BASE_DT.replace(hour=end_hour),
    )


def make_task(name: str, duration_minutes: int, priority: Priority = Priority.MEDIUM,
              location: str = None) -> Task:
    return Task(
        name=name,
        duration=timedelta(minutes=duration_minutes),
        priority=priority,
        location=location,
    )


@st.composite
def two_tasks_with_different_locations(draw):
    """두 개의 Task 생성 (서로 다른 장소)"""
    loc1 = draw(st.sampled_from(["Office", "Home", "Cafe", "Library", "Gym"]))
    loc2 = draw(st.sampled_from(["Office", "Home", "Cafe", "Library", "Gym"]))
    while loc2 == loc1:
        loc2 = draw(st.sampled_from(["Office", "Home", "Cafe", "Library", "Gym"]))

    t1 = make_task("Task1", 30, Priority.HIGH, loc1)
    t2 = make_task("Task2", 30, Priority.LOW, loc2)
    return [t1, t2]


@settings(max_examples=100, suppress_health_check=[HealthCheck.large_base_example])
@given(tasks=two_tasks_with_different_locations())
def test_travel_time_buffer_guarantee(tasks):
    """Property 13: 연속된 두 일정 사이의 간격이 이동 시간 이상이어야 함"""
    ttc = TravelTimeCalculator()
    sch = Scheduler()
    
    # Add fixed schedule to create empty slots
    sch.add_fixed_schedule(USER, make_schedule(9, 12))
    sch.add_fixed_schedule(USER, make_schedule(14, 18))
    
    # Use TravelTimeCalculator as travel_time_fn
    result = sch.place_tasks(USER, tasks, BASE_DATE, travel_time_fn=ttc.calculate)
    placed = result.placed_tasks
    
    if len(placed) >= 2:
        # Sort by start time
        sorted_placed = sorted(placed, key=lambda p: p.time_slot.start)
        for i in range(len(sorted_placed) - 1):
            curr = sorted_placed[i]
            next_task = sorted_placed[i + 1]
            
            if curr.task.location and next_task.task.location:
                if curr.task.location != next_task.task.location:
                    # Calculate expected gap
                    expected_gap = ttc.calculate(curr.task.location, next_task.task.location)
                    actual_gap = next_task.time_slot.start - curr.time_slot.end
                    assert actual_gap >= expected_gap, \
                        f"Travel time buffer not applied: {actual_gap} < {expected_gap}"


@st.composite
def reschedule_intent_and_tasks(draw):
    """RescheduleIntent와 배치된 Task 목록 생성"""
    task = make_task("TestTask", 60, Priority.MEDIUM, "Office")
    intent_type = draw(st.sampled_from([RescheduleType.CANCEL, RescheduleType.EXTEND, RescheduleType.SHORTEN]))

    intent = RescheduleIntent(
        type=intent_type,
        target_task_id=task.id,
        new_duration=timedelta(minutes=90) if intent_type in (RescheduleType.EXTEND, RescheduleType.SHORTEN) else None,
        reason="Test",
    )
    return intent, task


@settings(max_examples=100)
@given(data=reschedule_intent_and_tasks())
def test_reschedule_summary_generation(data):
    """Property 16: RescheduleResult.summary이 비어있지 않은 문자열"""
    intent, task = data

    sch = Scheduler()
    sch.add_fixed_schedule(USER, make_schedule(9, 10))
    sch.add_fixed_schedule(USER, make_schedule(14, 15))

    # Place initial task
    result = sch.place_tasks(USER, [task], BASE_DATE)
    placed = result.placed_tasks
    if not placed:
        return

    engine = ReschedulingEngine(sch)
    res = engine.reschedule(USER, intent, BASE_DATE)

    assert res.success
    assert res.summary is not None
    assert len(res.summary) > 0