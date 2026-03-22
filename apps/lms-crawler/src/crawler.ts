import { loadCredentials } from './config';
import { login } from './auth';
import { fetchActiveCourses } from './api';
import { parseWeeklyModules } from './parsers/weekly';
import { parseAttendance } from './parsers/attendance';
import { parseAnnouncements } from './parsers/announcements';
import { parseLectureSchedule } from './parsers/lectureSchedule';
import { normalize } from './normalizer';
import type { CrawlResult, WeeklyModule, AttendanceRow, Announcement } from './types';

export async function crawl(): Promise<CrawlResult> {
  const credentials = loadCredentials();
  const authResult = await login(credentials);

  if (!authResult.success) {
    throw new Error(`Login failed: ${authResult.error}`);
  }

  const page = authResult.page;

  try {
    const courses = await fetchActiveCourses(page);
    const weeklyData = new Map<number, WeeklyModule[]>();
    const attendanceData = new Map<number, AttendanceRow[]>();
    const announcementsData = new Map<number, Announcement[]>();
    const lectureScheduleData = new Map<number, string | null>();

    for (const course of courses) {
      const [weekly, attendance, announcements, lectureSchedule] = await Promise.all([
        (async () => {
          const p = await page.context().newPage();
          try { return await parseWeeklyModules(p, course.courseId); }
          finally { await p.close(); }
        })(),
        (async () => {
          const p = await page.context().newPage();
          try { return await parseAttendance(p, course.courseId); }
          finally { await p.close(); }
        })(),
        parseAnnouncements(page, course.courseId),
        parseLectureSchedule(page, course.courseId),
      ]);

      weeklyData.set(course.courseId, weekly);
      attendanceData.set(course.courseId, attendance);
      announcementsData.set(course.courseId, announcements);
      lectureScheduleData.set(course.courseId, lectureSchedule);
    }

    return normalize(courses, weeklyData, attendanceData, announcementsData, lectureScheduleData);
  } finally {
    await page.context().browser()?.close();
  }
}