# Feature: ai-scheduler-agent, Property 9: Priority-Based Placement Order
# Feature: ai-scheduler-agent, Property 10: Split Task Total Duration Preservation
# Feature: ai-scheduler-agent, Property 11: Placed Task No-Conflict Invariant
# Feature: ai-scheduler-agent, Property 12: Unplaced Tasks Returned on Time Shortage

from datetime import datetime, date, timedelta
from hypothesis import given, settings, strategies as st

from src.models import FixedSchedule, Task, Priority, PlacedTask
from src.scheduler import Scheduler


USER = "test_user"
BASE_DATE = date(2026, 3, 22)
BASE_DT = datetime(2026, 3, 22, 0, 0, 0)


def make_schedule(start_hour: int, end_hour: int, name: str = "일정") -> FixedSchedule:
    return FixedSchedule(
        name=name,
        start_time=BASE_DT.replace(hour=start_hour),
        end_time=BASE_DT.replace(hour=end_hour),
    )


@st.composite
def non_overlapping_schedules(draw):
    n = draw(st.integers(min_value=1, max_value=4))
    hours = sorted(draw(st.lists(
        st.integers(min_value=0, max_value=23),
        min_size=n * 2, max_size=n * 2, unique=True
    )))
    schedules = []
    for i in range(0, len(hours) - 1, 2):
        if i + 1 < len(hours):
            s, e = hours[i], hours[i + 1]
            if s < e:
                schedules.append(make_schedule(s, e, f"일정{i}"))
    return schedules


@settings(max_examples=100)
@given(schedules=non_overlapping_schedules())
def test_priority_based_placement_order(schedules):
    """Property 9: HIGH priority task placed earlier than LOW priority task"""
    if not schedules:
        return
    sch = Scheduler()
    for s in schedules:
        sch.add_fixed_schedule(USER, s)

    high_task = Task(name="HIGH 작업", duration=timedelta(hours=1), priority=Priority.HIGH)
    low_task = Task(name="LOW 작업", duration=timedelta(hours=1), priority=Priority.LOW)

    result = sch.place_tasks(USER, [high_task, low_task], BASE_DATE)

    if result.placed_tasks:
        high_placed = next((p for p in result.placed_tasks if p.task.priority == Priority.HIGH), None)
        low_placed = next((p for p in result.placed_tasks if p.task.priority == Priority.LOW), None)
        if high_placed and low_placed:
            assert high_placed.time_slot.start <= low_placed.time_slot.start


@settings(max_examples=100)
@given(schedules=non_overlapping_schedules())
def test_split_task_total_duration_preservation(schedules):
    """Property 10: Split task pieces total duration equals original task duration"""
    if not schedules:
        return
    sch = Scheduler()
    for s in schedules:
        sch.add_fixed_schedule(USER, s)

    long_task = Task(name="긴 작업", duration=timedelta(hours=3), priority=Priority.HIGH, is_splittable=True)
    result = sch.place_tasks(USER, [long_task], BASE_DATE)

    if len(result.placed_tasks) > 1:
        total = sum((p.time_slot.duration for p in result.placed_tasks), timedelta(0))
        assert total == long_task.duration


@settings(max_examples=100)
@given(schedules=non_overlapping_schedules())
def test_placed_task_no_conflict_invariant(schedules):
    """Property 11: Placed tasks do not overlap with fixed schedules"""
    if not schedules:
        return
    sch = Scheduler()
    for s in schedules:
        sch.add_fixed_schedule(USER, s)

    task = Task(name="작업", duration=timedelta(hours=1), priority=Priority.MEDIUM)
    result = sch.place_tasks(USER, [task], BASE_DATE)

    active = [s for s in sch._schedules.get(USER, []) if s.is_active]
    for placed in result.placed_tasks:
        for fs in active:
            assert not (placed.time_slot.start < fs.end_time and placed.time_slot.end > fs.start_time)


@settings(max_examples=100)
@given(schedules=non_overlapping_schedules())
def test_unplaced_tasks_returned_on_time_shortage(schedules):
    """Property 12: When total task duration > total empty slot, unplaced_tasks not empty"""
    if not schedules:
        return
    sch = Scheduler()
    for s in schedules:
        sch.add_fixed_schedule(USER, s)

    slots = sch.calculate_empty_slots(USER, BASE_DATE)
    total_slot = sum((s.duration for s in slots), timedelta(0))

    # Create tasks with total duration exceeding available slots
    tasks = []
    while True:
        t = Task(name=f"작업{len(tasks)}", duration=timedelta(hours=2), priority=Priority.MEDIUM)
        tasks.append(t)
        if sum((task.duration for task in tasks), timedelta(0)) > total_slot:
            break

    result = sch.place_tasks(USER, tasks, BASE_DATE)

    assert result.has_time_shortage
    assert len(result.unplaced_tasks) > 0