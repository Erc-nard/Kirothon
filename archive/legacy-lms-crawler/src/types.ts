import { Page } from 'playwright';

export interface Credentials {
  hyuId: string;
  hyuPassword: string;
}

export type AuthResult =
  | { success: true; page: Page }
  | { success: false; error: string };

export interface Course {
  courseId: number;
  courseName: string;
  courseCode: string;
  courseUrl: string;
  professor: string | null;
  term: string | null;
}

export interface WeeklyModule {
  week: string;
  items: LearningItem[];
}

export interface LearningItem {
  title: string;
  completed: boolean;
  deadline: string | null;
}

export interface AttendanceRow {
  week: string;
  lesson: string;
  classDate: string;
  lectureType: string;
  status: string;
}

export interface CourseResult {
  courseId: number;
  courseName: string;
  courseCode: string;
  courseUrl: string;
  professor: string | null;
  term: string | null;
  weeklyModules: WeeklyModule[];
  attendance: AttendanceRow[];
}

export interface CrawlResult {
  crawledAt: string;
  courses: CourseResult[];
}