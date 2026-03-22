from dataclasses import dataclass, field
from datetime import datetime, date, timedelta
from enum import Enum
from typing import Optional
import uuid


class Priority(Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RescheduleType(Enum):
    EXTEND = "extend"
    CANCEL = "cancel"
    REORDER = "reorder"
    SHORTEN = "shorten"


class SpecialSituationType(Enum):
    HOLIDAY = "holiday"
    EXAM_PERIOD = "exam_period"
    CUSTOM = "custom"


class MessengerPlatform(Enum):
    SLACK = "slack"
    DISCORD = "discord"
    TELEGRAM = "telegram"


@dataclass
class Task:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    duration: timedelta = field(default_factory=lambda: timedelta(hours=1))
    priority: Priority = Priority.MEDIUM
    location: Optional[str] = None
    is_splittable: bool = True


@dataclass
class FixedSchedule:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    start_time: datetime = field(default_factory=datetime.now)
    end_time: datetime = field(default_factory=datetime.now)
    recurrence: Optional[str] = None
    location: Optional[str] = None
    is_active: bool = True


@dataclass
class TimeSlot:
    start: datetime = field(default_factory=datetime.now)
    end: datetime = field(default_factory=datetime.now)

    @property
    def duration(self) -> timedelta:
        return self.end - self.start


@dataclass
class PlacedTask:
    task: Task = field(default_factory=Task)
    time_slot: TimeSlot = field(default_factory=TimeSlot)
    user_id: str = ""
    date: date = field(default_factory=date.today)
    is_completed: bool = False


@dataclass
class RescheduleIntent:
    type: RescheduleType = RescheduleType.EXTEND
    target_task_id: str = ""
    new_duration: Optional[timedelta] = None
    reason: str = ""


@dataclass
class SpecialSituation:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    type: SpecialSituationType = SpecialSituationType.CUSTOM
    start_date: date = field(default_factory=date.today)
    end_date: date = field(default_factory=date.today)
    description: str = ""
    affected_schedule_ids: list[str] = field(default_factory=list)


@dataclass
class Message:
    user_id: str = ""
    platform: MessengerPlatform = MessengerPlatform.SLACK
    content: str = ""
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class ConversationContext:
    user_id: str = ""
    messages: list[Message] = field(default_factory=list)
    max_history: int = 20


@dataclass
class WeatherInfo:
    location: str = ""
    date: date = field(default_factory=date.today)
    temperature: float = 0.0
    feels_like: float = 0.0
    condition: str = ""
    precipitation_probability: int = 0
    humidity: Optional[int] = None
    wind_speed: Optional[float] = None
    fetched_at: datetime = field(default_factory=datetime.now)


@dataclass
class DailySummary:
    user_id: str = ""
    date: date = field(default_factory=date.today)
    fixed_schedules: list[FixedSchedule] = field(default_factory=list)
    placed_tasks: list[PlacedTask] = field(default_factory=list)
    weather_info: Optional[WeatherInfo] = None
    clothing_recommendation: Optional[str] = None
    generated_at: datetime = field(default_factory=datetime.now)


# Result Types

@dataclass
class ParseResult:
    success: bool = False
    tasks: list[Task] = field(default_factory=list)
    error_message: Optional[str] = None


@dataclass
class PlacementResult:
    placed_tasks: list[PlacedTask] = field(default_factory=list)
    unplaced_tasks: list[Task] = field(default_factory=list)
    has_time_shortage: bool = False


@dataclass
class RescheduleResult:
    success: bool = False
    placed_tasks: list[PlacedTask] = field(default_factory=list)
    unplaced_tasks: list[Task] = field(default_factory=list)
    summary: str = ""


@dataclass
class Result:
    success: bool = False
    message: str = ""
    data: Optional[dict] = None


@dataclass
class SendResult:
    success: bool = False
    message_id: Optional[str] = None
    error: Optional[str] = None
