import { describe, it } from 'node:test';
import assert from 'node:assert';
import { parseCanvasAPIResponse } from '../src/api';
import { normalize } from '../src/normalizer';
import { loadCredentials } from '../src/config';
import type { Course, WeeklyModule, AttendanceRow } from '../src/types';

describe('11.1 parseCanvasAPIResponse', () => {
  it('strips while(1); prefix and parses correctly', () => {
    const raw = 'while(1);[{"id":1,"name":"Test","course_code":"TC101"}]';
    const result = parseCanvasAPIResponse(raw);
    assert.deepStrictEqual(result, [{ id: 1, name: 'Test', course_code: 'TC101' }]);
  });

  it('parses directly without prefix', () => {
    const raw = '[{"id":2,"name":"Course","course_code":"C202"}]';
    const result = parseCanvasAPIResponse(raw);
    assert.deepStrictEqual(result, [{ id: 2, name: 'Course', course_code: 'C202' }]);
  });

  it('throws on invalid JSON after stripping', () => {
    const raw = 'while(1);not json';
    assert.throws(() => parseCanvasAPIResponse(raw), SyntaxError);
  });
});

describe('11.2 normalize', () => {
  it('empty courses returns empty array', () => {
    const result = normalize([], new Map(), new Map());
    assert.strictEqual(result.courses.length, 0);
    assert.ok(result.crawledAt);
  });

  it('course with no map entries has empty weeklyModules and attendance', () => {
    const courses: Course[] = [{
      courseId: 1,
      courseName: 'Test',
      courseCode: 'TC101',
      courseUrl: 'https://example.com/1',
      professor: null,
      term: null,
    }];
    const result = normalize(courses, new Map(), new Map());
    assert.strictEqual(result.courses[0].weeklyModules.length, 0);
    assert.strictEqual(result.courses[0].attendance.length, 0);
  });

  it('course with data populates weeklyModules and attendance', () => {
    const courses: Course[] = [{
      courseId: 1,
      courseName: 'Test',
      courseCode: 'TC101',
      courseUrl: 'https://example.com/1',
      professor: 'Prof',
      term: 'Spring',
    }];
    const weekly: WeeklyModule[] = [{ week: '1주차', items: [] }];
    const attendance: AttendanceRow[] = [{ week: '1', lesson: '1', classDate: '2024-01-01', lectureType: ' lecture', status: '출석' }];
    const weeklyMap = new Map([[1, weekly]]);
    const attendanceMap = new Map([[1, attendance]]);

    const result = normalize(courses, weeklyMap, attendanceMap);
    assert.strictEqual(result.courses[0].weeklyModules.length, 1);
    assert.strictEqual(result.courses[0].attendance.length, 1);
  });

  it('result.courses.length equals input courses.length', () => {
    const courses: Course[] = [
      { courseId: 1, courseName: 'A', courseCode: 'A1', courseUrl: 'url1', professor: null, term: null },
      { courseId: 2, courseName: 'B', courseCode: 'B1', courseUrl: 'url2', professor: null, term: null },
    ];
    const result = normalize(courses, new Map(), new Map());
    assert.strictEqual(result.courses.length, 2);
  });
});

describe('11.3 loadCredentials', () => {
  it('throws when HYU_ID is missing', () => {
    const origId = process.env.HYU_ID;
    const origPw = process.env.HYU_PASSWORD;
    try {
      delete process.env.HYU_ID;
      delete process.env.HYU_PASSWORD;
      assert.throws(() => loadCredentials(), /HYU_ID/);
    } finally {
      if (origId === undefined) delete process.env.HYU_ID; else process.env.HYU_ID = origId;
      if (origPw === undefined) delete process.env.HYU_PASSWORD; else process.env.HYU_PASSWORD = origPw;
    }
  });

  it('throws when HYU_PASSWORD is missing', () => {
    const origId = process.env.HYU_ID;
    const origPw = process.env.HYU_PASSWORD;
    try {
      process.env.HYU_ID = 'testuser';
      delete process.env.HYU_PASSWORD;
      assert.throws(() => loadCredentials(), /HYU_PASSWORD/);
    } finally {
      if (origId === undefined) delete process.env.HYU_ID; else process.env.HYU_ID = origId;
      if (origPw === undefined) delete process.env.HYU_PASSWORD; else process.env.HYU_PASSWORD = origPw;
    }
  });

  it('returns Credentials when both present', () => {
    const origId = process.env.HYU_ID;
    const origPw = process.env.HYU_PASSWORD;
    try {
      process.env.HYU_ID = 'user123';
      process.env.HYU_PASSWORD = 'pass123';
      const result = loadCredentials();
      assert.strictEqual(result.hyuId, 'user123');
      assert.strictEqual(result.hyuPassword, 'pass123');
    } finally {
      if (origId === undefined) delete process.env.HYU_ID; else process.env.HYU_ID = origId;
      if (origPw === undefined) delete process.env.HYU_PASSWORD; else process.env.HYU_PASSWORD = origPw;
    }
  });
});

describe('11.4 error message sanitization', () => {
  it('error message does not contain actual credential value', () => {
    const origId = process.env.HYU_ID;
    const origPw = process.env.HYU_PASSWORD;
    const secretId = 'secret123';
    try {
      process.env.HYU_ID = secretId;
      delete process.env.HYU_PASSWORD;
      try {
        loadCredentials();
        assert.fail('should have thrown');
      } catch (e) {
        const err = e as Error;
        assert.ok(!err.message.includes(secretId), 'Error should not contain secret ID');
      }
    } finally {
      if (origId === undefined) delete process.env.HYU_ID; else process.env.HYU_ID = origId;
      if (origPw === undefined) delete process.env.HYU_PASSWORD; else process.env.HYU_PASSWORD = origPw;
    }
  });
});