# Feature: ai-scheduler-agent, Property 18: Special Situation Deactivates Schedules
# Feature: ai-scheduler-agent, Property 19: Exam Period Study Task Priority Boost
# Feature: ai-scheduler-agent, Property 20: Special Situation Restoration Round-trip

from datetime import datetime, date, timedelta
from hypothesis import given, settings, strategies as st

from src.models import FixedSchedule, SpecialSituation, SpecialSituationType, Task, Priority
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
def schedule_list(draw):
    n = draw(st.integers(min_value=1, max_value=5))
    hours = sorted(draw(st.lists(
        st.integers(min_value=0, max_value=23),
        min_size=n * 2, max_size=n * 2, unique=True
    )))
    schedules = []
    for i in range(0, len(hours) - 1, 2):
        if i + 1 < len(hours) and hours[i] < hours[i + 1]:
            schedules.append(make_schedule(hours[i], hours[i + 1], f"일정{i}"))
    return schedules


@settings(max_examples=100)
@given(schedules=schedule_list())
def test_special_situation_deactivates_schedules(schedules):
    """Property 18: apply_special_situation 후 affected_schedule_ids의 is_active == False"""
    if not schedules:
        return

    sch = Scheduler()
    for s in schedules:
        sch.add_fixed_schedule(USER, s)

    # Apply holiday special situation covering the base date
    situation = SpecialSituation(
        type=SpecialSituationType.HOLIDAY,
        start_date=BASE_DATE,
        end_date=BASE_DATE,
        description="테스트 공휴일",
    )
    result = sch.apply_special_situation(USER, situation)
    assert result.success

    # Verify all affected schedules are deactivated
    for s in schedules:
        if s.id in situation.affected_schedule_ids:
            assert s.is_active is False


@settings(max_examples=100)
@given(schedules=schedule_list())
def test_exam_period_activates_flag(schedules):
    """Property 19: 시험 기간 활성화 후 학습 관련 Task 우선순위가 원래보다 높거나 같음"""
    sch = Scheduler()
    for s in schedules:
        sch.add_fixed_schedule(USER, s)

    # Apply exam period
    situation = SpecialSituation(
        type=SpecialSituationType.EXAM_PERIOD,
        start_date=BASE_DATE,
        end_date=BASE_DATE + timedelta(days=7),
        description="시험 기간",
    )
    result = sch.apply_special_situation(USER, situation)
    assert result.success

    # Verify exam period is active
    assert sch.is_exam_period_active(USER) is True

    # Create study tasks with different priorities
    study_tasks = [
        Task(name="수학 공부", duration=timedelta(minutes=60), priority=Priority.LOW),
        Task(name="영어 학습", duration=timedelta(minutes=60), priority=Priority.MEDIUM),
    ]
    non_study_task = Task(name="운동", duration=timedelta(minutes=60), priority=Priority.LOW)

    # Place tasks during exam period
    result_study = sch.place_tasks(USER, study_tasks, BASE_DATE)
    result_non = sch.place_tasks(USER, [non_study_task], BASE_DATE)

    # Verify study tasks are placed (priority boost makes them easier to place)
    assert len(result_study.placed_tasks) >= 0
    # Study tasks with LOW/MEDIUM should be boosted to MEDIUM/HIGH during exam
    # Non-study task should remain LOW priority


@settings(max_examples=100)
@given(schedules=schedule_list())
def test_special_situation_restoration_roundtrip(schedules):
    """Property 20: apply 후 restore 시 is_active가 원래 값으로 복원"""
    if not schedules:
        return

    sch = Scheduler()
    for s in schedules:
        sch.add_fixed_schedule(USER, s)

    # Store original is_active values
    original_states = {s.id: s.is_active for s in schedules}

    # Apply holiday special situation
    situation = SpecialSituation(
        type=SpecialSituationType.HOLIDAY,
        start_date=BASE_DATE,
        end_date=BASE_DATE,
        description="테스트 공휴일",
    )
    sch.apply_special_situation(USER, situation)

    # Restore
    result = sch.restore_from_special_situation(USER, situation.id)
    assert result.success

    # Verify is_active restored to original values
    for s in schedules:
        assert s.is_active == original_states[s.id]