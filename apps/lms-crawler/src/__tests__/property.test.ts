import { test } from 'node:test';
import assert from 'node:assert';
import fc from 'fast-check';
import { normalize } from '../normalizer.js';
import type { Course, LearningItem, AttendanceRow, WeeklyModule } from '../types.js';

test('12.1: normalize() output length === input courses length', () => {
  fc.assert(
    fc.property(
      fc.array(
        fc.record({
          courseId: fc.integer({ min: 1 }),
          courseName: fc.string({ minLength: 1 }),
          courseCode: fc.string({ minLength: 1 }),
          courseUrl: fc.string({ minLength: 1 }),
          professor: fc.oneof(fc.constant(null), fc.string({ minLength: 1 })),
          term: fc.oneof(fc.constant(null), fc.string({ minLength: 1 })),
        })
      ),
      (courses: Course[]) => {
        const result = normalize(courses, new Map(), new Map(), new Map(), new Map());
        assert.strictEqual(result.courses.length, courses.length);
      }
    )
  );
});

test('12.2: LearningItem with nullable deadlines survives JSON roundtrip', () => {
  fc.assert(
    fc.property(
      fc.record({
        title: fc.string({ minLength: 1 }),
        completed: fc.boolean(),
        deadline: fc.oneof(fc.constant(null), fc.string({ minLength: 1 })),
      }),
      (item: LearningItem) => {
        const roundtrip = JSON.parse(JSON.stringify(item));
        assert.deepStrictEqual(roundtrip, item);
      }
    )
  );
});

test('12.3: AttendanceRow fields are non-empty strings in normalized output', () => {
  fc.assert(
    fc.property(
      fc.array(
        fc.record({
          courseId: fc.integer({ min: 1 }),
          courseName: fc.string({ minLength: 1 }),
          courseCode: fc.string({ minLength: 1 }),
          courseUrl: fc.string({ minLength: 1 }),
          professor: fc.oneof(fc.constant(null), fc.string({ minLength: 1 })),
          term: fc.oneof(fc.constant(null), fc.string({ minLength: 1 })),
        })
      ),
      fc.array(
        fc.record({
          week: fc.string({ minLength: 1 }),
          lesson: fc.string({ minLength: 1 }),
          classDate: fc.string({ minLength: 1 }),
          lectureType: fc.string({ minLength: 1 }),
          status: fc.string({ minLength: 1 }),
        })
      ),
      (courses: Course[], attendanceRows: AttendanceRow[]) => {
        const attendanceData = new Map<number, AttendanceRow[]>();
        if (courses.length > 0) {
          attendanceData.set(courses[0].courseId, attendanceRows);
        }
        const result = normalize(courses, new Map(), attendanceData, new Map(), new Map());
        for (const course of result.courses) {
          for (const row of course.attendance) {
            assert.ok(row.week.length > 0, 'week must be non-empty');
            assert.ok(row.lesson.length > 0, 'lesson must be non-empty');
            assert.ok(row.classDate.length > 0, 'classDate must be non-empty');
            assert.ok(row.lectureType.length > 0, 'lectureType must be non-empty');
            assert.ok(row.status.length > 0, 'status must be non-empty');
          }
        }
      }
    )
  );
});

test('12.4: weeklyModules and attendance always arrays', () => {
  fc.assert(
    fc.property(
      fc.array(
        fc.record({
          courseId: fc.integer({ min: 1 }),
          courseName: fc.string({ minLength: 1 }),
          courseCode: fc.string({ minLength: 1 }),
          courseUrl: fc.string({ minLength: 1 }),
          professor: fc.oneof(fc.constant(null), fc.string({ minLength: 1 })),
          term: fc.oneof(fc.constant(null), fc.string({ minLength: 1 })),
        })
      ),
      (courses: Course[]) => {
        const result = normalize(courses, new Map(), new Map(), new Map(), new Map());
        for (const course of result.courses) {
          assert.ok(Array.isArray(course.weeklyModules), 'weeklyModules must be array');
          assert.ok(Array.isArray(course.attendance), 'attendance must be array');
        }
      }
    )
  );
});