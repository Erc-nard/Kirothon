# Requirements: HY-ON LMS Course Crawler

## Requirement 1: Authentication and Credential Management

### User Stories
- As a user, I want the crawler to log into HY-ON LMS using my `.env` credentials so that I can collect my course data without manual browser interaction.
- As a user, I want login failures to be reported safely so that my credentials are never leaked in error messages or logs.

### Acceptance Criteria
1. Given valid `HYU_ID` and `HYU_PASSWORD` in `.env`, the crawler authenticates via OAuth redirect and obtains an active session.
2. Given missing or empty credentials, the crawler exits with a descriptive error before attempting login.
3. Given invalid credentials, the crawler returns a login failure error that does not contain the credential values.
4. `.env.example` defines `HYU_ID=` and `HYU_PASSWORD=` as placeholders.
5. `.env` is listed in `.gitignore` and is never committed.

### Correctness Properties
```
Property: no_secret_leakage
  For all error messages E produced by login():
    E does not contain credentials.hyuId AND
    E does not contain credentials.hyuPassword

Property: credential_source
  For all credential loading operations:
    credentials are read exclusively from process.env
```

---

## Requirement 2: Active Course List Collection

### User Stories
- As a user, I want the crawler to retrieve my active enrolled courses so that I know which courses to collect data from.
- As a user, I want course metadata (name, code, URL, professor, term) so that I can identify each course.

### Acceptance Criteria
1. The crawler fetches active courses from Canvas API endpoint `/api/v1/courses?enrollment_state=active&per_page=50`.
2. The `while(1);` prefix is stripped from the API response before JSON parsing.
3. For each course, the output includes `courseId`, `courseName`, `courseCode`, `courseUrl`, and nullable `professor` and `term`.
4. The crawler works without HYU LMS Helper browser extension installed.
5. If no active courses exist, the crawler returns an empty courses array.

### Correctness Properties
```
Property: course_field_validity
  For all courses C in result.courses:
    C.courseId > 0 AND
    C.courseName is non-empty string AND
    C.courseCode is non-empty string AND
    C.courseUrl is non-empty string AND
    (C.professor is null OR C.professor is non-empty string) AND
    (C.term is null OR C.term is non-empty string)

Property: while1_prefix_handling
  For all raw API responses R:
    parseCanvasAPIResponse(R) successfully parses JSON
    regardless of whether R starts with "while(1);" or not
```

---

## Requirement 3: Weekly Learning Module Collection

### User Stories
- As a user, I want the crawler to collect weekly learning items per course so that I can track my progress.
- As a user, I want to see completion status and deadlines for each learning item when available.

### Acceptance Criteria
1. For each course, the crawler navigates to `/courses/{id}/external_tools/140` and parses the `iframe[name="tool_content"]` content.
2. Weekly modules are extracted using `.xnmb-module-title` for week names.
3. Learning items are extracted using `.xnmb-module_item-left-title` for titles.
4. Completion status is determined by the presence of `.xnmb-module_item-completed`.
5. Deadline text is extracted from `.xncb-component-sub_d_day` or equivalent d-day element; if absent or empty, `deadline` is `null`.
6. For courses without weekly modules, the crawler returns an empty `weeklyModules` array.

### Correctness Properties
```
Property: weekly_module_structure
  For all modules M in course.weeklyModules:
    M.week is non-empty string AND
    M.items is an array AND
    For all items I in M.items:
      I.title is non-empty string AND
      typeof I.completed === "boolean" AND
      (I.deadline === null OR (typeof I.deadline === "string" AND I.deadline !== ""))

Property: graceful_empty_modules
  For all courses C where external_tools/140 has no module content:
    C.weeklyModules === []
```

---

## Requirement 4: Attendance Data Collection

### User Stories
- As a user, I want the crawler to collect attendance records per course so that I can verify my attendance status.

### Acceptance Criteria
1. For each course, the crawler navigates to `/courses/{id}/external_tools/138` and parses the `iframe[name="tool_content"]` content.
2. Attendance rows are extracted from the table with fields: `week`, `lesson`, `classDate`, `lectureType`, `status`.
3. For courses without attendance data, the crawler returns an empty `attendance` array.

### Correctness Properties
```
Property: attendance_row_validity
  For all rows R in course.attendance:
    R.week is non-empty string AND
    R.lesson is non-empty string AND
    R.classDate is non-empty string AND
    R.lectureType is non-empty string AND
    R.status is non-empty string

Property: graceful_empty_attendance
  For all courses C where external_tools/138 has no attendance table:
    C.attendance === []
```

---

## Requirement 5: Output Normalization

### User Stories
- As a user, I want the crawler output to be a stable, deterministic JSON schema so that downstream tools can reliably consume it.

### Acceptance Criteria
1. The output includes a top-level `crawledAt` field with an ISO 8601 timestamp.
2. Each course in the output contains `courseId`, `courseName`, `courseCode`, `courseUrl`, `professor`, `term`, `weeklyModules`, and `attendance`.
3. `weeklyModules` and `attendance` are always arrays (empty if no data), never `undefined` or `null`.
4. The output is serializable via `JSON.stringify()` and round-trips via `JSON.parse(JSON.stringify(result))`.
5. The `normalize()` function produces identical output for identical input (deterministic).

### Correctness Properties
```
Property: output_serializability
  For all CrawlResult R:
    JSON.parse(JSON.stringify(R)) deep-equals R

Property: output_determinism
  For all inputs (courses, weeklyData, attendanceData):
    normalize(courses, weeklyData, attendanceData) called twice
    produces identical output (excluding crawledAt)

Property: no_undefined_arrays
  For all courses C in result.courses:
    Array.isArray(C.weeklyModules) === true AND
    Array.isArray(C.attendance) === true
```

---

## Requirement 6: Lecture Time Extraction (Optional P1)

### User Stories
- As a user, I want lecture time from the syllabus page if extractable, but I understand this may fail due to cross-origin iframe restrictions.

### Acceptance Criteria
1. Lecture time extraction is isolated in a separate module or behind a feature flag.
2. If the cross-origin iframe blocks access, the parser returns `null` without crashing.
3. Failure of lecture time extraction does not affect the main crawl pipeline.

### Correctness Properties
```
Property: lecture_time_isolation
  For all crawl executions:
    failure of parseLectureTime() does not cause
    the main crawl() function to throw or return invalid data
```

---

## Requirement 7: Error Resilience

### User Stories
- As a user, I want the crawler to handle edge cases gracefully so that partial data is still collected when some courses have missing content.

### Acceptance Criteria
1. Empty or missing deadline values do not crash the pipeline.
2. Courses with no generated weeks return empty `weeklyModules` array.
3. Courses with differing left-side menus are handled without error.
4. Iframe load timeouts result in empty arrays, not exceptions.
5. The browser is always cleaned up in a `finally` block, even on errors.

### Correctness Properties
```
Property: null_deadline_safety
  For all LearningItem I:
    setting I.deadline = null does not cause
    normalize() or JSON.stringify() to throw

Property: browser_cleanup
  For all crawl() executions (success or failure):
    the browser instance is closed after execution completes
```
