# HY-ON LMS Course Crawler

Headless crawler for HY-ON LMS (Canvas-based). Authenticates via OAuth redirect, then collects active enrolled courses, weekly learning items with completion status, and attendance data. Outputs normalized JSON.

## Setup

```bash
npm install
npx playwright install chromium
cp .env.example .env
# Edit .env and fill in HYU_ID and HYU_PASSWORD
```

## Usage

```bash
npm start
```

Outputs JSON to stdout:

```json
{
  "crawledAt": "2025-01-15T09:30:00.000Z",
  "courses": [
    {
      "courseId": 12345,
      "courseName": "데이터구조",
      "courseCode": "CSE2010-01",
      "courseUrl": "https://hyon.hanyang.ac.kr/courses/12345",
      "professor": "김교수",
      "term": "2025-1학기",
      "weeklyModules": [
        {
          "week": "1주차",
          "items": [
            { "title": "강의 소개 영상", "completed": true, "deadline": null }
          ]
        }
      ],
      "attendance": [
        { "week": "1", "lesson": "1", "classDate": "2025-03-04", "lectureType": "대면", "status": "출석" }
      ]
    }
  ]
}
```

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `HYU_ID` | Yes | HY-ON LMS username |
| `HYU_PASSWORD` | Yes | HY-ON LMS password |
| `ENABLE_LECTURE_TIME` | No | Set to `true` to enable optional lecture time extraction from syllabus |

## Commands

```bash
npm start      # Run crawler, output JSON to stdout
npm run build  # Compile TypeScript to dist/
npm test       # Run unit and property-based tests
```

## Architecture

```
src/
├── index.ts          # Entry point
├── crawler.ts        # Main orchestration (crawl())
├── config.ts         # Credential loading from .env
├── auth.ts           # OAuth login via Playwright
├── api.ts            # Canvas REST API client
├── normalizer.ts     # Merge and normalize output
├── types.ts          # Shared TypeScript interfaces
└── parsers/
    ├── weekly.ts       # Weekly module DOM parser (external_tools/140)
    ├── attendance.ts   # Attendance DOM parser (external_tools/138)
    └── lectureTime.ts  # Optional lecture time parser (syllabus page)
tests/
├── unit.test.ts      # Unit tests (node:test)
└── property.test.ts  # Property-based tests (fast-check)
```
