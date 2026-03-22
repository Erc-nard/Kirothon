import { Page } from 'playwright';
import type { Course } from './types.js';
import { LMS_BASE_URL } from './auth.js';

interface CanvasAPICourseRaw {
  id: number;
  name: string;
  course_code: string;
  teachers?: Array<{ display_name: string }>;
  term?: { name: string };
}

export function parseCanvasAPIResponse(rawBody: string): CanvasAPICourseRaw[] {
  const body = rawBody.startsWith('while(1);')
    ? rawBody.slice(9)
    : rawBody;
  return JSON.parse(body);
}

export async function fetchActiveCourses(page: Page): Promise<Course[]> {
  const url = `${LMS_BASE_URL}/api/v1/courses?enrollment_state=active&include[]=teachers&include[]=term&per_page=50`;

  const response = await page.evaluate(async (fetchUrl) => {
    const res = await fetch(fetchUrl);
    return res.text();
  }, url);

  const rawCourses: CanvasAPICourseRaw[] = parseCanvasAPIResponse(response);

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