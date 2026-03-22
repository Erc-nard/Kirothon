import { Course, WeeklyModule, AttendanceRow, CrawlResult, CourseResult } from './types';

export function normalize(
  courses: Course[],
  weeklyData: Map<number, WeeklyModule[]>,
  attendanceData: Map<number, AttendanceRow[]>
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
  }));

  return {
    crawledAt: new Date().toISOString(),
    courses: courseResults,
  };
}