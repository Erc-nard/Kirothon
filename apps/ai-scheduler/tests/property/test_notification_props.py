# Feature: ai-scheduler-agent, Property 14: Conversation Context Preservation

from datetime import datetime
from hypothesis import given, settings, strategies as st

from src.models import Message, ConversationContext, MessengerPlatform
from src.mcp_server import MCPServer
from src.messenger_gateway import MessengerGateway


USER = "test_user"


class MockLLM:
    def complete(self, prompt: str) -> str:
        return "응답"


@given(content=st.text(min_size=1, max_size=200))
@settings(max_examples=100)
def test_conversation_context_preservation(content):
    """Property 14: handle_message 호출 후 get_context(user_id).messages에 content 포함"""
    gateway = MessengerGateway()
    llm = MockLLM()
    mcp = MCPServer(gateway=gateway, llm_client=llm)

    message = Message(
        user_id=USER,
        platform=MessengerPlatform.SLACK,
        content=content,
    )

    mcp.handle_message(message)

    ctx = mcp.get_context(USER)
    contents = [m.content for m in ctx.messages]

    assert content in contents


# Feature: ai-scheduler-agent, Property 15: Notification Required Information

from datetime import datetime, date, timedelta
from unittest.mock import MagicMock

from src.models import PlacedTask, Task, TimeSlot
from src.notification_service import NotificationService
from src.messenger_gateway import MessengerGateway


@given(task_name=st.text(min_size=1, max_size=50))
@settings(max_examples=100)
def test_notification_includes_required_info(task_name):
    """Property 15: 알림 메시지에 task.name, start 시간, end 시간 모두 포함"""
    mock_gateway = MagicMock()
    mock_gateway.send_message.return_value = MagicMock(success=True)
    service = NotificationService(gateway=mock_gateway)

    task = Task(name=task_name, duration=timedelta(hours=1))
    time_slot = TimeSlot(
        start=datetime(2024, 1, 15, 10, 0),
        end=datetime(2024, 1, 15, 11, 0)
    )
    placed_task = PlacedTask(
        task=task,
        time_slot=time_slot,
        user_id="user123",
        date=date(2024, 1, 15)
    )

    service.send_start_notification(placed_task)

    call_args = mock_gateway.send_message.call_args
    content = call_args[0][2]

    assert task_name in content
    assert "10:00" in content
    assert "11:00" in content