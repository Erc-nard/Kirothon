# Feature: ai-scheduler-agent, Unit Tests for NLP Engine

from datetime import timedelta
from unittest.mock import MagicMock
import pytest

from src.nlp_engine import NLPEngine
from src.models import RescheduleType


class TestNLPEngineParsing:
    """NLP Engine 단위 테스트"""

    def test_parse_input_invalid_returns_error(self):
        """Req 1.5: 파싱 불가 입력 시 success=False, error_message 반환"""
        mock_llm = MagicMock()
        mock_llm.complete.return_value = "[]"
        engine = NLPEngine(llm_client=mock_llm)

        result = engine.parse_input("asdfg12345")

        assert result.success is False
        assert result.error_message is not None
        assert result.error_message != ""

    def test_parse_input_no_llm_returns_error(self):
        """LLM 미설정 시 오류 반환"""
        engine = NLPEngine(llm_client=None)

        result = engine.parse_input("과제하기")

        assert result.success is False
        assert "설정되지 않았습니다" in result.error_message

    def test_parse_reschedule_request_extend(self):
        """Req 8.1: 일정 연장 요청 파싱"""
        mock_llm = MagicMock()
        mock_llm.complete.return_value = '{"type":"extend","target_task_id":"task-123","new_duration_minutes":90,"reason":"시간不够"}'
        engine = NLPEngine(llm_client=mock_llm)

        intent = engine.parse_reschedule_request("과제 시간을 늘려줘")

        assert intent is not None
        assert intent.type == RescheduleType.EXTEND
        assert intent.target_task_id == "task-123"
        assert intent.new_duration == timedelta(minutes=90)

    def test_parse_reschedule_request_cancel(self):
        """Req 8.1: 일정 취소 요청 파싱"""
        mock_llm = MagicMock()
        mock_llm.complete.return_value = '{"type":"cancel","target_task_id":"task-456","reason":"취소"}'
        engine = NLPEngine(llm_client=mock_llm)

        intent = engine.parse_reschedule_request("오늘 회의 취소해줘")

        assert intent is not None
        assert intent.type == RescheduleType.CANCEL

    def test_parse_reschedule_request_reorder(self):
        """Req 8.1: 일정 순서 변경 요청 파싱"""
        mock_llm = MagicMock()
        mock_llm.complete.return_value = '{"type":"reorder","target_task_id":"task-789","reason":"순서 변경"}'
        engine = NLPEngine(llm_client=mock_llm)

        intent = engine.parse_reschedule_request("일정 순서를 바꿔줘")

        assert intent is not None
        assert intent.type == RescheduleType.REORDER

    def test_parse_reschedule_request_no_llm_returns_none(self):
        """LLM 미설정 시 reschedule 파싱 None 반환"""
        engine = NLPEngine(llm_client=None)

        intent = engine.parse_reschedule_request("시간 늘려줘")

        assert intent is None