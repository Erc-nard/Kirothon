# 설계 문서 (Design Document)

## 개요 (Overview)

AI-Scheduler Agent는 자연어 기반 지능형 일정 관리 비서 시스템이다. 사용자가 메신저(Slack, Discord, Telegram)를 통해 자연어로 할 일을 입력하면, LLM이 작업 항목을 추출하고, 기존 고정 시간표의 유휴 시간에 우선순위 기반으로 자동 배치한다. 이동 시간 고려, 일정 재조정, 알림, 일일 요약 등의 기능을 제공한다.

시스템은 다음 핵심 모듈로 구성된다:
- **NLP Engine**: LLM 기반 자연어 파싱 및 Task 추출
- **Scheduler**: 유휴 시간 계산 및 우선순위 기반 작업 배치
- **Rescheduling Engine**: 일정 변경 시 자동 재배치
- **Messenger Gateway**: 멀티 메신저 양방향 통신
- **MCP Server**: LLM-메신저 간 대화 중계 및 컨텍스트 관리
- **Notification Service**: 일정 알림 전송
- **Daily Summary Service**: 일일 요약 생성 및 전송
- **Weather Service**: 날씨 정보 조회 및 옷차림 추천
- **Travel Time Calculator**: 장소 간 이동 시간 계산

### 기술 스택 (Tech Stack)

| 구분 | 기술 |
|------|------|
| 언어 | Python 3.10+ |
| LLM | GPT-4o 또는 Claude 3.5 (교체 가능) |
| 프로토콜 | MCP (Model Context Protocol) |
| 서버리스 | AWS Lambda + EventBridge |
| 메신저 | Slack, Discord, Telegram |
| 데이터베이스 | DynamoDB (서버리스 환경 최적화) |
| 직렬화 | JSON |
| 외부 API | 지도 API (Google Maps / Kakao Map, 선택적), 날씨 API (OpenWeatherMap / 기상청 API, 선택적) |

## 아키텍처 (Architecture)

### 시스템 아키텍처 다이어그램

```mermaid
graph TB
    subgraph Messengers["메신저 (Messengers)"]
        Slack[Slack]
        Discord[Discord]
        Telegram[Telegram]
    end

    subgraph Gateway["Messenger Gateway (AWS Lambda)"]
        MG[Messenger Gateway]
    end

    subgraph Core["Core Services (AWS Lambda)"]
        MCP[MCP Server]
        NLP[NLP Engine]
        SCH[Scheduler]
        RSE[Rescheduling Engine]
        TTC[Travel Time Calculator]
    end

    subgraph Notification["Notification Services (AWS Lambda)"]
        NS[Notification Service]
        DSS[Daily Summary Service]
        WS[Weather Service]
    end

    subgraph Storage["데이터 저장소"]
        DB[(DynamoDB)]
    end

    subgraph External["외부 서비스"]
        LLM[LLM API<br/>GPT-4o / Claude 3.5]
        MAP[지도 API<br/>Google Maps / Kakao]
        WEATHER[날씨 API<br/>OpenWeatherMap / 기상청]
    end

    Slack --> MG
    Discord --> MG
    Telegram --> MG
    MG <--> MCP
    MCP <--> LLM
    MCP --> NLP
    NLP --> SCH
    SCH --> RSE
    SCH --> TTC
    TTC --> MAP
    SCH --> DB
    RSE --> DB
    NS --> MG
    DSS --> MG
    NS --> DB
    DSS --> DB

    EventBridge[AWS EventBridge] --> NS
    EventBridge --> DSS
    DSS --> WS
    WS --> WEATHER
    WS --> LLM
```

### 요청 처리 흐름 (Request Flow)

```mermaid
sequenceDiagram
    participant U as 사용자
    participant M as 메신저
    participant GW as Messenger Gateway
    participant MCP as MCP Server
    participant LLM as LLM API
    participant NLP as NLP Engine
    participant SCH as Scheduler
    participant DB as DynamoDB

    U->>M: 자연어 메시지 입력
    M->>GW: 메시지 전달
    GW->>MCP: 메시지 + 컨텍스트 전달
    MCP->>LLM: 프롬프트 전송
    LLM-->>MCP: 구조화된 응답
    MCP->>NLP: Task 추출 요청
    NLP-->>MCP: Task 목록 반환
    MCP->>SCH: 일정 배치 요청
    SCH->>DB: 고정 시간표 조회
    DB-->>SCH: Fixed_Schedule 목록
    SCH->>SCH: Empty_Slot 계산 + Task 배치
    SCH->>DB: 배치 결과 저장
    SCH-->>MCP: 배치 결과 반환
    MCP->>LLM: 결과 요약 요청
    LLM-->>MCP: 사용자 친화적 응답
    MCP-->>GW: 응답 전달
    GW-->>M: 메시지 전송
    M-->>U: 일정 확인 메시지
```


## 컴포넌트 및 인터페이스 (Components and Interfaces)

### 1. NLP Engine

자연어 입력을 분석하여 구조화된 Task 객체를 추출하는 모듈이다. LLM API를 호출하여 작업명, 소요 시간, 우선순위를 파싱한다.

```python
class NLPEngine:
    """자연어 입력을 Task 객체 목록으로 변환하는 엔진"""

    def parse_input(self, user_input: str) -> ParseResult:
        """
        자연어 문장을 파싱하여 Task 목록 또는 오류 메시지를 반환한다.
        - 작업명, 소요 시간, 우선순위 추출
        - 소요 시간 미명시 시 LLM 기반 추정
        - 우선순위 미명시 시 긴급도/중요도 기반 기본값 할당
        - 여러 작업 포함 시 개별 Task로 분리
        """
        ...

    def parse_reschedule_request(self, user_input: str) -> RescheduleIntent:
        """
        일정 변경 요청을 파싱하여 변경 의도(연장, 취소, 순서 변경)를 추출한다.
        """
        ...

    def serialize_tasks(self, tasks: list[Task]) -> str:
        """Task 목록을 JSON 문자열로 직렬화한다."""
        ...

    def deserialize_tasks(self, json_str: str) -> list[Task]:
        """JSON 문자열을 Task 목록으로 역직렬화한다."""
        ...
```

### 2. Scheduler

고정 시간표와 유휴 시간을 관리하고, Task를 우선순위 기반으로 배치하는 핵심 모듈이다.

```python
class Scheduler:
    """고정 시간표 관리 및 Task 배치 엔진"""

    def add_fixed_schedule(self, schedule: FixedSchedule) -> Result:
        """고정 일정을 등록한다. 시간 중복 시 충돌 안내를 반환한다."""
        ...

    def update_fixed_schedule(self, schedule_id: str, updates: FixedScheduleUpdate) -> Result:
        """고정 일정을 수정하고 영향받는 Task를 재배치한다."""
        ...

    def delete_fixed_schedule(self, schedule_id: str) -> Result:
        """고정 일정을 삭제하고 확보된 시간을 Empty_Slot으로 전환한다."""
        ...

    def calculate_empty_slots(self, date: date) -> list[TimeSlot]:
        """특정 날짜의 Fixed_Schedule 사이 유휴 시간 목록을 계산한다."""
        ...

    def place_tasks(self, tasks: list[Task], date: date) -> PlacementResult:
        """
        Task 목록을 우선순위 순으로 Empty_Slot에 배치한다.
        - 우선순위 높은 Task 우선 배치
        - 소요 시간이 슬롯보다 긴 경우 분할 배치
        - 이동 시간 버퍼 확보
        - 배치 불가 Task 목록 반환
        """
        ...

    def validate_no_overlap(self, date: date) -> bool:
        """배치된 모든 Task가 Fixed_Schedule과 겹치지 않는지 검증한다."""
        ...

    def apply_special_situation(self, situation: SpecialSituation) -> Result:
        """특수 상황(공휴일, 시험 기간)을 적용한다."""
        ...

    def restore_from_special_situation(self, situation_id: str) -> Result:
        """특수 상황 종료 시 원래 설정을 복원한다."""
        ...
```

### 3. Rescheduling Engine

일정 변경 요청 시 이후 일정을 자동으로 재배치하는 엔진이다.

```python
class ReschedulingEngine:
    """일정 변경 시 자동 재배치 엔진"""

    def reschedule(self, intent: RescheduleIntent, date: date) -> RescheduleResult:
        """
        변경 의도에 따라 이후 모든 Task를 재배치한다.
        - Fixed_Schedule 충돌 방지 보장
        - 배치 불가 Task 목록 포함
        - 변경된 일정 요약 생성
        """
        ...
```

### 4. Travel Time Calculator

장소 이동이 필요한 일정 간 이동 시간을 계산하는 모듈이다.

```python
class TravelTimeCalculator:
    """장소 간 이동 시간 계산 모듈"""

    def calculate(self, origin: str, destination: str) -> timedelta:
        """
        두 장소 간 이동 시간을 계산한다.
        - 지도 API 설정 시: 실시간 이동 시간 조회
        - 지도 API 미설정 시: 사전 정의 테이블 참조
        """
        ...

    def has_map_api(self) -> bool:
        """지도 API 설정 여부를 반환한다."""
        ...
```

### 5. Messenger Gateway

멀티 메신저와의 양방향 통신을 담당하는 게이트웨이이다.

```python
class MessengerGateway:
    """멀티 메신저 양방향 통신 게이트웨이"""

    def receive_message(self, platform: str, payload: dict) -> Message:
        """메신저로부터 메시지를 수신하여 통합 Message 객체로 변환한다."""
        ...

    def send_message(self, user_id: str, platform: str, content: str) -> SendResult:
        """사용자의 메신저로 메시지를 전송한다."""
        ...

    def retry_connection(self, platform: str, max_retries: int = 3) -> bool:
        """연결 실패 시 재시도한다. 실패 사유를 로그에 기록한다."""
        ...
```

### 6. MCP Server

LLM과 메신저 간 대화를 중계하고 컨텍스트를 관리하는 서버이다.

```python
class MCPServer:
    """MCP 기반 LLM-메신저 대화 중계 서버"""

    def handle_message(self, message: Message) -> Response:
        """수신 메시지를 처리하고 LLM 응답을 생성한다."""
        ...

    def get_context(self, user_id: str) -> ConversationContext:
        """사용자의 대화 컨텍스트를 조회한다."""
        ...

    def update_context(self, user_id: str, message: Message, response: Response) -> None:
        """대화 컨텍스트를 업데이트한다."""
        ...
```

### 7. Notification Service

일정 시작/종료 알림 및 미달성 알림을 전송하는 서비스이다.

```python
class NotificationService:
    """일정 알림 전송 서비스"""

    def send_start_notification(self, task: PlacedTask) -> SendResult:
        """Task 시작 알림을 전송한다. Task명, 시작/종료 시간 포함."""
        ...

    def send_end_notification(self, task: PlacedTask) -> SendResult:
        """Task 종료 알림을 전송한다."""
        ...

    def send_incomplete_notification(self, task: PlacedTask) -> SendResult:
        """미달성 알림을 전송한다."""
        ...
```

### 8. Daily Summary Service

매일 아침 확정 시간표 요약을 생성하여 전송하는 서비스이다. 날씨 정보와 옷차림 추천도 함께 포함한다.

```python
class DailySummaryService:
    """일일 요약 생성 및 전송 서비스"""

    def generate_summary(self, user_id: str, date: date) -> DailySummary:
        """해당 날짜의 Fixed_Schedule + 배치된 Task를 시간순 정렬하여 요약을 생성한다. 날씨 정보와 옷차림 추천을 포함한다."""
        ...

    def send_summary(self, user_id: str, summary: DailySummary) -> SendResult:
        """생성된 요약을 사용자의 메신저로 전송한다."""
        ...
```

### 9. Weather Service

외부 날씨 API를 통해 당일 날씨 정보를 조회하고, LLM을 활용하여 날씨에 적합한 옷차림을 추천하는 서비스이다.

```python
class WeatherService:
    """날씨 정보 조회 및 옷차림 추천 서비스"""

    def fetch_weather(self, location: str, date: date) -> WeatherInfo:
        """
        외부 날씨 API를 호출하여 해당 위치의 당일 날씨 정보를 조회한다.
        - 기온, 체감 온도, 날씨 상태, 강수 확률 포함
        - API 호출 실패 시 오류를 로그에 기록하고 None 반환
        """
        ...

    def recommend_clothing(self, weather_info: WeatherInfo) -> str:
        """
        LLM을 활용하여 날씨 정보에 기반한 옷차림 추천 메시지를 생성한다.
        - 기온, 체감 온도, 강수 확률 등을 고려
        - 사용자 친화적인 자연어 추천 메시지 반환
        """
        ...

    def serialize_weather(self, weather_info: WeatherInfo) -> str:
        """WeatherInfo 객체를 JSON 문자열로 직렬화한다."""
        ...

    def deserialize_weather(self, json_str: str) -> WeatherInfo:
        """JSON 문자열을 WeatherInfo 객체로 역직렬화한다."""
        ...
```


## 데이터 모델 (Data Models)

### 핵심 데이터 모델

```python
from dataclasses import dataclass, field
from datetime import datetime, date, timedelta
from enum import Enum
from typing import Optional
import uuid


class Priority(Enum):
    """작업 우선순위"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RescheduleType(Enum):
    """일정 변경 유형"""
    EXTEND = "extend"       # 시간 연장
    CANCEL = "cancel"       # 취소
    REORDER = "reorder"     # 순서 변경
    SHORTEN = "shorten"     # 시간 단축


class SpecialSituationType(Enum):
    """특수 상황 유형"""
    HOLIDAY = "holiday"         # 공휴일
    EXAM_PERIOD = "exam_period" # 시험 기간
    CUSTOM = "custom"           # 사용자 정의


class MessengerPlatform(Enum):
    """지원 메신저 플랫폼"""
    SLACK = "slack"
    DISCORD = "discord"
    TELEGRAM = "telegram"


@dataclass
class Task:
    """사용자 작업 항목"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    duration: timedelta = timedelta(hours=1)
    priority: Priority = Priority.MEDIUM
    location: Optional[str] = None
    is_splittable: bool = True


@dataclass
class FixedSchedule:
    """고정 시간표 항목"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    start_time: datetime = field(default_factory=datetime.now)
    end_time: datetime = field(default_factory=datetime.now)
    recurrence: Optional[str] = None  # "weekly", "daily", "biweekly" 등
    location: Optional[str] = None
    is_active: bool = True


@dataclass
class TimeSlot:
    """시간 구간 (유휴 시간 또는 배치된 시간)"""
    start: datetime = field(default_factory=datetime.now)
    end: datetime = field(default_factory=datetime.now)

    @property
    def duration(self) -> timedelta:
        return self.end - self.start


@dataclass
class PlacedTask:
    """배치된 작업 항목"""
    task: Task = field(default_factory=Task)
    time_slot: TimeSlot = field(default_factory=TimeSlot)
    user_id: str = ""
    date: date = field(default_factory=date.today)
    is_completed: bool = False


@dataclass
class RescheduleIntent:
    """일정 변경 의도"""
    type: RescheduleType = RescheduleType.EXTEND
    target_task_id: str = ""
    new_duration: Optional[timedelta] = None
    reason: str = ""


@dataclass
class SpecialSituation:
    """특수 상황"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    type: SpecialSituationType = SpecialSituationType.CUSTOM
    start_date: date = field(default_factory=date.today)
    end_date: date = field(default_factory=date.today)
    description: str = ""
    affected_schedule_ids: list[str] = field(default_factory=list)


@dataclass
class Message:
    """통합 메시지 객체"""
    user_id: str = ""
    platform: MessengerPlatform = MessengerPlatform.SLACK
    content: str = ""
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class ConversationContext:
    """대화 컨텍스트"""
    user_id: str = ""
    messages: list[Message] = field(default_factory=list)
    max_history: int = 20


@dataclass
class DailySummary:
    """일일 요약"""
    user_id: str = ""
    date: date = field(default_factory=date.today)
    fixed_schedules: list[FixedSchedule] = field(default_factory=list)
    placed_tasks: list[PlacedTask] = field(default_factory=list)
    weather_info: Optional['WeatherInfo'] = None
    clothing_recommendation: Optional[str] = None
    generated_at: datetime = field(default_factory=datetime.now)


@dataclass
class WeatherInfo:
    """날씨 정보"""
    location: str = ""
    date: date = field(default_factory=date.today)
    temperature: float = 0.0          # 기온 (섭씨, °C)
    feels_like: float = 0.0           # 체감 온도 (섭씨, °C)
    condition: str = ""               # 날씨 상태 (맑음, 흐림, 비 등)
    precipitation_probability: int = 0 # 강수 확률 (0~100, %)
    humidity: Optional[int] = None     # 습도 (0~100, %)
    wind_speed: Optional[float] = None # 풍속 (m/s)
    fetched_at: datetime = field(default_factory=datetime.now)
```

### 결과 타입 (Result Types)

```python
@dataclass
class ParseResult:
    """NLP 파싱 결과"""
    success: bool = False
    tasks: list[Task] = field(default_factory=list)
    error_message: Optional[str] = None


@dataclass
class PlacementResult:
    """Task 배치 결과"""
    placed_tasks: list[PlacedTask] = field(default_factory=list)
    unplaced_tasks: list[Task] = field(default_factory=list)
    has_time_shortage: bool = False


@dataclass
class RescheduleResult:
    """재배치 결과"""
    success: bool = False
    placed_tasks: list[PlacedTask] = field(default_factory=list)
    unplaced_tasks: list[Task] = field(default_factory=list)
    summary: str = ""


@dataclass
class Result:
    """범용 작업 결과"""
    success: bool = False
    message: str = ""
    data: Optional[dict] = None


@dataclass
class SendResult:
    """메시지 전송 결과"""
    success: bool = False
    message_id: Optional[str] = None
    error: Optional[str] = None
```

### DynamoDB 테이블 설계

| 테이블명 | Partition Key | Sort Key | 주요 속성 |
|----------|--------------|----------|-----------|
| `Users` | `user_id` | - | `platform`, `timezone`, `notification_time`, `settings` |
| `FixedSchedules` | `user_id` | `schedule_id` | `name`, `start_time`, `end_time`, `recurrence`, `location`, `is_active` |
| `PlacedTasks` | `user_id` | `date#task_id` | `task`, `time_slot`, `is_completed` |
| `SpecialSituations` | `user_id` | `situation_id` | `type`, `start_date`, `end_date`, `affected_schedule_ids` |
| `ConversationContexts` | `user_id` | - | `messages` (최근 20개), `updated_at` |
| `TravelTimeCache` | `origin#destination` | - | `duration`, `cached_at`, `source` |


## 정확성 속성 (Correctness Properties)

*정확성 속성(Correctness Property)은 시스템의 모든 유효한 실행에서 참이어야 하는 특성 또는 동작이다. 이는 사람이 읽을 수 있는 명세와 기계가 검증할 수 있는 정확성 보장 사이의 다리 역할을 한다.*

### Property 1: Task 직렬화 왕복 (Task Serialization Round-trip)

*For any* 유효한 Task 객체 목록에 대해, `serialize_tasks`로 직렬화한 후 `deserialize_tasks`로 역직렬화하면 원본과 동일한 Task 객체 목록이 생성되어야 한다.

**Validates: Requirements 2.1, 2.2, 2.3**

### Property 2: NLP 파싱 결과 필수 필드 완전성 (Parse Result Field Completeness)

*For any* 유효한 자연어 작업 입력 문장에 대해, NLP Engine이 반환하는 모든 Task 객체는 작업명(name)이 비어있지 않고, 소요 시간(duration)이 양수이며, 우선순위(priority)가 유효한 Priority 열거형 값이어야 한다.

**Validates: Requirements 1.1, 1.2, 1.3**

### Property 3: 복수 작업 분리 (Multiple Task Separation)

*For any* 2개 이상의 작업을 포함하는 자연어 입력에 대해, NLP Engine은 최소 2개 이상의 개별 Task 객체를 반환해야 한다.

**Validates: Requirements 1.4**

### Property 4: Fixed_Schedule 시간 중복 방지 불변 조건 (Fixed Schedule No-Overlap Invariant)

*For any* Fixed_Schedule 등록 시도에 대해, 기존 Fixed_Schedule과 시간이 겹치는 경우 등록이 거부되어야 하며, 등록 성공 후에는 모든 Fixed_Schedule 쌍 간에 시간 중복이 없어야 한다.

**Validates: Requirements 3.4, 3.5**

### Property 5: 고정 일정 저장 왕복 (Fixed Schedule Storage Round-trip)

*For any* 유효한 FixedSchedule 객체에 대해, `add_fixed_schedule`로 저장한 후 조회하면 원본과 동일한 데이터가 반환되어야 한다.

**Validates: Requirements 3.1**

### Property 6: 고정 일정 삭제 시 유휴 시간 확보 (Fixed Schedule Deletion Frees Slot)

*For any* 등록된 FixedSchedule에 대해, 삭제 후 `calculate_empty_slots`를 호출하면 해당 시간대가 Empty_Slot 목록에 포함되어야 한다.

**Validates: Requirements 3.3**

### Property 7: 고정 일정 수정 후 Task 재배치 유효성 (Fixed Schedule Update Triggers Valid Replacement)

*For any* FixedSchedule 수정에 대해, 수정 후 기존 배치된 Task들이 수정된 Fixed_Schedule과 겹치지 않도록 재배치되어야 한다.

**Validates: Requirements 3.2**

### Property 8: 유휴 시간 계산 정확성 (Empty Slot Calculation Correctness)

*For any* 날짜와 해당 날짜의 Fixed_Schedule 목록에 대해, `calculate_empty_slots`가 반환하는 모든 TimeSlot은 어떤 Fixed_Schedule과도 겹치지 않아야 하며, 모든 Fixed_Schedule 사이의 간격이 빠짐없이 포함되어야 한다.

**Validates: Requirements 4.1**

### Property 9: 우선순위 기반 배치 순서 (Priority-Based Placement Order)

*For any* Task 목록과 Empty_Slot 목록에 대해, 배치 결과에서 우선순위가 높은 Task는 우선순위가 낮은 Task보다 먼저(더 이른 시간대에) 배치되어야 한다.

**Validates: Requirements 4.2**

### Property 10: Task 분할 배치 시 총 시간 보존 (Split Task Total Duration Preservation)

*For any* 단일 Empty_Slot보다 소요 시간이 긴 Task에 대해, 분할 배치된 조각들의 총 소요 시간 합이 원래 Task의 소요 시간과 같아야 한다.

**Validates: Requirements 4.3**

### Property 11: 배치된 Task와 Fixed_Schedule 비충돌 불변 조건 (Placed Task No-Conflict Invariant)

*For any* 배치(초기 배치 또는 재배치) 결과에 대해, 배치된 모든 PlacedTask의 시간대는 해당 날짜의 어떤 Fixed_Schedule과도 겹치지 않아야 한다.

**Validates: Requirements 4.5, 8.3**

### Property 12: 시간 부족 시 미배치 Task 반환 (Unplaced Tasks Returned on Time Shortage)

*For any* 총 소요 시간이 총 유휴 시간을 초과하는 Task 목록에 대해, 배치(초기 또는 재배치) 결과의 `unplaced_tasks`가 비어있지 않아야 하며, 배치된 Task와 미배치 Task의 합이 원래 Task 목록과 같아야 한다.

**Validates: Requirements 4.4, 8.5**

### Property 13: 이동 시간 버퍼 확보 (Travel Time Buffer Guarantee)

*For any* 서로 다른 장소를 가진 연속된 두 일정에 대해, 배치 결과에서 두 일정 사이의 간격이 `Travel_Time_Calculator`가 계산한 이동 시간 이상이어야 한다.

**Validates: Requirements 5.1, 5.2**

### Property 14: 대화 컨텍스트 유지 (Conversation Context Preservation)

*For any* 사용자의 메시지 시퀀스에 대해, 각 메시지 처리 후 `get_context`로 조회한 컨텍스트에 해당 메시지가 포함되어야 한다.

**Validates: Requirements 6.4**

### Property 15: 알림 필수 정보 포함 (Notification Required Information)

*For any* PlacedTask에 대해, 생성된 알림 메시지에는 해당 Task의 이름(name), 시작 시간(start_time), 종료 시간(end_time)이 포함되어야 한다.

**Validates: Requirements 7.4**

### Property 16: 재배치 후 일정 요약 생성 (Reschedule Summary Generation)

*For any* 재배치 요청에 대해, `RescheduleResult`의 `summary` 필드가 비어있지 않아야 한다.

**Validates: Requirements 8.4**

### Property 17: 일일 요약 시간순 정렬 (Daily Summary Chronological Order)

*For any* 날짜의 Fixed_Schedule과 PlacedTask 목록에 대해, `generate_summary`가 반환하는 일일 요약의 항목들은 시작 시간 기준 오름차순으로 정렬되어야 한다.

**Validates: Requirements 9.3**

### Property 18: 특수 상황 등록 시 Fixed_Schedule 비활성화 (Special Situation Deactivates Schedules)

*For any* 특수 상황(공휴일 또는 시험 기간) 등록에 대해, 해당 기간에 속하는 Fixed_Schedule의 `is_active`가 `False`로 설정되어야 한다.

**Validates: Requirements 10.1, 10.3**

### Property 19: 시험 기간 학습 Task 우선순위 상향 (Exam Period Study Task Priority Boost)

*For any* 시험 기간이 활성화된 상태에서, 학습 관련 Task의 우선순위는 원래 우선순위보다 높거나 같아야 한다.

**Validates: Requirements 10.2**

### Property 20: 특수 상황 종료 후 원상 복원 왕복 (Special Situation Restoration Round-trip)

*For any* 특수 상황에 대해, 등록 후 종료하면 영향받은 Fixed_Schedule의 `is_active`가 원래 값으로 복원되어야 한다.

**Validates: Requirements 10.4**

### Property 21: WeatherInfo 직렬화 왕복 (WeatherInfo Serialization Round-trip)

*For any* 유효한 WeatherInfo 객체에 대해, `serialize_weather`로 직렬화한 후 `deserialize_weather`로 역직렬화하면 원본과 동일한 WeatherInfo 객체가 생성되어야 한다.

**Validates: Requirements 11.5, 11.6**

### Property 22: 일일 요약 날씨 정보 포함 (Daily Summary Weather Inclusion)

*For any* 날씨 API가 정상 응답하는 상황에서 생성된 DailySummary에 대해, `weather_info` 필드가 None이 아니어야 하며, `clothing_recommendation` 필드가 비어있지 않은 문자열이어야 한다.

**Validates: Requirements 11.1, 11.2, 11.3**

### Property 23: 날씨 API 실패 시 일일 요약 정상 전송 (Daily Summary Graceful Degradation on Weather API Failure)

*For any* 날씨 API 호출이 실패하는 상황에서, DailySummary는 `weather_info`가 None이더라도 정상적으로 생성되고 전송되어야 한다. Fixed_Schedule과 PlacedTask 정보는 영향받지 않아야 한다.

**Validates: Requirements 11.4**


## 오류 처리 (Error Handling)

### 오류 분류 및 처리 전략

| 오류 유형 | 발생 위치 | 처리 전략 | 사용자 안내 |
|-----------|-----------|-----------|-------------|
| LLM API 호출 실패 | NLP Engine, MCP Server | 최대 3회 재시도 후 실패 시 폴백(fallback) 메시지 반환 | "일시적인 오류가 발생했습니다. 잠시 후 다시 시도해주세요." |
| 자연어 파싱 불가 | NLP Engine | ParseResult에 error_message 설정 | "입력 내용을 이해하지 못했습니다. 할 일을 좀 더 구체적으로 입력해주세요." |
| Fixed_Schedule 시간 충돌 | Scheduler | 등록 거부 + 충돌 내역 반환 | "기존 일정 '{충돌 일정명}'과 시간이 겹칩니다. 시간을 조정해주세요." |
| 유휴 시간 부족 | Scheduler | 배치 가능한 Task만 배치 + 미배치 목록 반환 | "시간이 부족하여 다음 작업을 배치하지 못했습니다: {미배치 목록}" |
| 이동 시간 충돌 | Scheduler + Travel Time Calculator | 이동 시간 확보 불가 안내 | "'{일정A}'와 '{일정B}' 사이 이동 시간이 부족합니다." |
| 지도 API 호출 실패 | Travel Time Calculator | 사전 정의 테이블로 폴백 | 사용자에게 별도 안내 없이 내부 폴백 처리 |
| 메신저 연결 실패 | Messenger Gateway | 최대 설정 횟수 재시도 + 로그 기록 | 재시도 성공 시 안내 없음, 최종 실패 시 로그 기록 |
| DB 읽기/쓰기 실패 | 전체 모듈 | 최대 3회 재시도 + 실패 시 오류 반환 | "데이터 저장 중 오류가 발생했습니다. 다시 시도해주세요." |
| 잘못된 JSON 역직렬화 | NLP Engine | ValueError 발생 + 오류 메시지 반환 | 내부 오류로 처리, 사용자에게 재입력 요청 |
| 날씨 API 호출 실패 | Weather Service | 오류 로그 기록 + 날씨 정보 없이 일일 요약 전송 | 날씨 정보 없이 일정 요약만 전송 (사용자에게 별도 안내 없음) |

### 오류 처리 흐름

```mermaid
graph TD
    A[요청 수신] --> B{처리 시도}
    B -->|성공| C[정상 응답 반환]
    B -->|실패| D{재시도 가능?}
    D -->|예| E[재시도 실행]
    E --> B
    D -->|아니오| F{폴백 가능?}
    F -->|예| G[폴백 처리]
    G --> C
    F -->|아니오| H[오류 로그 기록]
    H --> I[사용자 안내 메시지 반환]
```

### 핵심 오류 처리 원칙

1. **우아한 실패 (Graceful Degradation)**: 외부 서비스(LLM, 지도 API) 장애 시 폴백 메커니즘으로 핵심 기능 유지
2. **재시도 전략 (Retry Strategy)**: 일시적 오류에 대해 지수 백오프(Exponential Backoff) 적용
3. **사용자 친화적 안내**: 기술적 오류 메시지 대신 행동 가능한 안내 메시지 제공
4. **로그 기록**: 모든 오류를 구조화된 로그로 기록하여 디버깅 및 모니터링 지원

## 테스트 전략 (Testing Strategy)

### 이중 테스트 접근법 (Dual Testing Approach)

본 프로젝트는 단위 테스트(Unit Test)와 속성 기반 테스트(Property-Based Test)를 병행하여 포괄적인 테스트 커버리지를 확보한다.

### 속성 기반 테스트 (Property-Based Testing)

- **라이브러리**: [Hypothesis](https://hypothesis.readthedocs.io/) (Python PBT 표준 라이브러리)
- **최소 반복 횟수**: 각 속성 테스트당 최소 100회 반복 (`@settings(max_examples=100)`)
- **태그 형식**: 각 테스트에 설계 문서의 속성 번호를 주석으로 참조
  - 형식: `# Feature: ai-scheduler-agent, Property {번호}: {속성 제목}`
- **각 정확성 속성(Correctness Property)은 반드시 하나의 속성 기반 테스트로 구현한다**

#### 속성 기반 테스트 대상 (설계 문서 Property 매핑)

| Property | 테스트 내용 | 생성기(Generator) |
|----------|------------|-------------------|
| Property 1 | Task 직렬화 왕복 | 임의의 Task 목록 (이름, 소요 시간, 우선순위 조합) |
| Property 2 | NLP 파싱 결과 필수 필드 완전성 | 유효한 자연어 작업 문장 (템플릿 기반) |
| Property 3 | 복수 작업 분리 | 2개 이상 작업을 포함하는 문장 |
| Property 4 | Fixed_Schedule 시간 중복 방지 | 임의의 시간대를 가진 FixedSchedule 목록 |
| Property 5 | 고정 일정 저장 왕복 | 임의의 FixedSchedule 객체 |
| Property 6 | 고정 일정 삭제 시 유휴 시간 확보 | 임의의 FixedSchedule + 삭제 대상 |
| Property 7 | 고정 일정 수정 후 Task 재배치 유효성 | 임의의 FixedSchedule 수정 + 기존 배치 Task |
| Property 8 | 유휴 시간 계산 정확성 | 임의의 FixedSchedule 목록 (하루 범위) |
| Property 9 | 우선순위 기반 배치 순서 | 다양한 우선순위의 Task 목록 + Empty_Slot |
| Property 10 | Task 분할 배치 시 총 시간 보존 | 긴 소요 시간 Task + 짧은 Empty_Slot 목록 |
| Property 11 | 배치된 Task와 Fixed_Schedule 비충돌 | 임의의 FixedSchedule + Task 목록 |
| Property 12 | 시간 부족 시 미배치 Task 반환 | 총 소요 시간 > 총 유휴 시간인 Task 목록 |
| Property 13 | 이동 시간 버퍼 확보 | 서로 다른 장소의 연속 일정 |
| Property 14 | 대화 컨텍스트 유지 | 임의의 메시지 시퀀스 |
| Property 15 | 알림 필수 정보 포함 | 임의의 PlacedTask |
| Property 16 | 재배치 후 일정 요약 생성 | 임의의 RescheduleIntent + 기존 배치 |
| Property 17 | 일일 요약 시간순 정렬 | 임의의 FixedSchedule + PlacedTask 목록 |
| Property 18 | 특수 상황 시 Fixed_Schedule 비활성화 | 임의의 SpecialSituation + FixedSchedule |
| Property 19 | 시험 기간 학습 Task 우선순위 상향 | 시험 기간 + 학습/비학습 Task 혼합 |
| Property 20 | 특수 상황 종료 후 원상 복원 왕복 | 임의의 SpecialSituation 등록 + 종료 |
| Property 21 | WeatherInfo 직렬화 왕복 | 임의의 WeatherInfo 객체 (기온, 체감 온도, 날씨 상태, 강수 확률 조합) |
| Property 22 | 일일 요약 날씨 정보 포함 | 정상 날씨 API 응답 + DailySummary 생성 |
| Property 23 | 날씨 API 실패 시 일일 요약 정상 전송 | 날씨 API 실패 시나리오 + DailySummary 생성 |

### 단위 테스트 (Unit Testing)

- **프레임워크**: pytest
- **단위 테스트는 속성 기반 테스트를 보완하며, 다음에 집중한다:**

#### 단위 테스트 대상

| 대상 | 테스트 내용 |
|------|------------|
| NLP Engine | 파싱 불가 입력 시 오류 메시지 반환 (Req 1.5) |
| Travel Time Calculator | 지도 API 설정/미설정 시 분기 동작 (Req 5.3, 5.4) |
| Travel Time Calculator | 이동 시간 확보 불가 시 충돌 안내 (Req 5.5) |
| Messenger Gateway | 메시지 수신 → MCP Server 전달 흐름 (Req 6.2, 6.3) |
| Messenger Gateway | 연결 실패 시 재시도 동작 (Req 6.5) |
| Notification Service | 시작/종료/미달성 알림 전송 트리거 (Req 7.1, 7.2, 7.3) |
| NLP Engine | 일정 변경 요청 파싱 (Req 8.1) |
| Daily Summary Service | 요약 생성 후 메신저 전송 (Req 9.2) |
| Weather Service | 날씨 API 정상 호출 시 WeatherInfo 반환 (Req 11.1, 11.5) |
| Weather Service | 날씨 API 실패 시 오류 로그 기록 및 None 반환 (Req 11.4) |
| Weather Service | LLM 기반 옷차림 추천 메시지 생성 (Req 11.2) |

### 통합 테스트 (Integration Testing)

- 메신저 → Gateway → MCP Server → LLM → Scheduler → DB 전체 흐름 검증
- AWS Lambda 핸들러 호출 시 정상 응답 반환 확인
- EventBridge 트리거에 의한 Daily Summary / Notification 실행 확인

### 테스트 구성

```
tests/
├── unit/                    # 단위 테스트
│   ├── test_nlp_engine.py
│   ├── test_scheduler.py
│   ├── test_rescheduling_engine.py
│   ├── test_travel_time_calculator.py
│   ├── test_messenger_gateway.py
│   ├── test_notification_service.py
│   ├── test_daily_summary_service.py
│   └── test_weather_service.py
├── property/                # 속성 기반 테스트
│   ├── test_serialization_props.py
│   ├── test_scheduler_props.py
│   ├── test_placement_props.py
│   ├── test_notification_props.py
│   ├── test_rescheduling_props.py
│   ├── test_daily_summary_props.py
│   ├── test_special_situation_props.py
│   └── test_weather_props.py
└── integration/             # 통합 테스트
    ├── test_message_flow.py
    └── test_lambda_handlers.py
```
