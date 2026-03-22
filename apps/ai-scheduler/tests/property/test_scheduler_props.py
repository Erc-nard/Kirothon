# Feature: ai-scheduler-agent, Property 4: Fixed Schedule No-Overlap Invariant
# Feature: ai-scheduler-agent, Property 5: Fixed Schedule Storage Round-trip
# Feature: ai-scheduler-agent, Property 6: Fixed Schedule Deletion Frees Slot
# Feature: ai-scheduler-agent, Property 7: Fixed Schedule Update Triggers Valid Replacement
# Feature: ai-scheduler-agent, Property 8: Empty Slot Calculation Correctness

from datetime import datetime, date, timedelta
from hypothesis import given, settings, strategies as st

from src.models import FixedSchedule, Task, Priority
from src.scheduler import Scheduler, FixedScheduleUpdate


USER = "test_user"

BASE_DATE = date(2026, 3, 22)
BASE_DT = datetime(2026, 3, 22, 0, 0, 0)


def make_schedule(start_hour: int, end_hour: int, name: str = "일정",
                  location: str = None) -> FixedSchedule:
    return FixedSchedule(
        name=name,
        start_time=BASE_DT.replace(hour=start_hour),
        end_time=BASE_DT.replace(hour=end_hour),
        location=location,
    )


# Strategy: non-overlapping schedule pairs
@st.composite
def non_overlapping_schedules(draw):
    """겹치지 않는 FixedSchedule 목록 생성"""
    n = draw(st.integers(min_value=1, max_value=6))
    hours = sorted(draw(st.lists(
        st.integers(min_value=0, max_value=23),
        min_size=n * 2, max_size=n * 2, unique=True
    )))
    schedules = []
    for i in range(0, len(hours) - 1, 2):
        if i + 1 < len(hours):
            s = hours[i]
            e = hours[i + 1]
            if s < e:
                schedules.append(make_schedule(s, e, f"일정{i}"))
    return schedules


@settings(max_examples=100)
@given(schedules=non_overlapping_schedules())
def test_fixed_schedule_no_overlap_invariant(schedules):
    """Property 4: 겹치는 Fixed_Schedule 등록 거부, 등록 후 모든 쌍 간 중복 없음"""
    sch = Scheduler()
    for s in schedules:
        result = sch.add_fixed_schedule(USER, s)
        assert result.success

    # Try adding an overlapping schedule
    existing = sch._schedules.get(USER, [])
    if existing:
        first = existing[0]
        overlap = FixedSchedule(
            name="충돌",
            start_time=first.start_time,
            end_time=first.end_time,
        )
        result = sch.add_fixed_schedule(USER, overlap)
        assert not result.success

    # Verify no overlaps among registered schedules
    registered = sch._schedules.get(USER, [])
    for i, a in enumerate(registered):
        for b in registered[i + 1:]:
            assert not (a.start_time < b.end_time and a.end_time > b.start_time)


@settings(max_examples=100)
@given(schedules=non_overlapping_schedules())
def test_fixed_schedule_storage_roundtrip(schedules):
    """Property 5: add_fixed_schedule 후 get_fixed_schedule 조회 시 원본과 동일"""
    sch = Scheduler()
    for s in schedules:
        sch.add_fixed_schedule(USER, s)
        retrieved = sch.get_fixed_schedule(USER, s.id)
        assert retrieved is not None
        assert retrieved.id == s.id
        assert retrieved.name == s.name
        assert retrieved.start_time == s.start_time
        assert retrieved.end_time == s.end_time


@settings(max_examples=100)
@given(schedules=non_overlapping_schedules())
def test_fixed_schedule_deletion_frees_slot(schedules):
    """Property 6: 삭제 후 calculate_empty_slots에 해당 시간대 포함"""
    if not schedules:
        return
    sch = Scheduler()
    for s in schedules:
        sch.add_fixed_schedule(USER, s)

    target = schedules[0]
    sch.delete_fixed_schedule(USER, target.id)

    slots = sch.calculate_empty_slots(USER, BASE_DATE)
    # The deleted schedule's time range must be covered by some empty slot
    covered = any(
        slot.start <= target.start_time and slot.end >= target.end_time
        for slot in slots
    )
    assert covered


@settings(max_examples=100)
@given(schedules=non_overlapping_schedules())
def test_empty_slot_calculation_correctness(schedules):
    """Property 8: Empty Slot이 Fixed_Schedule과 겹치지 않고 모든 간격 포함"""
    sch = Scheduler()
    for s in schedules:
        sch.add_fixed_schedule(USER, s)

    slots = sch.calculate_empty_slots(USER, BASE_DATE)
    registered = [s for s in sch._schedules.get(USER, [])
                  if s.is_active and s.start_time.date() == BASE_DATE]

    # No slot overlaps with any fixed schedule
    for slot in slots:
        for fs in registered:
            assert not (slot.start < fs.end_time and slot.end > fs.start_time)

    # All gaps between fixed schedules are covered
    sorted_fs = sorted(registered, key=lambda s: s.start_time)
    day_start = datetime.combine(BASE_DATE, datetime.min.time())
    day_end = day_start + timedelta(hours=24)

    cursor = day_start
    for fs in sorted_fs:
        if fs.start_time > cursor:
            gap_covered = any(
                slot.start <= cursor and slot.end >= fs.start_time
                for slot in slots
            )
            assert gap_covered
        cursor = max(cursor, fs.end_time)
    if cursor < day_end:
        gap_covered = any(slot.start <= cursor and slot.end >= day_end for slot in slots)
        assert gap_covered
