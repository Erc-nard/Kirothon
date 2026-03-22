# 요구사항 문서 (Requirements Document)

## 소개 (Introduction)

AI-Scheduler Agent는 자연어(Natural Language)로 입력한 할 일을 기존 시간표와 대조하여 최적의 일정을 수립하고, 메신저(Messenger)를 통해 실시간으로 관리 및 조정하는 지능형 일정 관리 비서 시스템이다. Python 3.10+ 기반으로 LLM(GPT-4o 또는 Claude 3.5), MCP(Model Context Protocol), AWS Lambda를 활용하며, Slack, Discord, Telegram 등 메신저와 연동하여 사용자에게 일정 알림 및 재조정 기능을 제공한다.

## 용어 사전 (Glossary)

- **NLP_Engine**: 사용자의 자연어 입력을 분석하여 작업(Task), 소요 시간(Duration), 우선순위(Priority)를 추출하는 자연어 처리 엔진
- **Scheduler**: 추출된 작업 목록과 기존 고정 시간표를 기반으로 유휴 시간(Empty Slot)에 작업을 배치하는 일정 관리 모듈
- **Messenger_Gateway**: Slack, Discord, Telegram 등 외부 메신저와의 통신을 담당하는 게이트웨이 모듈
- **MCP_Server**: Model Context Protocol 기반으로 LLM과 메신저 간 대화를 중계하는 서버
- **Fixed_Schedule**: 수업, 회의 등 변경 불가능한 고정 시간표 항목
- **Empty_Slot**: 고정 시간표 사이의 유휴 시간 구간
- **Task**: 사용자가 수행해야 할 개별 작업 항목 (이름, 소요 시간, 우선순위 포함)
- **Rescheduling_Engine**: 일정 변경 요청 시 이후 일정을 자동으로 재배치하는 엔진
- **Notification_Service**: 일정 시작/종료 시점 및 미달성 시 알림을 전송하는 서비스
- **Daily_Summary_Service**: 매일 아침 설정된 시간에 오늘의 확정 시간표를 요약하여 전송하는 서비스
- **Travel_Time_Calculator**: 장소 이동이 필요한 경우 이동 시간을 계산하는 모듈
- **Weather_Service**: 외부 날씨 API를 통해 당일 날씨 정보를 조회하고, LLM을 활용하여 날씨에 적합한 옷차림을 추천하는 서비스

## 요구사항 (Requirements)

### 요구사항 1: 자연어 입력 파싱 (Natural Language Parsing)

**사용자 스토리:** 사용자로서, 자연어로 할 일을 입력하면 시스템이 자동으로 작업 항목을 추출해 주기를 원한다. 이를 통해 별도의 양식 없이 편리하게 일정을 등록할 수 있다.

#### 인수 조건 (Acceptance Criteria)

1. WHEN 사용자가 자연어 문장을 입력하면, THE NLP_Engine SHALL 해당 문장에서 작업명(Task Name), 예상 소요 시간(Duration), 우선순위(Priority)를 추출하여 구조화된 Task 객체 목록으로 반환한다.
2. WHEN 사용자가 소요 시간을 명시하지 않은 문장을 입력하면, THE NLP_Engine SHALL LLM을 활용하여 작업 유형에 기반한 기본 소요 시간을 추정하여 할당한다.
3. WHEN 사용자가 우선순위를 명시하지 않은 문장을 입력하면, THE NLP_Engine SHALL 작업의 긴급도와 중요도를 기반으로 기본 우선순위를 할당한다.
4. WHEN 사용자가 여러 작업을 하나의 문장에 포함하여 입력하면, THE NLP_Engine SHALL 각 작업을 개별 Task 객체로 분리하여 추출한다.
5. IF 사용자의 입력이 작업으로 해석할 수 없는 내용이면, THEN THE NLP_Engine SHALL 사용자에게 입력 내용을 명확히 해달라는 안내 메시지를 반환한다.

### 요구사항 2: 자연어 파싱 결과 직렬화 (Task Serialization)

**사용자 스토리:** 개발자로서, 파싱된 Task 객체를 JSON 형식으로 직렬화 및 역직렬화할 수 있기를 원한다. 이를 통해 시스템 간 데이터 전달과 저장이 용이해진다.

#### 인수 조건 (Acceptance Criteria)

1. THE NLP_Engine SHALL 추출된 Task 객체 목록을 JSON 형식으로 직렬화(Serialize)한다.
2. WHEN JSON 형식의 Task 데이터가 제공되면, THE NLP_Engine SHALL 해당 데이터를 Task 객체 목록으로 역직렬화(Deserialize)한다.
3. FOR ALL 유효한 Task 객체 목록에 대해, 직렬화 후 역직렬화하면 원본과 동일한 Task 객체 목록이 생성되어야 한다 (왕복 속성, Round-trip Property).

### 요구사항 3: 고정 시간표 관리 (Fixed Schedule Management)

**사용자 스토리:** 사용자로서, 수업이나 회의 등 고정 일정을 등록하고 관리할 수 있기를 원한다. 이를 통해 시스템이 고정 일정을 고려하여 새로운 작업을 배치할 수 있다.

#### 인수 조건 (Acceptance Criteria)

1. WHEN 사용자가 고정 일정 정보(이름, 시작 시간, 종료 시간, 반복 주기, 장소)를 입력하면, THE Scheduler SHALL 해당 정보를 Fixed_Schedule로 데이터베이스에 저장한다.
2. WHEN 사용자가 기존 고정 일정의 수정을 요청하면, THE Scheduler SHALL 해당 Fixed_Schedule을 업데이트하고 영향받는 기존 배치된 Task를 재배치한다.
3. WHEN 사용자가 기존 고정 일정의 삭제를 요청하면, THE Scheduler SHALL 해당 Fixed_Schedule을 삭제하고 확보된 시간대를 Empty_Slot으로 전환한다.
4. THE Scheduler SHALL 등록된 모든 Fixed_Schedule 간에 시간 중복이 발생하지 않도록 검증한다.
5. IF 새로 등록하려는 고정 일정이 기존 Fixed_Schedule과 시간이 겹치면, THEN THE Scheduler SHALL 사용자에게 충돌 내역을 안내하고 등록을 거부한다.

### 요구사항 4: 유휴 시간 계산 및 작업 배치 (Empty Slot Calculation & Task Placement)

**사용자 스토리:** 사용자로서, 고정 일정 사이의 빈 시간에 할 일이 자동으로 배치되기를 원한다. 이를 통해 시간을 효율적으로 활용할 수 있다.

#### 인수 조건 (Acceptance Criteria)

1. WHEN 새로운 Task 목록이 제공되면, THE Scheduler SHALL 해당 날짜의 Fixed_Schedule을 조회하여 Empty_Slot 목록을 계산한다.
2. THE Scheduler SHALL Task의 우선순위(Priority)가 높은 작업부터 Empty_Slot에 배치한다.
3. WHEN Task의 예상 소요 시간이 단일 Empty_Slot보다 긴 경우, THE Scheduler SHALL 해당 Task를 여러 Empty_Slot에 분할하여 배치한다.
4. IF 모든 Empty_Slot에 Task를 배치할 수 없는 경우, THEN THE Scheduler SHALL 배치되지 못한 Task 목록과 함께 사용자에게 시간 부족 안내 메시지를 전송한다.
5. THE Scheduler SHALL 배치된 모든 Task가 Fixed_Schedule과 시간이 겹치지 않도록 보장한다.

### 요구사항 5: 이동 시간 고려 (Travel Time Consideration)

**사용자 스토리:** 사용자로서, 장소 이동이 필요한 일정 사이에 이동 시간이 자동으로 반영되기를 원한다. 이를 통해 현실적인 일정을 수립할 수 있다.

#### 인수 조건 (Acceptance Criteria)

1. WHEN 연속된 두 일정의 장소가 다른 경우, THE Travel_Time_Calculator SHALL 두 장소 간 이동 시간을 계산한다.
2. WHEN 이동 시간이 계산되면, THE Scheduler SHALL 해당 이동 시간을 두 일정 사이에 버퍼(Buffer)로 확보한다.
3. WHERE 지도 API(Map API)가 설정된 경우, THE Travel_Time_Calculator SHALL 지도 API를 통해 실시간 이동 시간을 조회한다.
4. WHERE 지도 API가 설정되지 않은 경우, THE Travel_Time_Calculator SHALL 사전 정의된 장소 간 이동 시간 테이블을 참조한다.
5. IF 이동 시간을 확보할 수 없어 일정 배치가 불가능한 경우, THEN THE Scheduler SHALL 사용자에게 이동 시간 충돌 안내 메시지를 전송한다.

### 요구사항 6: 메신저 연동 (Messenger Integration)

**사용자 스토리:** 사용자로서, 선호하는 메신저(Slack, Discord, Telegram)를 통해 일정을 관리하고 싶다. 이를 통해 별도의 앱 설치 없이 기존 메신저에서 일정을 관리할 수 있다.

#### 인수 조건 (Acceptance Criteria)

1. THE Messenger_Gateway SHALL Slack, Discord, Telegram 메신저와의 양방향 메시지 송수신을 지원한다.
2. WHEN 사용자가 메신저를 통해 메시지를 전송하면, THE Messenger_Gateway SHALL 해당 메시지를 MCP_Server로 전달한다.
3. WHEN MCP_Server가 응답을 생성하면, THE Messenger_Gateway SHALL 해당 응답을 사용자의 메신저로 전송한다.
4. THE MCP_Server SHALL LLM과 메신저 간의 대화 컨텍스트(Context)를 유지하여 연속적인 대화가 가능하도록 한다.
5. IF 메신저 연결이 실패하면, THEN THE Messenger_Gateway SHALL 연결 실패 사유를 로그에 기록하고 설정된 재시도 횟수만큼 재연결을 시도한다.

### 요구사항 7: 일정 알림 (Schedule Notification)

**사용자 스토리:** 사용자로서, 일정 시작 전과 종료 시점에 알림을 받고 싶다. 이를 통해 일정을 놓치지 않고 시간을 관리할 수 있다.

#### 인수 조건 (Acceptance Criteria)

1. WHEN 배치된 Task의 시작 시간이 도래하면, THE Notification_Service SHALL 사용자의 메신저로 일정 시작 알림을 전송한다.
2. WHEN 배치된 Task의 종료 시간이 도래하면, THE Notification_Service SHALL 사용자의 메신저로 일정 종료 알림을 전송한다.
3. WHEN 배치된 Task의 종료 시간이 지났으나 사용자가 완료 확인을 하지 않은 경우, THE Notification_Service SHALL 미달성 알림을 사용자의 메신저로 전송한다.
4. THE Notification_Service SHALL 알림 전송 시 해당 Task의 이름, 시작 시간, 종료 시간을 포함한다.

### 요구사항 8: 일정 재조정 (Rescheduling)

**사용자 스토리:** 사용자로서, 작업이 예상보다 오래 걸리거나 상황이 변경되었을 때 자연어로 알리면 이후 일정이 자동으로 재배치되기를 원한다.

#### 인수 조건 (Acceptance Criteria)

1. WHEN 사용자가 자연어로 일정 변경 요청을 입력하면, THE NLP_Engine SHALL 변경 의도(연장, 취소, 순서 변경 등)를 파악하여 Rescheduling_Engine에 전달한다.
2. WHEN 변경 요청이 전달되면, THE Rescheduling_Engine SHALL 변경된 Task 이후의 모든 배치된 Task를 재배치한다.
3. THE Rescheduling_Engine SHALL 재배치 시 Fixed_Schedule과의 충돌이 발생하지 않도록 보장한다.
4. WHEN 재배치가 완료되면, THE Rescheduling_Engine SHALL 변경된 일정 요약을 사용자의 메신저로 전송한다.
5. IF 재배치 결과 일부 Task를 배치할 수 없는 경우, THEN THE Rescheduling_Engine SHALL 배치 불가능한 Task 목록과 함께 사용자에게 안내 메시지를 전송한다.

### 요구사항 9: 일일 요약 전송 (Daily Summary)

**사용자 스토리:** 사용자로서, 매일 아침 오늘의 확정된 일정 요약을 메신저로 받고 싶다. 이를 통해 하루를 계획적으로 시작할 수 있다.

#### 인수 조건 (Acceptance Criteria)

1. THE Daily_Summary_Service SHALL 매일 오전 7시(사용자 설정 시간대 기준)에 해당 날짜의 확정 시간표 요약을 생성한다.
2. WHEN 일일 요약이 생성되면, THE Daily_Summary_Service SHALL 사용자의 메신저로 해당 요약을 전송한다.
3. THE Daily_Summary_Service SHALL 요약에 Fixed_Schedule과 배치된 Task를 시간순으로 정렬하여 포함한다.
4. THE Daily_Summary_Service SHALL AWS Lambda와 EventBridge를 활용하여 예약된 시간에 자동 실행된다.

### 요구사항 10: 특수 상황 처리 (Special Situation Handling)

**사용자 스토리:** 사용자로서, 공휴일이나 시험 기간 등 특수 상황을 시스템에 반영하고 싶다. 이를 통해 상황에 맞는 유연한 일정 관리가 가능하다.

#### 인수 조건 (Acceptance Criteria)

1. WHEN 사용자가 특수 상황(공휴일, 시험 기간 등)을 등록하면, THE Scheduler SHALL 해당 기간의 Fixed_Schedule을 비활성화하거나 조정한다.
2. WHILE 시험 기간이 활성화된 상태에서, THE Scheduler SHALL 학습 관련 Task의 우선순위를 상향 조정하여 배치한다.
3. WHILE 공휴일이 활성화된 상태에서, THE Scheduler SHALL 해당 날짜의 Fixed_Schedule(수업 등)을 자동으로 비활성화한다.
4. WHEN 특수 상황이 종료되면, THE Scheduler SHALL 원래의 Fixed_Schedule과 우선순위 설정을 복원한다.

### 요구사항 11: 날씨 정보 조회 및 옷 추천 (Weather Information & Clothing Recommendation)

**사용자 스토리:** 사용자로서, 매일 아침 일일 요약과 함께 당일 날씨 정보와 날씨에 맞는 옷차림 추천을 받고 싶다. 이를 통해 외출 준비를 효율적으로 할 수 있다.

#### 인수 조건 (Acceptance Criteria)

1. WHEN 일일 요약 생성이 트리거되면, THE Weather_Service SHALL 외부 날씨 API를 호출하여 사용자 위치 기준 당일 날씨 정보(기온, 체감 온도, 날씨 상태, 강수 확률)를 조회한다.
2. WHEN 날씨 정보가 조회되면, THE Weather_Service SHALL LLM을 활용하여 해당 날씨에 적합한 옷차림 추천 메시지를 생성한다.
3. THE Daily_Summary_Service SHALL 일일 요약 메시지에 날씨 정보와 옷차림 추천을 포함하여 전송한다.
4. IF 날씨 API 호출이 실패하면, THEN THE Weather_Service SHALL 오류를 로그에 기록하고 날씨 정보 없이 일일 요약을 전송한다.
5. THE Weather_Service SHALL 조회된 날씨 정보를 WeatherInfo 객체로 구조화하여 반환한다.
6. FOR ALL 유효한 WeatherInfo 객체에 대해, 직렬화 후 역직렬화하면 원본과 동일한 WeatherInfo 객체가 생성되어야 한다 (왕복 속성, Round-trip Property).
