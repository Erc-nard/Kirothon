import { loadCredentials } from './config';
import { login } from './auth';
import { fetchActiveCourses } from './api';
import { parseWeeklyModules } from './parsers/weekly';
import { parseAttendance } from './parsers/attendance';
import { normalize } from './normalizer';
import { CrawlResult, WeeklyModule, AttendanceRow } from './types';

export async function crawl(): Promise<CrawlResult> {
  const credentials = loadCredentials();

  const authResult = await login(credentials);
  if (!authResult.success) {
    throw new Error(authResult.error);
  }

  const page = authResult.page;

  try {
    const courses = await fetchActiveCourses(page);

    const weeklyData = new Map<number, WeeklyModule[]>();
    const attendanceData = new Map<number, AttendanceRow[]>();

    for (const course of courses) {
      const weekly = await parseWeeklyModules(page, course.courseId);
      const attendance = await parseAttendance(page, course.courseId);

      weeklyData.set(course.courseId, weekly);
      attendanceData.set(course.courseId, attendance);
    }

    return normalize(courses, weeklyData, attendanceData);
  } finally {
    await page.context().browser()?.close();
  }
}