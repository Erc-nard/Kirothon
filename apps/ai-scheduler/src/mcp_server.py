from src.models import (
    Message, ConversationContext, SendResult,
)
from src.messenger_gateway import MessengerGateway


class MCPServer:
    """MCP 기반 LLM-메신저 대화 중계 서버"""

    def __init__(self, gateway: MessengerGateway, nlp_engine=None,
                 scheduler=None, llm_client=None, repository=None):
        self._gateway = gateway
        self._nlp = nlp_engine
        self._scheduler = scheduler
        self._llm = llm_client
        self._repository = repository
        self._contexts: dict[str, ConversationContext] = {}

    def handle_message(self, message: Message) -> str:
        ctx = self.get_context(message.user_id)
        ctx.messages.append(message)
        if len(ctx.messages) > ctx.max_history:
            ctx.messages = ctx.messages[-ctx.max_history:]

        response_text = self._process(message, ctx)
        response_msg = Message(
            user_id="system",
            platform=message.platform,
            content=response_text,
        )
        self.update_context(message.user_id, message, response_msg)
        return response_text

    def get_context(self, user_id: str) -> ConversationContext:
        if user_id not in self._contexts:
            if self._repository:
                db_ctx = self._repository.get_conversation_context(user_id)
                if db_ctx:
                    self._contexts[user_id] = db_ctx
                else:
                    self._contexts[user_id] = ConversationContext(user_id=user_id)
            else:
                self._contexts[user_id] = ConversationContext(user_id=user_id)
        return self._contexts[user_id]

    def update_context(self, user_id: str, message: Message, response: Message) -> None:
        ctx = self.get_context(user_id)
        if response not in ctx.messages:
            ctx.messages.append(response)
        if len(ctx.messages) > ctx.max_history:
            ctx.messages = ctx.messages[-ctx.max_history:]
        if self._repository:
            self._repository.put_conversation_context(user_id, ctx)

    def _process(self, message: Message, ctx: ConversationContext) -> str:
        if not self._llm:
            return "LLM 클라이언트가 설정되지 않았습니다."
        history = "\n".join(f"{m.user_id}: {m.content}" for m in ctx.messages[-10:])
        prompt = f"대화 기록:\n{history}\n\n사용자 메시지: {message.content}\n\n응답:"
        try:
            return self._llm.complete(prompt)
        except Exception:
            return "일시적인 오류가 발생했습니다. 잠시 후 다시 시도해주세요."
