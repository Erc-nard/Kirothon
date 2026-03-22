# Feature: ai-scheduler-agent, Property 1: Task Serialization Round-trip
# Feature: ai-scheduler-agent, Property 21: WeatherInfo Serialization Round-trip

from datetime import timedelta, date, datetime
from hypothesis import given, settings, strategies as st

from src.models import Task, Priority, WeatherInfo
from src.nlp_engine import NLPEngine
from src.weather_service import WeatherService


nlp = NLPEngine()
weather_svc = WeatherService()

priority_st = st.sampled_from(list(Priority))

task_st = st.builds(
    Task,
    name=st.text(min_size=1, max_size=50),
    duration=st.integers(min_value=1, max_value=1440).map(lambda m: timedelta(minutes=m)),
    priority=priority_st,
    location=st.one_of(st.none(), st.text(min_size=1, max_size=30)),
    is_splittable=st.booleans(),
)


@settings(max_examples=100)
@given(tasks=st.lists(task_st, min_size=0, max_size=10))
def test_task_serialization_roundtrip(tasks):
    """Property 1: serialize_tasks -> deserialize_tasks 왕복 시 원본과 동일"""
    serialized = nlp.serialize_tasks(tasks)
    restored = nlp.deserialize_tasks(serialized)
    assert len(restored) == len(tasks)
    for orig, rest in zip(tasks, restored):
        assert orig.id == rest.id
        assert orig.name == rest.name
        assert orig.duration == rest.duration
        assert orig.priority == rest.priority
        assert orig.location == rest.location
        assert orig.is_splittable == rest.is_splittable


weather_st = st.builds(
    WeatherInfo,
    location=st.text(min_size=0, max_size=30),
    date=st.dates(min_value=date(2020, 1, 1), max_value=date(2030, 12, 31)),
    temperature=st.floats(min_value=-50.0, max_value=60.0, allow_nan=False),
    feels_like=st.floats(min_value=-50.0, max_value=60.0, allow_nan=False),
    condition=st.text(min_size=0, max_size=30),
    precipitation_probability=st.integers(min_value=0, max_value=100),
    humidity=st.one_of(st.none(), st.integers(min_value=0, max_value=100)),
    wind_speed=st.one_of(st.none(), st.floats(min_value=0.0, max_value=100.0, allow_nan=False)),
    fetched_at=st.datetimes(min_value=datetime(2020, 1, 1), max_value=datetime(2030, 12, 31)),
)


@settings(max_examples=100)
@given(wi=weather_st)
def test_weather_serialization_roundtrip(wi):
    """Property 21: serialize_weather -> deserialize_weather 왕복 시 원본과 동일"""
    serialized = weather_svc.serialize_weather(wi)
    restored = weather_svc.deserialize_weather(serialized)
    assert restored.location == wi.location
    assert restored.date == wi.date
    assert abs(restored.temperature - wi.temperature) < 1e-6
    assert abs(restored.feels_like - wi.feels_like) < 1e-6
    assert restored.condition == wi.condition
    assert restored.precipitation_probability == wi.precipitation_probability
    assert restored.humidity == wi.humidity
    if wi.wind_speed is None:
        assert restored.wind_speed is None
    else:
        assert abs(restored.wind_speed - wi.wind_speed) < 1e-6
