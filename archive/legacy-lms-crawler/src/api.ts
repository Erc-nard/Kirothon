import { Page } from 'playwright';
import { Course } from './types';

const LMS_BASE_URL = 'https://hyon.hanyang.ac.kr';

interface CanvasAPICourseRaw {
  id: number;
  name: string;
  course_code: string;
  teachers?: Array<{ display_name: string }>;
  term?: { name: string };
}

export function parseCanvasAPIResponse(rawBody: string): CanvasAPICourseRaw[] {
  const trimmed = rawBody.trim();
  const jsonStr = trimmed.startsWith('while(1);') ? trimmed.slice(9) : trimmed;
  return JSON.parse(jsonStr) as CanvasAPICourseRaw[];
}

export async function fetchActiveCourses(page: Page): Promise<Course[]> {
  const url = `${LMS_BASE_URL}/api/v1/courses?enrollment_state=active&per_page=50`;
  const response = await page.request.get(url);
  const body = await response.text();

  const rawCourses = parseCanvasAPIResponse(body);

  if (!rawCourses || rawCourses.length === 0) {
    return [];
  }

  return rawCourses.map((raw) => ({
    courseId: raw.id,
    courseName: raw.name,
    courseCode: raw.course_code,
    courseUrl: `${LMS_BASE_URL}/courses/${raw.id}`,
    professor: raw.teachers?.[0]?.display_name ?? null,
    term: raw.term?.name ?? null,
  }));
}