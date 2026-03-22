# HY-ON LMS Course Crawler

Headless crawler for HY-ON LMS (`learning.hanyang.ac.kr`, Canvas-based). Authenticates via OAuth redirect through `api.hanyang.ac.kr`, then collects active enrolled courses, weekly learning items with completion status, attendance data, announcements, and lecture schedules. Outputs normalized JSON.

## Setup

```bash
npm install
npx playwright install chromium
```

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

```
HYU_ID=your_student_id
HYU_PASSWORD=your_password
```

## Usage

```bash
npm run build
npm start
```

Or run directly with tsx:

```bash
npx tsx src/index.ts
```

Output is printed to stdout as JSON.

## Output Schema

```json
{
  "crawledAt": "2025-01-15T09:30:00.000Z",
  "courses": [
    {
      "courseId": 12345,
      "courseName": "데이터구조",
      "courseCode": "CSE2010-01",
      "courseUrl": "https://learning.hanyang.ac.kr/courses/12345",
      "professor": "김교수",
      "term": "2026년 1학기",
      "lectureSchedule": "화 09:00-11:00 IT.BT관 501강의실,금 09:00-11:00 IT.BT관 501강의실",
      "weeklyModules": [
        {
          "week": "1주차",
          "items": [
            { "title": "강의 소개 영상", "completed": true, "deadline": null },
            { "title": "과제 1", "completed": false, "deadline": "D-3" }
          ]
        }
      ],
      "attendance": [],
      "announcements": [
        {
          "id": 123,
          "title": "공지사항 제목",
          "postedAt": "2026-03-15T12:35:00Z",
          "message": "<p>공지 내용</p>"
        }
      ]
    }
  ]
}
```

## Optional: Lecture Time Extraction (P1)

Disabled by default due to cross-origin iframe risk. Enable with:

```
ENABLE_LECTURE_TIME=true
```

## Architecture

```
src/
├── index.ts          # Entry point
├── crawler.ts        # Main orchestration
├── config.ts         # Credential loading from .env
├── auth.ts           # Playwright OAuth login (learning.hanyang.ac.kr → api.hanyang.ac.kr)
├── api.ts            # Canvas REST API client
├── normalizer.ts     # Output normalization
├── types.ts          # Shared TypeScript interfaces
└── parsers/
    ├── weekly.ts         # Weekly module DOM parser (external_tools/140)
    ├── attendance.ts     # Attendance table DOM parser (external_tools/138)
    ├── announcements.ts  # Announcements via Canvas API
    ├── lectureSchedule.ts # Lecture schedule via portal syllabus page
    └── lectureTime.ts    # (legacy, unused)
```

## Tests

```bash
npm test
```

18 tests: 14 unit + 4 property-based (fast-check).
