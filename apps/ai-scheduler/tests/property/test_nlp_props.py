# Feature: ai-scheduler-agent, Property 2: Parse Result Field Completeness
# Feature: ai-scheduler-agent, Property 3: Multiple Task Separation

from datetime import timedelta
from unittest.mock import MagicMock
from hypothesis import given, settings, strategies as st

from src.nlp_engine import NLPEngine
from src.models import Priority


def make_mock_llm(single_task: bool = True):
    """Mock LLM that returns appropriate JSON response based on input."""
    mock = MagicMock()
    if single_task:
        mock.complete.return_value = '[{"name":"과제","duration_minutes":60,"priority":"medium","location":null}]'
    else:
        mock.complete.return_value = '[{"name":"과제1","duration_minutes":30,"priority":"high","location":null},{"name":"과제2","duration_minutes":45,"priority":"low","location":null}]'
    return mock


# Strategy: single task input templates
single_task_inputs = st.one_of(
    st.just("과제 완료하기"),
    st.just("책 읽기"),
    st.just("운동하기"),
    st.just("회의 준비"),
    st.just("이메일 쓰기"),
)

# Strategy: multiple task input templates
multi_task_inputs = st.one_of(
    st.just("과제하고 운동하기"),
    st.just("책 읽고 이메일 쓰기"),
    st.just("회의 준비하고 과제 완료하기"),
    st.just("운동하고 책 읽기"),
)


@settings(max_examples=100)
@given(user_input=single_task_inputs)
def test_parse_result_field_completeness(user_input):
    """Property 2: All Task objects have non-empty name, positive duration, valid Priority"""
    mock_llm = make_mock_llm(single_task=True)
    engine = NLPEngine(llm_client=mock_llm)
    result = engine.parse_input(user_input)

    assert result.success
    assert len(result.tasks) > 0

    for task in result.tasks:
        # name is not empty
        assert task.name and task.name.strip() != ""
        # duration is positive
        assert task.duration > timedelta(0)
        # priority is valid Priority enum
        assert isinstance(task.priority, Priority)
        assert task.priority in (Priority.HIGH, Priority.MEDIUM, Priority.LOW)


@settings(max_examples=100)
@given(user_input=multi_task_inputs)
def test_multiple_task_separation(user_input):
    """Property 3: Input with 2+ tasks returns at least 2 individual Task objects"""
    mock_llm = make_mock_llm(single_task=False)
    engine = NLPEngine(llm_client=mock_llm)
    result = engine.parse_input(user_input)

    assert result.success
    assert len(result.tasks) >= 2