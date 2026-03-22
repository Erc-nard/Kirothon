# Tasks: HY-ON LMS Course Crawler

## Task 1: Project Setup and Configuration
- [x] 1.1 Initialize Node.js project with `package.json` and TypeScript configuration (`tsconfig.json`)
- [x] 1.2 Install dependencies: `playwright`, `dotenv`, `typescript`, and dev dependencies (`fast-check`, `@types/node`)
- [x] 1.3 Verify `.env.example` defines `HYU_ID=` and `HYU_PASSWORD=` and `.gitignore` includes `.env`
- [x] 1.4 Create `src/` directory structure with entry point `src/index.ts`

## Task 2: Credential Loading and Validation
- [x] 2.1 Create `src/config.ts` that loads `HYU_ID` and `HYU_PASSWORD` from `process.env` using `dotenv`
- [x] 2.2 Implement validation: throw descriptive error if either credential is missing or empty
- [x] 2.3 Ensure error messages never contain actual credential values

## Task 3: Authentication Module
- [x] 3.1 Create `src/auth.ts` with `login(credentials: Credentials): Promise<AuthResult>` function
- [x] 3.2 Implement Playwright headless browser launch and navigation to HY-ON LMS login page
- [x] 3.3 Implement OAuth redirect flow: fill credentials, submit, wait for authenticated dashboard
- [x] 3.4 Implement login success detection (URL check or dashboard element presence)
- [x] 3.5 Return `{ success: true, page }` on success or `{ success: false, error }` on failure with sanitized error message

## Task 4: Canvas API Course List Fetching
- [x] 4.1 Create `src/api.ts` with `fetchActiveCourses(page: Page): Promise<Course[]>` function
- [x] 4.2 Implement `parseCanvasAPIResponse()` to strip `while(1);` prefix and parse JSON
- [x] 4.3 Implement API request to `/api/v1/courses?enrollment_state=active&per_page=50` using page context
- [x] 4.4 Map raw Canvas API response to `Course` type with `courseId`, `courseName`, `courseCode`, `courseUrl`, nullable `professor` and `term`
- [x] 4.5 Handle empty course list (return `[]`)

## Task 5: Weekly Module DOM Parser
- [x] 5.1 Create `src/parsers/weekly.ts` with `parseWeeklyModules(page: Page, courseId: number): Promise<WeeklyModule[]>`
- [x] 5.2 Implement navigation to `/courses/{id}/external_tools/140` and iframe access (`iframe[name="tool_content"]`)
- [x] 5.3 Implement week extraction from `.xnmb-module-title` elements
- [x] 5.4 Implement learning item extraction: title from `.xnmb-module_item-left-title`, completion from `.xnmb-module_item-completed`, deadline from `.xncb-component-sub_d_day`
- [x] 5.5 Handle nullable deadline (return `null` if element missing or text empty)
- [x] 5.6 Return empty array `[]` when iframe not found, timeout, or no module content

## Task 6: Attendance DOM Parser
- [x] 6.1 Create `src/parsers/attendance.ts` with `parseAttendance(page: Page, courseId: number): Promise<AttendanceRow[]>`
- [x] 6.2 Implement navigation to `/courses/{id}/external_tools/138` and iframe access
- [x] 6.3 Implement attendance table row extraction with fields: `week`, `lesson`, `classDate`, `lectureType`, `status`
- [x] 6.4 Return empty array `[]` when iframe not found, timeout, or no attendance table

## Task 7: Output Normalizer
- [x] 7.1 Create `src/normalizer.ts` with `normalize()` function matching the design interface
- [x] 7.2 Merge course metadata with per-course weekly and attendance data maps
- [x] 7.3 Default to empty arrays for courses missing from weekly or attendance maps
- [x] 7.4 Attach ISO 8601 `crawledAt` timestamp
- [x] 7.5 Ensure output is deterministic and JSON-serializable

## Task 8: Main Crawler Orchestration
- [x] 8.1 Create `src/crawler.ts` with `crawl(): Promise<CrawlResult>` function
- [x] 8.2 Wire together: credential loading → login → fetchActiveCourses → per-course parsing → normalize
- [x] 8.3 Implement `try/finally` block to ensure browser cleanup on success or failure
- [x] 8.4 Create `src/index.ts` entry point that calls `crawl()` and writes JSON output

## Task 9: Type Definitions
- [x] 9.1 Create `src/types.ts` with all shared interfaces: `Credentials`, `AuthResult`, `Course`, `WeeklyModule`, `LearningItem`, `AttendanceRow`, `CourseResult`, `CrawlResult`

## Task 10: Lecture Schedule Parser
- [x] 10.1 Create `src/parsers/lectureSchedule.ts` with `parseLectureSchedule(page: Page, courseId: number): Promise<string | null>`
- [x] 10.2 Fetch `syllabus_body` via Canvas API, extract portal iframe URL, navigate and parse `강의시간` field
- [x] 10.3 Return `null` on any failure without throwing
- [x] 10.4 Decode HTML entities (`&amp;` → `&`) in portal URL before navigation

## Task 13: Announcements Parser
- [x] 13.1 Create `src/parsers/announcements.ts` with `parseAnnouncements(page: Page, courseId: number): Promise<Announcement[]>`
- [x] 13.2 Fetch from Canvas API `/api/v1/announcements?context_codes[]=course_{id}&per_page=20&include[]=message`
- [x] 13.3 Map response to `Announcement` with `id`, `title`, `postedAt`, `message`
- [x] 13.4 Return `[]` on any error

## Task 14: Wire announcements and lectureSchedule into output
- [x] 14.1 Add `Announcement` interface and `announcements`/`lectureSchedule` fields to `CourseResult` in `src/types.ts`
- [x] 14.2 Update `normalize()` in `src/normalizer.ts` to accept and merge announcements and lectureSchedule maps
- [x] 14.3 Update `src/crawler.ts` to collect and pass announcements and lectureSchedule per course

## Task 11: Unit Tests
- [x] 11.1 Test `parseCanvasAPIResponse()` with and without `while(1);` prefix
- [x] 11.2 Test `normalize()` with empty courses, partial data, and full data
- [x] 11.3 Test credential loading with missing/empty env vars
- [x] 11.4 Test error message sanitization (no credential values in error output)

## Task 12: Property-Based Tests
- [x] 12.1 Property test: `normalize()` output length always equals input courses length
- [x] 12.2 Property test: all `LearningItem` objects with nullable deadlines survive JSON roundtrip
- [x] 12.3 Property test: all `AttendanceRow` fields are non-empty strings in normalized output
- [x] 12.4 Property test: `weeklyModules` and `attendance` are always arrays, never undefined/null
