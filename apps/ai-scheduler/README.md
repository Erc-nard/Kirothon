# AI-Scheduler Agent

자연어 기반 지능형 일정 관리 비서. 메신저(Slack, Discord, Telegram)로 할 일을 입력하면 LLM이 작업을 추출하고 고정 시간표의 유휴 시간에 우선순위 기반으로 자동 배치한다.

## 기술 스택

- Python 3.10+
- LLM: GPT-4o / Claude 3.5 (교체 가능)
- AWS Lambda + EventBridge (서버리스)
- DynamoDB (데이터 저장)
- 메신저: Slack, Discord, Telegram

## 프로젝트 구조

```
src/
├── models.py                  # 데이터 모델 및 Enum
├── nlp_engine.py              # 자연어 파싱 (LLM 기반)
├── scheduler.py               # 고정 시간표 관리 및 Task 배치
├── rescheduling_engine.py     # 일정 재조정 엔진
├── travel_time_calculator.py  # 이동 시간 계산
├── messenger_gateway.py       # 멀티 메신저 게이트웨이
├── mcp_server.py              # MCP 대화 중계 서버
├── notification_service.py    # 일정 알림 서비스
├── daily_summary_service.py   # 일일 요약 서비스
├── weather_service.py         # 날씨 정보 및 옷차림 추천
├── repository.py              # DynamoDB CRUD 레이어
└── handlers/
    ├── messenger_handler.py   # Lambda: 메신저 Webhook 수신
    ├── notification_handler.py # Lambda: EventBridge → 알림
    └── daily_summary_handler.py # Lambda: EventBridge → 일일 요약

tests/
├── unit/                      # 단위 테스트 (pytest)
├── property/                  # 속성 기반 테스트 (Hypothesis)
└── integration/               # 통합 테스트
```

## 설치

```bash
pip install -r requirements.txt
```

## 테스트 실행

```bash
python3 -m pytest tests/ -v
```

56개 테스트 (단위 + 속성 기반) 포함.

## 핵심 기능

- **자연어 파싱**: LLM으로 작업명, 소요 시간, 우선순위 자동 추출
- **우선순위 배치**: HIGH → MEDIUM → LOW 순으로 유휴 시간에 배치, 분할 배치 지원
- **이동 시간 버퍼**: 장소가 다른 연속 일정 사이 이동 시간 자동 확보
- **일정 재조정**: 자연어로 변경 요청 시 이후 일정 자동 재배치
- **특수 상황**: 공휴일/시험 기간 등록 시 Fixed Schedule 비활성화, 학습 Task 우선순위 상향
- **일일 요약**: 매일 아침 확정 시간표 + 날씨 + 옷차림 추천 메신저 전송
- **알림**: Task 시작/종료/미완료 시 메신저 알림

## Lambda 핸들러 환경변수

| 변수 | 설명 |
|------|------|
| `MOCK_MODE` | `true` 설정 시 외부 API 호출 없이 Mock 동작 |
| `SLACK_BOT_TOKEN` | Slack Bot 토큰 |
| `DISCORD_BOT_TOKEN` | Discord Bot 토큰 |
| `TELEGRAM_BOT_TOKEN` | Telegram Bot 토큰 |
| `OPENAI_API_KEY` | LLM API 키 |
| `WEATHER_API_KEY` | 날씨 API 키 |

## DynamoDB 테이블

| 테이블 | PK | SK |
|--------|----|----|
| Users | user_id | - |
| FixedSchedules | user_id | schedule_id |
| PlacedTasks | user_id | date#task_id |
| SpecialSituations | user_id | situation_id |
| ConversationContexts | user_id | - |
| TravelTimeCache | origin#destination | - |
