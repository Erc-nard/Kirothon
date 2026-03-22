import json
from datetime import timedelta
from typing import Optional

from src.models import (
    ParseResult, Task, Priority, RescheduleIntent, RescheduleType
)


class NLPEngine:
    """자연어 입력을 Task 객체 목록으로 변환하는 엔진"""

    def __init__(self, llm_client=None):
        self._llm = llm_client

    def parse_input(self, user_input: str) -> ParseResult:
        if not self._llm:
            return ParseResult(success=False, error_message="LLM 클라이언트가 설정되지 않았습니다.")
        try:
            prompt = (
                "다음 문장에서 할 일 목록을 추출하여 JSON 배열로 반환하세요.\n"
                "각 항목: {\"name\": str, \"duration_minutes\": int, \"priority\": \"high\"|\"medium\"|\"low\", \"location\": str|null}\n"
                "소요 시간 미명시 시 작업 유형 기반 추정, 우선순위 미명시 시 긴급도/중요도 기반 기본값 할당.\n"
                "작업으로 해석 불가 시 빈 배열 반환.\n\n"
                f"입력: {user_input}\n\nJSON:"
            )
            response = self._llm.complete(prompt)
            raw = json.loads(response)
            if not raw:
                return ParseResult(
                    success=False,
                    error_message="입력 내용을 이해하지 못했습니다. 할 일을 좀 더 구체적으로 입력해주세요."
                )
            tasks = [
                Task(
                    name=item["name"],
                    duration=timedelta(minutes=item.get("duration_minutes", 60)),
                    priority=Priority(item.get("priority", "medium")),
                    location=item.get("location"),
                )
                for item in raw
            ]
            return ParseResult(success=True, tasks=tasks)
        except Exception:
            return ParseResult(
                success=False,
                error_message="입력 내용을 이해하지 못했습니다. 할 일을 좀 더 구체적으로 입력해주세요."
            )

    def parse_reschedule_request(self, user_input: str) -> Optional[RescheduleIntent]:
        if not self._llm:
            return None
        try:
            prompt = (
                "다음 문장에서 일정 변경 의도를 추출하여 JSON으로 반환하세요.\n"
                "{\"type\": \"extend\"|\"cancel\"|\"reorder\"|\"shorten\", \"target_task_id\": str, "
                "\"new_duration_minutes\": int|null, \"reason\": str}\n\n"
                f"입력: {user_input}\n\nJSON:"
            )
            response = self._llm.complete(prompt)
            raw = json.loads(response)
            return RescheduleIntent(
                type=RescheduleType(raw.get("type", "extend")),
                target_task_id=raw.get("target_task_id", ""),
                new_duration=timedelta(minutes=raw["new_duration_minutes"]) if raw.get("new_duration_minutes") else None,
                reason=raw.get("reason", ""),
            )
        except Exception:
            return None

    def serialize_tasks(self, tasks: list[Task]) -> str:
        return json.dumps([
            {
                "id": t.id,
                "name": t.name,
                "duration_seconds": int(t.duration.total_seconds()),
                "priority": t.priority.value,
                "location": t.location,
                "is_splittable": t.is_splittable,
            }
            for t in tasks
        ], ensure_ascii=False)

    def deserialize_tasks(self, json_str: str) -> list[Task]:
        raw = json.loads(json_str)
        return [
            Task(
                id=item["id"],
                name=item["name"],
                duration=timedelta(seconds=item["duration_seconds"]),
                priority=Priority(item["priority"]),
                location=item.get("location"),
                is_splittable=item.get("is_splittable", True),
            )
            for item in raw
        ]
