import type { Course, WeeklyModule, AttendanceRow, CourseResult, CrawlResult, Announcement } from './types.js';

export function normalize(
  courses: Course[],
  weeklyData: Map<number, WeeklyModule[]>,
  attendanceData: Map<number, AttendanceRow[]>,
  announcementsData: Map<number, Announcement[]>,
  lectureScheduleData: Map<number, string | null>
): CrawlResult {
  const courseResults: CourseResult[] = courses.map((course) => ({
    courseId: course.courseId,
    courseName: course.courseName,
    courseCode: course.courseCode,
    courseUrl: course.courseUrl,
    professor: course.professor,
    term: course.term,
    weeklyModules: weeklyData.get(course.courseId) ?? [],
    attendance: attendanceData.get(course.courseId) ?? [],
    announcements: announcementsData.get(course.courseId) ?? [],
    lectureSchedule: lectureScheduleData.get(course.courseId) ?? null,
  }));

  return {
    crawledAt: new Date().toISOString(),
    courses: courseResults,
  };
}