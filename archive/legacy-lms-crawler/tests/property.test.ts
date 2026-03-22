import { describe, it } from 'node:test';
import assert from 'node:assert';
import fc from 'fast-check';
import { normalize } from '../src/normalizer';
import type { Course, WeeklyModule, LearningItem, AttendanceRow } from '../src/types';

const courseArb = fc.record({
  courseId: fc.integer({ min: 1 }),
  courseName: fc.string({ minLength: 1 }),
  courseCode: fc.string({ minLength: 1 }),
  courseUrl: fc.string(),
  professor: fc.option(fc.string({ minLength: 1 }), { nil: null }),
  term: fc.option(fc.string({ minLength: 1 }), { nil: null }),
});

const learningItemArb = fc.record({
  title: fc.string({ minLength: 1 }),
  completed: fc.boolean(),
  deadline: fc.option(fc.string({ minLength: 1 }), { nil: null }),
});

const weeklyModuleArb = fc.record({
  week: fc.string({ minLength: 1 }),
  items: fc.array(learningItemArb),
});

const attendanceRowArb = fc.record({
  week: fc.string({ minLength: 1 }),
  lesson: fc.string({ minLength: 1 }),
  classDate: fc.string({ minLength: 1 }),
  lectureType: fc.string({ minLength: 1 }),
  status: fc.string({ minLength: 1 }),
});

describe('12.1 normalize output length === input length', () => {
  it('property test', () => {
    fc.assert(
      fc.property(fc.array(courseArb), (courses) => {
        const result = normalize(courses, new Map(), new Map());
        return result.courses.length === courses.length;
      }),
      { numRuns: 100 }
    );
  });
});

describe('12.2 LearningItem JSON roundtrip', () => {
  it('property test', () => {
    fc.assert(
      fc.property(learningItemArb, (item) => {
        const parsed = JSON.parse(JSON.stringify(item));
        return parsed.title === item.title &&
          parsed.completed === item.completed &&
          parsed.deadline === item.deadline;
      }),
      { numRuns: 100 }
    );
  });
});

describe('12.3 AttendanceRow fields non-empty in normalized output', () => {
  it('property test', () => {
    fc.assert(
      fc.property(attendanceRowArb, courseArb, (row, course) => {
        const attendanceMap = new Map<number, AttendanceRow[]>([[course.courseId, [row]]]);
        const result = normalize([course], new Map(), attendanceMap);
        const r = result.courses[0].attendance[0];
        return (
          r.week.length > 0 &&
          r.lesson.length > 0 &&
          r.classDate.length > 0 &&
          r.lectureType.length > 0 &&
          r.status.length > 0
        );
      }),
      { numRuns: 100 }
    );
  });
});

describe('12.4 weeklyModules and attendance always arrays', () => {
  it('property test', () => {
    fc.assert(
      fc.property(courseArb, (course) => {
        const result = normalize([course], new Map(), new Map());
        return (
          Array.isArray(result.courses[0].weeklyModules) &&
          Array.isArray(result.courses[0].attendance)
        );
      }),
      { numRuns: 100 }
    );
  });
});