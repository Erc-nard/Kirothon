# Design Document: HY-ON LMS Course Crawler

## Overview

This feature implements a headless crawler for HY-ON LMS (Canvas-based) that authenticates via OAuth redirect using local `.env` credentials, then collects active enrolled courses, weekly learning items with completion status, attendance data, and optional deadline information. The crawler uses a hybrid data collection strategy: Canvas REST API for stable course metadata, and Playwright-based DOM parsing for weekly module content and attendance tables that live inside tool iframes.

The output is a normalized, deterministic JSON structure suitable for downstream consumption. Lecture time extraction from the syllabus page is isolated as an optional P1 module due to cross-origin iframe risk. Notification, calendar integration, and grade scraping are explicitly out of scope.

## Architecture

```mermaid
graph TD
    ENV[".env credentials"] --> AUTH[Auth Module]
    AUTH -->|OAuth redirect flow| SESSION[Authenticated Playwright Session]
    SESSION --> API[Canvas API Client]
    SESSION --> DOM[DOM Parser Module]
    
    API -->|GET /api/v1/courses| COURSES[Course List]
    
    COURSES --> DOM
    DOM -->|/courses/:id/external_tools/140| WEEKLY[Weekly Modules Parser]
    DOM -->|/courses/:id/external_tools/138| ATTEND[Attendance Parser]
    
    WEEKLY --> NORM[Normalizer]
    ATTEND --> NORM
    COURSES --> NORM
    
    NORM --> OUTPUT["Normalized JSON Output"]
    
    subgraph Optional P1
        DOM -.->|syllabus page| LECTURE[Lecture Time Parser]
        LECTURE -.-> NORM
    end
```

## Sequence Diagrams

### Main Crawl Flow

```mermaid
sequenceDiagram
    participant Main as main()
    participant Auth as AuthModule
    participant API as CanvasAPI
    participant DOM as DOMParser
    participant Norm as Normalizer

    Main->>Auth: login(credentials)
    Auth->>Auth: Navigate to LMS login page
    Auth->>Auth: OAuth redirect flow
    Auth-->>Main: Authenticated Page

    Main->>API: fetchActiveCourses(page)
    API->>API: GET /api/v1/courses?enrollment_state=active&per_page=50
    API->>API: Strip while(1); prefix, parse JSON
    API-->>Main: Course[]

    loop For each course
        Main->>DOM: parseWeeklyModules(page, courseId)
        DOM->>DOM: Navigate to /courses/:id/external_tools/140
        DOM->>DOM: Wait for iframe[name=tool_content]
        DOM->>DOM: Extract .xnmb-module-title, items, completion, deadline
        DOM-->>Main: WeeklyModule[] | []

        Main->>DOM: parseAttendance(page, courseId)
        DOM->>DOM: Navigate to /courses/:id/external_tools/138
        DOM->>DOM: Wait for iframe[name=tool_content]
        DOM->>DOM: Extract table rows with attendance status
        DOM-->>Main: AttendanceRow[] | []
    end

    Main->>Norm: normalize(courses, weeklyData, attendanceData)
    Norm-->>Main: CrawlResult JSON
```

### Authentication Flow

```mermaid
sequenceDiagram
    participant Auth as AuthModule
    participant Browser as Playwright Browser
    participant LMS as HY-ON LMS
    participant OAuth as OAuth Provider

    Auth->>Browser: Launch headless browser
    Auth->>Browser: Navigate to LMS login URL
    Browser->>LMS: GET /login
    LMS-->>Browser: Redirect to OAuth
    Browser->>OAuth: Follow redirect
    OAuth-->>Browser: Login form
    Auth->>Browser: Fill HYU_ID, HYU_PASSWORD
    Auth->>Browser: Submit form
    OAuth-->>Browser: Auth callback redirect
    Browser->>LMS: Callback with token
    LMS-->>Browser: Authenticated dashboard
    Auth->>Auth: Verify login success (check URL or element)
    Auth-->>Auth: Return authenticated page
```

## Components and Interfaces

### Component 1: AuthModule

**Purpose**: Handles OAuth login flow using Playwright, returns an authenticated browser page.

```typescript
interface AuthModule {
  login(credentials: Credentials): Promise<AuthResult>;
}

interface Credentials {
  hyuId: string;
  hyuPassword: string;
}

type AuthResult =
  | { success: true; page: Page }
  | { success: false; error: string };
```

**Responsibilities**:
- Load credentials from environment variables
- Launch headless Playwright browser
- Navigate through OAuth redirect flow
- Detect login success or failure without leaking secrets in error messages
- Return authenticated `Page` instance

### Component 2: CanvasAPIClient

**Purpose**: Fetches course metadata from Canvas REST API using the authenticated session.

```typescript
interface CanvasAPIClient {
  fetchActiveCourses(page: Page): Promise<Course[]>;
}

interface Course {
  courseId: number;
  courseName: string;
  courseCode: string;
  courseUrl: string;
  professor: string | null;
  term: string | null;
}
```

**Responsibilities**:
- Issue API requests via the authenticated page context
- Strip `while(1);` prefix from API responses before JSON parsing
- Map raw Canvas API response to normalized `Course` type
- Handle pagination if needed

### Component 3: DOMParserModule

**Purpose**: Extracts weekly learning modules and attendance data from tool iframe pages.

```typescript
interface DOMParserModule {
  parseWeeklyModules(page: Page, courseId: number): Promise<WeeklyModule[]>;
  parseAttendance(page: Page, courseId: number): Promise<AttendanceRow[]>;
}

interface WeeklyModule {
  week: string;
  items: LearningItem[];
}

interface LearningItem {
  title: string;
  completed: boolean;
  deadline: string | null;
}

interface AttendanceRow {
  week: string;
  lesson: string;
  classDate: string;
  lectureType: string;
  status: string;
}
```

**Responsibilities**:
- Navigate to external tool pages per course
- Wait for and access `iframe[name="tool_content"]`
- Parse DOM selectors for weekly modules (`.xnmb-module-title`, `.xnmb-module_item-left-title`, `.xnmb-module_item-completed`, deadline elements)
- Parse attendance table rows
- Return empty arrays for courses without modules or attendance data
- Handle missing/empty deadline values gracefully

### Component 4: Normalizer

**Purpose**: Assembles all collected data into the final output schema.

```typescript
interface Normalizer {
  normalize(
    courses: Course[],
    weeklyData: Map<number, WeeklyModule[]>,
    attendanceData: Map<number, AttendanceRow[]>
  ): CrawlResult;
}

interface CrawlResult {
  crawledAt: string;
  courses: CourseResult[];
}

interface CourseResult {
  courseId: number;
  courseName: string;
  courseCode: string;
  courseUrl: string;
  professor: string | null;
  term: string | null;
  weeklyModules: WeeklyModule[];
  attendance: AttendanceRow[];
}
```

**Responsibilities**:
- Merge course metadata with per-course weekly and attendance data
- Ensure deterministic field ordering
- Attach ISO 8601 timestamp
- Produce serializable JSON

### Component 5: LectureTimeParser (Optional P1)

**Purpose**: Extracts lecture time from syllabus page. Isolated behind feature flag due to cross-origin iframe risk.

```typescript
interface LectureTimeParser {
  parseLectureTime(page: Page, courseId: number): Promise<string | null>;
}
```

**Responsibilities**:
- Navigate to syllabus page
- Attempt to access cross-origin portal iframe content
- Return `null` if extraction fails due to cross-origin restrictions
- Must not crash the main pipeline on failure

## Data Models

### Canvas API Course Response (Raw)

```typescript
interface CanvasAPICourseRaw {
  id: number;
  name: string;
  course_code: string;
  teachers?: Array<{ display_name: string }>;
  term?: { name: string };
  // additional fields ignored
}
```

**Mapping Rules**:
- `courseId` ← `id`
- `courseName` ← `name`
- `courseCode` ← `course_code`
- `courseUrl` ← constructed as `${LMS_BASE_URL}/courses/${id}`
- `professor` ← `teachers?.[0]?.display_name ?? null`
- `term` ← `term?.name ?? null`

### Output JSON Schema

```typescript
interface CrawlResult {
  crawledAt: string;          // ISO 8601 timestamp
  courses: CourseResult[];
}

interface CourseResult {
  courseId: number;
  courseName: string;
  courseCode: string;
  courseUrl: string;
  professor: string | null;
  term: string | null;
  weeklyModules: WeeklyModule[];   // [] if none
  attendance: AttendanceRow[];      // [] if none
}

interface WeeklyModule {
  week: string;                     // e.g. "1주차"
  items: LearningItem[];
}

interface LearningItem {
  title: string;
  completed: boolean;
  deadline: string | null;          // nullable
}

interface AttendanceRow {
  week: string;
  lesson: string;
  classDate: string;
  lectureType: string;
  status: string;                   // e.g. "출석", "결석", "지각"
}
```

**Validation Rules**:
- `crawledAt` must be valid ISO 8601
- `courseId` must be a positive integer
- `courseName` and `courseCode` must be non-empty strings
- `weeklyModules` and `attendance` must be arrays (empty is valid)
- `deadline` may be `null` or a non-empty string
- `completed` must be boolean


## Key Functions with Formal Specifications

### Function 1: login()

```typescript
async function login(credentials: Credentials): Promise<AuthResult>
```

**Preconditions:**
- `credentials.hyuId` is a non-empty string
- `credentials.hyuPassword` is a non-empty string
- Network connectivity to HY-ON LMS is available

**Postconditions:**
- If successful: returns `{ success: true, page }` where `page` is authenticated and navigated past OAuth
- If failed: returns `{ success: false, error }` where `error` does NOT contain credential values
- Browser instance is launched regardless of outcome (caller responsible for cleanup)

**Loop Invariants:** N/A

### Function 2: fetchActiveCourses()

```typescript
async function fetchActiveCourses(page: Page): Promise<Course[]>
```

**Preconditions:**
- `page` is an authenticated Playwright page with valid session cookies
- Canvas API endpoint `/api/v1/courses` is reachable from the page context

**Postconditions:**
- Returns array of `Course` objects with all required fields populated
- `professor` and `term` may be `null` if not present in API response
- Response has `while(1);` prefix stripped before JSON parsing
- Empty array returned if no active courses exist

**Loop Invariants:** N/A

### Function 3: parseWeeklyModules()

```typescript
async function parseWeeklyModules(page: Page, courseId: number): Promise<WeeklyModule[]>
```

**Preconditions:**
- `page` is authenticated
- `courseId` is a positive integer corresponding to an active course

**Postconditions:**
- Returns array of `WeeklyModule` objects, each containing a `week` string and `items` array
- Each `LearningItem` has `completed` as boolean and `deadline` as `string | null`
- Returns empty array `[]` if the course has no weekly modules or the tool page is unavailable
- Does not throw on missing/empty deadline elements

**Loop Invariants:**
- For each week processed: all previously collected weeks remain valid in the result array

### Function 4: parseAttendance()

```typescript
async function parseAttendance(page: Page, courseId: number): Promise<AttendanceRow[]>
```

**Preconditions:**
- `page` is authenticated
- `courseId` is a positive integer corresponding to an active course

**Postconditions:**
- Returns array of `AttendanceRow` objects with `week`, `lesson`, `classDate`, `lectureType`, `status`
- Returns empty array `[]` if the course has no attendance data or the tool page is unavailable
- Does not throw on missing table structure

**Loop Invariants:**
- For each row processed: all previously collected rows remain valid in the result array

### Function 5: normalize()

```typescript
function normalize(
  courses: Course[],
  weeklyData: Map<number, WeeklyModule[]>,
  attendanceData: Map<number, AttendanceRow[]>
): CrawlResult
```

**Preconditions:**
- `courses` is a valid array of `Course` objects
- `weeklyData` and `attendanceData` keys are subsets of course IDs in `courses`

**Postconditions:**
- Returns `CrawlResult` with `crawledAt` as valid ISO 8601 string
- Every course in `courses` appears exactly once in `result.courses`
- Courses missing from `weeklyData` or `attendanceData` maps get empty arrays
- Output is deterministic: same input always produces same output (except `crawledAt`)
- Output is JSON-serializable via `JSON.stringify()`

**Loop Invariants:**
- For each course processed: `result.courses.length` equals number of courses processed so far

## Algorithmic Pseudocode

### Main Crawl Algorithm

```typescript
async function crawl(): Promise<CrawlResult> {
  // Step 1: Load credentials
  const credentials = loadCredentials(); // from process.env
  // ASSERT: credentials.hyuId !== '' && credentials.hyuPassword !== ''

  // Step 2: Authenticate
  const authResult = await login(credentials);
  if (!authResult.success) {
    throw new Error(`Login failed: ${authResult.error}`);
    // ASSERT: error message does not contain credential values
  }
  const page = authResult.page;

  try {
    // Step 3: Fetch course list via Canvas API
    const courses = await fetchActiveCourses(page);
    // ASSERT: courses is Course[] with valid structure

    // Step 4: Collect per-course data
    const weeklyData = new Map<number, WeeklyModule[]>();
    const attendanceData = new Map<number, AttendanceRow[]>();

    for (const course of courses) {
      // INVARIANT: all entries in weeklyData and attendanceData are valid
      const modules = await parseWeeklyModules(page, course.courseId);
      weeklyData.set(course.courseId, modules);

      const attendance = await parseAttendance(page, course.courseId);
      attendanceData.set(course.courseId, attendance);
    }

    // Step 5: Normalize output
    const result = normalize(courses, weeklyData, attendanceData);
    // ASSERT: result.courses.length === courses.length
    // ASSERT: JSON.stringify(result) does not throw

    return result;
  } finally {
    await page.context().browser()?.close();
  }
}
```

### Canvas API Response Parsing Algorithm

```typescript
function parseCanvasAPIResponse(rawBody: string): unknown {
  // Canvas API prefixes JSON with "while(1);" as CSRF protection
  const PREFIX = 'while(1);';

  // ASSERT: rawBody is a string
  const jsonStr = rawBody.startsWith(PREFIX)
    ? rawBody.slice(PREFIX.length)
    : rawBody;

  return JSON.parse(jsonStr);
  // POSTCONDITION: returns parsed JSON object/array
}
```

### Weekly Module DOM Extraction Algorithm

```typescript
async function parseWeeklyModules(
  page: Page,
  courseId: number
): Promise<WeeklyModule[]> {
  const url = `${LMS_BASE_URL}/courses/${courseId}/external_tools/140`;
  await page.goto(url);

  // Wait for iframe; return [] if timeout
  const iframeEl = await page
    .waitForSelector('iframe[name="tool_content"]', { timeout: 10000 })
    .catch(() => null);

  if (!iframeEl) return [];

  const frame = await iframeEl.contentFrame();
  if (!frame) return [];

  // Wait for module content to render
  await frame
    .waitForSelector('.xnmb-module-title', { timeout: 10000 })
    .catch(() => null);

  const weekElements = await frame.$$('.xnmb-module-title');
  if (weekElements.length === 0) return [];

  const modules: WeeklyModule[] = [];

  for (const weekEl of weekElements) {
    const week = (await weekEl.textContent())?.trim() ?? '';
    // Navigate to sibling/child items within this week's container
    const container = await weekEl.evaluateHandle(
      (el) => el.closest('.xnmb-module') ?? el.parentElement
    );

    const itemEls = await container.$$('.xnmb-module_item-left-title');
    const items: LearningItem[] = [];

    for (const itemEl of itemEls) {
      const title = (await itemEl.textContent())?.trim() ?? '';
      const row = await itemEl.evaluateHandle(
        (el) => el.closest('.xnmb-module_item') ?? el.parentElement
      );

      // Completion: check for completed class
      const completedEl = await row.$('.xnmb-module_item-completed');
      const completed = completedEl !== null;

      // Deadline: nullable
      const deadlineEl = await row.$('.xncb-component-sub_d_day, [class*="d_day"]');
      const deadlineText = deadlineEl
        ? ((await deadlineEl.textContent())?.trim() || null)
        : null;

      items.push({ title, completed, deadline: deadlineText });
    }

    modules.push({ week, items });
  }

  return modules;
}
```

## Example Usage

```typescript
import { crawl } from './crawler';

// Basic usage
const result = await crawl();
console.log(JSON.stringify(result, null, 2));

// Example output structure
const exampleOutput: CrawlResult = {
  crawledAt: '2025-01-15T09:30:00.000Z',
  courses: [
    {
      courseId: 12345,
      courseName: '데이터구조',
      courseCode: 'CSE2010-01',
      courseUrl: 'https://hyon.hanyang.ac.kr/courses/12345',
      professor: '김교수',
      term: '2025-1학기',
      weeklyModules: [
        {
          week: '1주차',
          items: [
            { title: '강의 소개 영상', completed: true, deadline: null },
            { title: '과제 1', completed: false, deadline: 'D-3' },
          ],
        },
      ],
      attendance: [
        {
          week: '1',
          lesson: '1',
          classDate: '2025-03-04',
          lectureType: '대면',
          status: '출석',
        },
      ],
    },
    {
      courseId: 67890,
      courseName: '운영체제',
      courseCode: 'CSE3206-01',
      courseUrl: 'https://hyon.hanyang.ac.kr/courses/67890',
      professor: null,
      term: '2025-1학기',
      weeklyModules: [],
      attendance: [],
    },
  ],
};
```

## Correctness Properties

The following properties must hold for any valid crawl result:

1. **∀ course ∈ result.courses**: `course.courseId > 0 ∧ course.courseName ≠ "" ∧ course.courseCode ≠ ""`
2. **∀ course ∈ result.courses**: `course.weeklyModules` is an array (possibly empty, never `undefined` or `null`)
3. **∀ course ∈ result.courses**: `course.attendance` is an array (possibly empty, never `undefined` or `null`)
4. **∀ module ∈ course.weeklyModules**: `module.week ≠ "" ∧ module.items` is an array
5. **∀ item ∈ module.items**: `item.title ≠ "" ∧ typeof item.completed === "boolean"`
6. **∀ item ∈ module.items**: `item.deadline === null ∨ (typeof item.deadline === "string" ∧ item.deadline ≠ "")`
7. **∀ row ∈ course.attendance**: all fields (`week`, `lesson`, `classDate`, `lectureType`, `status`) are non-empty strings
8. **Determinism**: `normalize(C, W, A)` called twice with identical inputs produces identical outputs (except `crawledAt`)
9. **Serializability**: `JSON.parse(JSON.stringify(result))` deep-equals `result`
10. **No secret leakage**: No error message or log output contains `credentials.hyuId` or `credentials.hyuPassword`
11. **Graceful degradation**: If a course has no modules page, `weeklyModules === []`; if no attendance page, `attendance === []`

## Error Handling

### Error Scenario 1: Login Failure

**Condition**: Invalid credentials or OAuth redirect fails
**Response**: Return `{ success: false, error: "Login failed: authentication rejected" }` — generic message, no credential values
**Recovery**: Caller receives `AuthResult` with `success: false`, can retry or abort

### Error Scenario 2: Canvas API Unavailable

**Condition**: `/api/v1/courses` returns non-200 or network error
**Response**: Throw descriptive error with HTTP status code
**Recovery**: Caller handles error; browser is cleaned up in `finally` block

### Error Scenario 3: Tool Iframe Not Found

**Condition**: `iframe[name="tool_content"]` does not appear within timeout on external_tools page
**Response**: Return empty array `[]` for that course's modules/attendance
**Recovery**: Continue processing remaining courses

### Error Scenario 4: Missing DOM Selectors

**Condition**: Expected CSS selectors (`.xnmb-module-title`, etc.) not found inside iframe
**Response**: Return empty array `[]` for that course
**Recovery**: Continue processing remaining courses

### Error Scenario 5: Empty or Missing Deadline

**Condition**: Deadline element exists but has empty text, or element doesn't exist
**Response**: Set `deadline: null` in the `LearningItem`
**Recovery**: No recovery needed — this is expected behavior

### Error Scenario 6: Cross-Origin Iframe (Lecture Time)

**Condition**: Syllabus page lecture time is inside cross-origin portal iframe
**Response**: `parseLectureTime()` returns `null`
**Recovery**: Feature is optional P1; main pipeline unaffected

## Testing Strategy

### Unit Testing Approach

- Test `parseCanvasAPIResponse()` with and without `while(1);` prefix
- Test `normalize()` with various combinations of empty/populated data
- Test credential loading with missing/empty env vars
- Test error message sanitization (no secrets in output)

### Property-Based Testing Approach

**Property Test Library**: fast-check

- Generate random `Course[]` arrays and verify `normalize()` output length matches input length
- Generate random `LearningItem` arrays with nullable deadlines and verify serialization roundtrip
- Generate random `AttendanceRow` arrays and verify all fields are non-empty strings in output

### Integration Testing Approach

- End-to-end test with real LMS credentials (manual, not CI)
- Mock Playwright page for iframe navigation and DOM extraction
- Verify full pipeline produces valid `CrawlResult` schema against mock data

## Performance Considerations

- Sequential per-course navigation is acceptable given typical enrollment of 5-8 courses
- Iframe wait timeouts set to 10 seconds to avoid hanging on unresponsive pages
- Browser launched in headless mode to minimize resource usage
- Single browser context reused across all course navigations

## Security Considerations

- Credentials loaded exclusively from `process.env` (via `.env` file)
- `.env` is in `.gitignore` — must never be committed
- Error messages are sanitized to never include credential values
- No credentials stored in memory beyond the login function scope
- Headless browser session is destroyed in `finally` block after crawl completes

## Dependencies

- `playwright`: Headless browser automation for OAuth login and DOM parsing
- `dotenv`: Load `.env` file into `process.env`
- `typescript`: Type safety and development tooling
- `fast-check` (dev): Property-based testing
