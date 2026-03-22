# 구현 계획 (Implementation Plan): AI-Scheduler Agent

## 개요 (Overview)

AI-Scheduler Agent의 핵심 모듈을 점진적으로 구현한다. 데이터 모델 → 핵심 로직(Scheduler, NLP Engine) → 외부 연동(Messenger, MCP) → 알림/요약 서비스 순서로 진행하며, 각 단계에서 테스트를 통해 정확성을 검증한다. 구현 언어는 Python 3.10+이며, pytest와 Hypothesis를 테스트 프레임워크로 사용한다.

## Tasks

- [x] 1. 프로젝트 구조 설정 및 데이터 모델 구현 (Project Setup & Data Models)
  - [x] 1.1 프로젝트 디렉토리 구조 및 의존성 설정
    - `src/`, `tests/unit/`, `tests/property/`, `tests/integration/` 디렉토리 생성
    - `pyproject.toml` 또는 `requirements.txt`에 의존성 정의 (pytest, hypothesis, boto3 등)
    - _Requirements: 전체_
  - [x] 1.2 핵심 데이터 모델 및 Enum 정의
    - `src/models.py`에 `Priority`, `RescheduleType`, `SpecialSituationType`, `MessengerPlatform` Enum 구현
    - `Task`, `FixedSchedule`, `TimeSlot`, `PlacedTask`, `RescheduleIntent`, `SpecialSituation`, `Message`, `ConversationContext`, `DailySummary` dataclass 구현
    - _Requirements: 2.1, 3.1, 4.1, 8.1_
  - [x] 1.3 결과 타입(Result Types) 정의
    - `src/models.py`에 `ParseResult`, `PlacementResult`, `RescheduleResult`, `Result`, `SendResult` dataclass 구현
    - _Requirements: 1.5, 4.4, 8.4, 8.5_
  - [x] 1.4 Task 직렬화/역직렬화 속성 테스트 작성 (Property Test)
    - **Property 1: Task 직렬화 왕복 (Task Serialization Round-trip)**
    - **Validates: Requirements 2.1, 2.2, 2.3**

- [x] 2. NLP Engine 구현 (자연어 파싱 모듈)
  - [x] 2.1 NLP Engine 핵심 로직 구현
    - `src/nlp_engine.py`에 `NLPEngine` 클래스 구현
    - `parse_input()`: 자연어 → Task 목록 변환 (LLM API 호출)
    - `parse_reschedule_request()`: 일정 변경 의도 파싱
    - `serialize_tasks()` / `deserialize_tasks()`: JSON 직렬화/역직렬화
    - 소요 시간 미명시 시 LLM 기반 추정, 우선순위 미명시 시 기본값 할당
    - 파싱 불가 입력 시 안내 메시지 반환
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 2.1, 2.2, 8.1_
  - [x] 2.2 NLP 파싱 결과 필수 필드 완전성 속성 테스트 (Property Test)
    - **Property 2: NLP 파싱 결과 필수 필드 완전성 (Parse Result Field Completeness)**
    - **Validates: Requirements 1.1, 1.2, 1.3**
  - [x] 2.3 복수 작업 분리 속성 테스트 (Property Test)
    - **Property 3: 복수 작업 분리 (Multiple Task Separation)**
    - **Validates: Requirements 1.4**
  - [x] 2.4 NLP Engine 단위 테스트 작성
    - 파싱 불가 입력 시 오류 메시지 반환 테스트
    - 일정 변경 요청 파싱 테스트 (연장, 취소, 순서 변경)
    - _Requirements: 1.5, 8.1_

- [x] 3. Scheduler 핵심 로직 구현 (고정 시간표 및 유휴 시간 관리)
  - [x] 3.1 고정 시간표(Fixed Schedule) CRUD 구현
    - `src/scheduler.py`에 `Scheduler` 클래스 구현
    - `add_fixed_schedule()`: 고정 일정 등록 (시간 중복 검증 포함)
    - `update_fixed_schedule()`: 고정 일정 수정 + 영향받는 Task 재배치
    - `delete_fixed_schedule()`: 고정 일정 삭제 + Empty_Slot 전환
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5_
  - [x] 3.2 Fixed_Schedule 시간 중복 방지 속성 테스트 (Property Test)
    - **Property 4: Fixed_Schedule 시간 중복 방지 불변 조건 (Fixed Schedule No-Overlap Invariant)**
    - **Validates: Requirements 3.4, 3.5**
  - [x] 3.3 고정 일정 저장 왕복 속성 테스트 (Property Test)
    - **Property 5: 고정 일정 저장 왕복 (Fixed Schedule Storage Round-trip)**
    - **Validates: Requirements 3.1**
  - [x] 3.4 고정 일정 삭제 시 유휴 시간 확보 속성 테스트 (Property Test)
    - **Property 6: 고정 일정 삭제 시 유휴 시간 확보 (Fixed Schedule Deletion Frees Slot)**
    - **Validates: Requirements 3.3**
  - [x] 3.5 고정 일정 수정 후 Task 재배치 유효성 속성 테스트 (Property Test)
    - **Property 7: 고정 일정 수정 후 Task 재배치 유효성 (Fixed Schedule Update Triggers Valid Replacement)**
    - **Validates: Requirements 3.2**
  - [x] 3.6 유휴 시간(Empty Slot) 계산 로직 구현
    - `calculate_empty_slots()`: 특정 날짜의 Fixed_Schedule 사이 유휴 시간 목록 계산
    - _Requirements: 4.1_
  - [x] 3.7 유휴 시간 계산 정확성 속성 테스트 (Property Test)
    - **Property 8: 유휴 시간 계산 정확성 (Empty Slot Calculation Correctness)**
    - **Validates: Requirements 4.1**

- [x] 4. 체크포인트 - 핵심 데이터 모델 및 Scheduler 기반 검증
  - 모든 테스트가 통과하는지 확인하고, 질문이 있으면 사용자에게 문의합니다.

- [x] 5. Task 배치 엔진 구현 (Priority-Based Placement)
  - [x] 5.1 우선순위 기반 Task 배치 로직 구현
    - `place_tasks()`: 우선순위 순 Empty_Slot 배치, 분할 배치, 미배치 Task 반환
    - `validate_no_overlap()`: 배치 결과 검증
    - _Requirements: 4.2, 4.3, 4.4, 4.5_
  - [x] 5.2 우선순위 기반 배치 순서 속성 테스트 (Property Test)
    - **Property 9: 우선순위 기반 배치 순서 (Priority-Based Placement Order)**
    - **Validates: Requirements 4.2**
  - [x] 5.3 Task 분할 배치 시 총 시간 보존 속성 테스트 (Property Test)
    - **Property 10: Task 분할 배치 시 총 시간 보존 (Split Task Total Duration Preservation)**
    - **Validates: Requirements 4.3**
  - [x] 5.4 배치된 Task와 Fixed_Schedule 비충돌 속성 테스트 (Property Test)
    - **Property 11: 배치된 Task와 Fixed_Schedule 비충돌 불변 조건 (Placed Task No-Conflict Invariant)**
    - **Validates: Requirements 4.5, 8.3**
  - [x] 5.5 시간 부족 시 미배치 Task 반환 속성 테스트 (Property Test)
    - **Property 12: 시간 부족 시 미배치 Task 반환 (Unplaced Tasks Returned on Time Shortage)**
    - **Validates: Requirements 4.4, 8.5**

- [x] 6. Travel Time Calculator 구현 (이동 시간 계산)
  - [x] 6.1 이동 시간 계산 모듈 구현
    - `src/travel_time_calculator.py`에 `TravelTimeCalculator` 클래스 구현
    - `calculate()`: 지도 API 설정 시 실시간 조회, 미설정 시 사전 정의 테이블 참조
    - `has_map_api()`: 지도 API 설정 여부 확인
    - Scheduler의 `place_tasks()`에 이동 시간 버퍼 로직 통합
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5_
  - [x] 6.2 이동 시간 버퍼 확보 속성 테스트 (Property Test)
    - **Property 13: 이동 시간 버퍼 확보 (Travel Time Buffer Guarantee)**
    - **Validates: Requirements 5.1, 5.2**
  - [x] 6.3 Travel Time Calculator 단위 테스트 작성
    - 지도 API 설정/미설정 시 분기 동작 테스트
    - 이동 시간 확보 불가 시 충돌 안내 테스트
    - _Requirements: 5.3, 5.4, 5.5_

- [x] 7. Rescheduling Engine 구현 (일정 재조정)
  - [x] 7.1 재배치 엔진 구현
    - `src/rescheduling_engine.py`에 `ReschedulingEngine` 클래스 구현
    - `reschedule()`: 변경 의도에 따라 이후 Task 재배치, Fixed_Schedule 충돌 방지, 변경 요약 생성
    - _Requirements: 8.2, 8.3, 8.4, 8.5_
  - [x] 7.2 재배치 후 일정 요약 생성 속성 테스트 (Property Test)
    - **Property 16: 재배치 후 일정 요약 생성 (Reschedule Summary Generation)**
    - **Validates: Requirements 8.4**

- [x] 8. 체크포인트 - 핵심 스케줄링 로직 검증
  - 모든 테스트가 통과하는지 확인하고, 질문이 있으면 사용자에게 문의합니다.

- [x] 9. 특수 상황 처리 구현 (Special Situation Handling)
  - [x] 9.1 특수 상황 관리 로직 구현
    - `Scheduler`에 `apply_special_situation()` / `restore_from_special_situation()` 구현
    - 공휴일: Fixed_Schedule 비활성화
    - 시험 기간: 학습 Task 우선순위 상향
    - 종료 시 원래 설정 복원
    - _Requirements: 10.1, 10.2, 10.3, 10.4_
  - [x] 9.2 특수 상황 시 Fixed_Schedule 비활성화 속성 테스트 (Property Test)
    - **Property 18: 특수 상황 등록 시 Fixed_Schedule 비활성화 (Special Situation Deactivates Schedules)**
    - **Validates: Requirements 10.1, 10.3**
  - [x] 9.3 시험 기간 학습 Task 우선순위 상향 속성 테스트 (Property Test)
    - **Property 19: 시험 기간 학습 Task 우선순위 상향 (Exam Period Study Task Priority Boost)**
    - **Validates: Requirements 10.2**
  - [x] 9.4 특수 상황 종료 후 원상 복원 속성 테스트 (Property Test)
    - **Property 20: 특수 상황 종료 후 원상 복원 왕복 (Special Situation Restoration Round-trip)**
    - **Validates: Requirements 10.4**

- [x] 10. Messenger Gateway 구현 (메신저 연동)
  - [x] 10.1 Messenger Gateway 구현
    - `src/messenger_gateway.py`에 `MessengerGateway` 클래스 구현
    - `receive_message()`: Slack/Discord/Telegram 메시지 수신 → 통합 Message 객체 변환
    - `send_message()`: 사용자 메신저로 메시지 전송
    - `retry_connection()`: 연결 실패 시 재시도 (최대 설정 횟수)
    - _Requirements: 6.1, 6.2, 6.3, 6.5_
  - [x] 10.2 Messenger Gateway 단위 테스트 작성
    - 메시지 수신 → MCP Server 전달 흐름 테스트
    - 연결 실패 시 재시도 동작 테스트
    - _Requirements: 6.2, 6.3, 6.5_

- [x] 11. MCP Server 구현 (대화 중계 및 컨텍스트 관리)
  - [x] 11.1 MCP Server 구현
    - `src/mcp_server.py`에 `MCPServer` 클래스 구현
    - `handle_message()`: 메시지 처리 → NLP Engine → Scheduler 연동 → LLM 응답 생성
    - `get_context()` / `update_context()`: 대화 컨텍스트 관리
    - _Requirements: 6.2, 6.3, 6.4_
  - [x] 11.2 대화 컨텍스트 유지 속성 테스트 (Property Test)
    - **Property 14: 대화 컨텍스트 유지 (Conversation Context Preservation)**
    - **Validates: Requirements 6.4**

- [x] 12. Notification Service 구현 (일정 알림)
  - [x] 12.1 알림 서비스 구현
    - `src/notification_service.py`에 `NotificationService` 클래스 구현
    - `send_start_notification()`: Task 시작 알림 전송
    - `send_end_notification()`: Task 종료 알림 전송
    - `send_incomplete_notification()`: 미달성 알림 전송
    - _Requirements: 7.1, 7.2, 7.3, 7.4_
  - [x] 12.2 알림 필수 정보 포함 속성 테스트 (Property Test)
    - **Property 15: 알림 필수 정보 포함 (Notification Required Information)**
    - **Validates: Requirements 7.4**
  - [x] 12.3 Notification Service 단위 테스트 작성
    - 시작/종료/미달성 알림 전송 트리거 테스트
    - _Requirements: 7.1, 7.2, 7.3_

- [x] 13. Daily Summary Service 구현 (일일 요약)
  - [x] 13.1 일일 요약 서비스 구현
    - `src/daily_summary_service.py`에 `DailySummaryService` 클래스 구현
    - `generate_summary()`: Fixed_Schedule + PlacedTask 시간순 정렬 요약 생성
    - `send_summary()`: 메신저로 요약 전송
    - _Requirements: 9.1, 9.2, 9.3_
  - [x] 13.2 일일 요약 시간순 정렬 속성 테스트 (Property Test)
    - **Property 17: 일일 요약 시간순 정렬 (Daily Summary Chronological Order)**
    - **Validates: Requirements 9.3**
  - [x] 13.3 Daily Summary Service 단위 테스트 작성
    - 요약 생성 후 메신저 전송 테스트
    - _Requirements: 9.2_

- [x] 14. Weather Service 구현 (날씨 정보 조회 및 옷 추천)
  - [x] 14.1 Weather Service 핵심 로직 구현
    - `src/weather_service.py`에 `WeatherService` 클래스 구현
    - `fetch_weather()`: 외부 날씨 API 호출 → WeatherInfo 객체 반환
    - `recommend_clothing()`: LLM 활용 옷차림 추천 메시지 생성
    - `serialize_weather()` / `deserialize_weather()`: JSON 직렬화/역직렬화
    - 날씨 API 호출 실패 시 오류 로그 기록 및 None 반환
    - _Requirements: 11.1, 11.2, 11.4, 11.5_
  - [x] 14.2 Daily Summary Service에 날씨 정보 통합
    - `DailySummaryService.generate_summary()`에 Weather Service 연동
    - DailySummary 객체에 `weather_info`, `clothing_recommendation` 필드 포함
    - 날씨 API 실패 시에도 일일 요약 정상 전송 보장
    - _Requirements: 11.3, 11.4_
  - [x] 14.3 WeatherInfo 직렬화 왕복 속성 테스트 (Property Test)
    - **Property 21: WeatherInfo 직렬화 왕복 (WeatherInfo Serialization Round-trip)**
    - **Validates: Requirements 11.5, 11.6**
  - [x] 14.4 일일 요약 날씨 정보 포함 속성 테스트 (Property Test)
    - **Property 22: 일일 요약 날씨 정보 포함 (Daily Summary Weather Inclusion)**
    - **Validates: Requirements 11.1, 11.2, 11.3**
  - [x] 14.5 날씨 API 실패 시 일일 요약 정상 전송 속성 테스트 (Property Test)
    - **Property 23: 날씨 API 실패 시 일일 요약 정상 전송 (Daily Summary Graceful Degradation on Weather API Failure)**
    - **Validates: Requirements 11.4**
  - [x] 14.6 Weather Service 단위 테스트 작성
    - 날씨 API 정상 호출 시 WeatherInfo 반환 테스트
    - 날씨 API 실패 시 오류 로그 기록 및 None 반환 테스트
    - LLM 기반 옷차림 추천 메시지 생성 테스트
    - _Requirements: 11.1, 11.2, 11.4, 11.5_

- [x] 15. 체크포인트 - 전체 서비스 모듈 검증 (날씨 서비스 포함)
  - 모든 테스트가 통과하는지 확인하고, 질문이 있으면 사용자에게 문의합니다.

- [x] 16. DynamoDB 데이터 레이어 구현 (Data Layer)
  - [x] 16.1 DynamoDB 리포지토리 구현
    - `src/repository.py`에 DynamoDB CRUD 리포지토리 구현
    - `Users`, `FixedSchedules`, `PlacedTasks`, `SpecialSituations`, `ConversationContexts`, `TravelTimeCache` 테이블 접근 로직
    - 각 서비스 모듈에 리포지토리 연동
    - _Requirements: 3.1, 9.4_

- [x] 17. AWS Lambda 핸들러 및 EventBridge 연동 (Serverless Integration)
  - [x] 17.1 Lambda 핸들러 구현
    - `src/handlers/` 디렉토리에 Lambda 핸들러 구현
    - 메신저 Webhook 수신 핸들러 (Messenger Gateway 연동)
    - Notification 트리거 핸들러 (EventBridge → Notification Service)
    - Daily Summary 트리거 핸들러 (EventBridge → Daily Summary Service → Weather Service 연동)
    - _Requirements: 6.1, 7.1, 9.4, 11.1_
  - [x] 17.2 전체 모듈 통합 및 연결
    - Messenger Gateway → MCP Server → NLP Engine → Scheduler → DB 전체 흐름 연결
    - Daily Summary Service → Weather Service 연동 흐름 연결
    - 오류 처리 흐름 통합 (재시도, 폴백, 사용자 안내 메시지)
    - _Requirements: 전체_

- [x] 18. 최종 체크포인트 - 전체 통합 검증
  - 모든 테스트가 통과하는지 확인하고, 질문이 있으면 사용자에게 문의합니다.

## Notes

- `*` 표시된 태스크는 선택 사항(optional)이며, 빠른 MVP를 위해 건너뛸 수 있습니다.
- 각 태스크는 특정 요구사항(Requirements)을 참조하여 추적 가능합니다.
- 체크포인트(Checkpoint)를 통해 점진적으로 검증합니다.
- 속성 기반 테스트(Property-Based Test)는 Hypothesis 라이브러리를 사용합니다.
- 단위 테스트(Unit Test)는 pytest를 사용합니다.
