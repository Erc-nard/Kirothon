"""DynamoDB CRUD Repository for AI-Scheduler Agent"""
from datetime import datetime, date, timedelta
from typing import Optional
from dataclasses import asdict

try:
    import boto3
    from boto3.dynamodb.conditions import Key
    BOTO3_AVAILABLE = True
except ImportError:
    BOTO3_AVAILABLE = False

from src.models import (
    FixedSchedule, Task, PlacedTask, TimeSlot, ConversationContext,
    Message, SpecialSituation, Priority, MessengerPlatform,
)


def _serialize_datetime(dt: datetime) -> str:
    return dt.isoformat() if dt else None


def _deserialize_datetime(s: str) -> datetime:
    return datetime.fromisoformat(s) if s else None


def _serialize_date(d: date) -> str:
    return d.isoformat() if d else None


def _deserialize_date(s: str) -> date:
    return date.fromisoformat(s) if s else None


def _serialize_timedelta(td: timedelta) -> int:
    return int(td.total_seconds()) if td else None


def _deserialize_timedelta(seconds: int) -> timedelta:
    return timedelta(seconds=seconds) if seconds else None


def _serialize_priority(p: Priority) -> str:
    return p.value if p else None


def _deserialize_priority(s: str) -> Priority:
    return Priority(s) if s else None


def _serialize_platform(p: MessengerPlatform) -> str:
    return p.value if p else None


def _deserialize_platform(s: str) -> MessengerPlatform:
    return MessengerPlatform(s) if s else None


class DynamoDBRepository:
    """DynamoDB CRUD Repository"""

    def __init__(self, table_names: Optional[dict] = None):
        if not BOTO3_AVAILABLE:
            raise ImportError("boto3 is required for DynamoDB repository")
        self._dynamodb = boto3.resource('dynamodb')
        self._tables = table_names or {
            'users': 'Users',
            'fixed_schedules': 'FixedSchedules',
            'placed_tasks': 'PlacedTasks',
            'special_situations': 'SpecialSituations',
            'conversation_contexts': 'ConversationContexts',
            'travel_time_cache': 'TravelTimeCache',
        }

    def _table(self, name: str):
        return self._dynamodb.Table(self._tables[name])

    # ── Users ────────────────────────────────────────────────────────────────

    def get_user(self, user_id: str) -> Optional[dict]:
        resp = self._table('users').get_item(Key={'user_id': user_id})
        return resp.get('Item')

    def put_user(self, user_id: str, platform: str, timezone: str = "Asia/Seoul",
                 notification_time: str = "09:00", settings: dict = None) -> None:
        item = {
            'user_id': user_id,
            'platform': platform,
            'timezone': timezone,
            'notification_time': notification_time,
            'settings': settings or {},
        }
        self._table('users').put_item(Item=item)

    def delete_user(self, user_id: str) -> None:
        self._table('users').delete_item(Key={'user_id': user_id})

    def list_users(self) -> list[dict]:
        resp = self._table('users').scan()
        return resp.get('Items', [])

    # ── FixedSchedules ──────────────────────────────────────────────────────

    def get_fixed_schedule(self, user_id: str, schedule_id: str) -> Optional[FixedSchedule]:
        resp = self._table('fixed_schedules').get_item(
            Key={'user_id': user_id, 'schedule_id': schedule_id}
        )
        item = resp.get('Item')
        if not item:
            return None
        return FixedSchedule(
            id=item['schedule_id'],
            name=item.get('name', ''),
            start_time=_deserialize_datetime(item.get('start_time')),
            end_time=_deserialize_datetime(item.get('end_time')),
            recurrence=item.get('recurrence'),
            location=item.get('location'),
            is_active=item.get('is_active', True),
        )

    def put_fixed_schedule(self, user_id: str, schedule: FixedSchedule) -> None:
        item = {
            'user_id': user_id,
            'schedule_id': schedule.id,
            'name': schedule.name,
            'start_time': _serialize_datetime(schedule.start_time),
            'end_time': _serialize_datetime(schedule.end_time),
            'recurrence': schedule.recurrence,
            'location': schedule.location,
            'is_active': schedule.is_active,
        }
        self._table('fixed_schedules').put_item(Item=item)

    def delete_fixed_schedule(self, user_id: str, schedule_id: str) -> None:
        self._table('fixed_schedules').delete_item(
            Key={'user_id': user_id, 'schedule_id': schedule_id}
        )

    def list_fixed_schedules(self, user_id: str) -> list[FixedSchedule]:
        resp = self._table('fixed_schedules').query(
            KeyConditionExpression=Key('user_id').eq(user_id)
        )
        return [
            FixedSchedule(
                id=item['schedule_id'],
                name=item.get('name', ''),
                start_time=_deserialize_datetime(item.get('start_time')),
                end_time=_deserialize_datetime(item.get('end_time')),
                recurrence=item.get('recurrence'),
                location=item.get('location'),
                is_active=item.get('is_active', True),
            )
            for item in resp.get('Items', [])
        ]

    # ── PlacedTasks ─────────────────────────────────────────────────────────

    def get_placed_task(self, user_id: str, date_str: str, task_id: str) -> Optional[PlacedTask]:
        sk = f"{date_str}#{task_id}"
        resp = self._table('placed_tasks').get_item(
            Key={'user_id': user_id, 'sk': sk}
        )
        item = resp.get('Item')
        if not item:
            return None
        return self._deserialize_placed_task(item)

    def put_placed_task(self, user_id: str, placed_task: PlacedTask) -> None:
        date_str = placed_task.date.isoformat()
        sk = f"{date_str}#{placed_task.task.id}"
        item = {
            'user_id': user_id,
            'sk': sk,
            'date': date_str,
            'task_id': placed_task.task.id,
            'task_name': placed_task.task.name,
            'task_duration': _serialize_timedelta(placed_task.task.duration),
            'task_priority': _serialize_priority(placed_task.task.priority),
            'task_location': placed_task.task.location,
            'task_splittable': placed_task.task.is_splittable,
            'slot_start': _serialize_datetime(placed_task.time_slot.start),
            'slot_end': _serialize_datetime(placed_task.time_slot.end),
            'is_completed': placed_task.is_completed,
        }
        self._table('placed_tasks').put_item(Item=item)

    def delete_placed_task(self, user_id: str, date_str: str, task_id: str) -> None:
        sk = f"{date_str}#{task_id}"
        self._table('placed_tasks').delete_item(
            Key={'user_id': user_id, 'sk': sk}
        )

    def list_placed_tasks(self, user_id: str, target_date: date) -> list[PlacedTask]:
        date_str = target_date.isoformat()
        resp = self._table('placed_tasks').query(
            KeyConditionExpression=Key('user_id').eq(user_id),
            FilterExpression=Key('date').eq(date_str)
        )
        return [self._deserialize_placed_task(item) for item in resp.get('Items', [])]

    def _deserialize_placed_task(self, item: dict) -> PlacedTask:
        task = Task(
            id=item.get('task_id', ''),
            name=item.get('task_name', ''),
            duration=_deserialize_timedelta(item.get('task_duration', 3600)),
            priority=_deserialize_priority(item.get('task_priority', 'medium')),
            location=item.get('task_location'),
            is_splittable=item.get('task_splittable', True),
        )
        time_slot = TimeSlot(
            start=_deserialize_datetime(item.get('slot_start')),
            end=_deserialize_datetime(item.get('slot_end')),
        )
        return PlacedTask(
            task=task,
            time_slot=time_slot,
            user_id=item['user_id'],
            date=_deserialize_date(item.get('date')),
            is_completed=item.get('is_completed', False),
        )

    # ── SpecialSituations ───────────────────────────────────────────────────

    def get_special_situation(self, user_id: str, situation_id: str) -> Optional[dict]:
        resp = self._table('special_situations').get_item(
            Key={'user_id': user_id, 'situation_id': situation_id}
        )
        return resp.get('Item')

    def put_special_situation(self, user_id: str, situation: SpecialSituation) -> None:
        item = {
            'user_id': user_id,
            'situation_id': situation.id,
            'type': situation.type.value,
            'start_date': _serialize_date(situation.start_date),
            'end_date': _serialize_date(situation.end_date),
            'description': situation.description,
            'affected_schedule_ids': situation.affected_schedule_ids,
        }
        self._table('special_situations').put_item(Item=item)

    def delete_special_situation(self, user_id: str, situation_id: str) -> None:
        self._table('special_situations').delete_item(
            Key={'user_id': user_id, 'situation_id': situation_id}
        )

    def list_special_situations(self, user_id: str) -> list[dict]:
        resp = self._table('special_situations').query(
            KeyConditionExpression=Key('user_id').eq(user_id)
        )
        return resp.get('Items', [])

    # ── ConversationContexts ────────────────────────────────────────────────

    def get_conversation_context(self, user_id: str) -> Optional[ConversationContext]:
        resp = self._table('conversation_contexts').get_item(
            Key={'user_id': user_id}
        )
        item = resp.get('Item')
        if not item:
            return None
        messages = []
        for msg in item.get('messages', []):
            messages.append(Message(
                user_id=msg.get('user_id', ''),
                platform=_deserialize_platform(msg.get('platform')),
                content=msg.get('content', ''),
                timestamp=_deserialize_datetime(msg.get('timestamp')),
            ))
        return ConversationContext(
            user_id=user_id,
            messages=messages,
            max_history=item.get('max_history', 20),
        )

    def put_conversation_context(self, user_id: str, context: ConversationContext) -> None:
        messages = [
            {
                'user_id': m.user_id,
                'platform': _serialize_platform(m.platform),
                'content': m.content,
                'timestamp': _serialize_datetime(m.timestamp),
            }
            for m in context.messages
        ]
        item = {
            'user_id': user_id,
            'messages': messages,
            'max_history': context.max_history,
            'updated_at': _serialize_datetime(datetime.now()),
        }
        self._table('conversation_contexts').put_item(Item=item)

    def delete_conversation_context(self, user_id: str) -> None:
        self._table('conversation_contexts').delete_item(Key={'user_id': user_id})

    # ── TravelTimeCache ─────────────────────────────────────────────────────

    def get_travel_time(self, origin: str, destination: str) -> Optional[dict]:
        pk = f"{origin}#{destination}"
        resp = self._table('travel_time_cache').get_item(Key={'pk': pk})
        return resp.get('Item')

    def put_travel_time(self, origin: str, destination: str,
                        duration: timedelta, source: str = "table") -> None:
        pk = f"{origin}#{destination}"
        item = {
            'pk': pk,
            'origin': origin,
            'destination': destination,
            'duration': _serialize_timedelta(duration),
            'source': source,
            'cached_at': _serialize_datetime(datetime.now()),
        }
        self._table('travel_time_cache').put_item(Item=item)