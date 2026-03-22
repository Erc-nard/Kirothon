import { describe, it, beforeEach, afterEach } from 'node:test';
import assert from 'node:assert';
import { parseCanvasAPIResponse } from '../api.js';
import { normalize } from '../normalizer.js';
import { loadCredentials } from '../config.js';
import type { Course, WeeklyModule, AttendanceRow } from '../types.js';

describe('parseCanvasAPIResponse', () => {
  it('should strip while(1); prefix and parse JSON', () => {
    const result = parseCanvasAPIResponse('while(1);[1,2,3]');
    assert.deepStrictEqual(result, [1, 2, 3]);
  });

  it('should parse JSON without prefix', () => {
    const result = parseCanvasAPIResponse('[1,2,3]');
    assert.deepStrictEqual(result, [1, 2, 3]);
  });

  it('should handle course data with prefix', () => {
    const raw = 'while(1);[{"id":1,"name":"Test","course_code":"TC101"}]';
    const result = parseCanvasAPIResponse(raw);
    assert.strictEqual(result[0].id, 1);
    assert.strictEqual(result[0].name, 'Test');
  });
});

describe('normalize', () => {
  it('should return empty courses array when input is empty', () => {
    const result = normalize([], new Map(), new Map(), new Map(), new Map());
    assert.deepStrictEqual(result.courses, []);
  });

  it('should default to empty arrays for missing map entries', () => {
    const courses: Course[] = [
      {
        courseId: 1,
        courseName: 'Test',
        courseCode: 'TC101',
        courseUrl: 'https://example.com/1',
        professor: 'Prof',
        term: 'Spring',
      },
    ];
    const weeklyData = new Map<number, WeeklyModule[]>();
    const attendanceData = new Map<number, AttendanceRow[]>();

    const result = normalize(courses, weeklyData, attendanceData, new Map(), new Map());

    assert.strictEqual(result.courses.length, 1);
    assert.deepStrictEqual(result.courses[0].weeklyModules, []);
    assert.deepStrictEqual(result.courses[0].attendance, []);
  });

  it('should include weekly and attendance data when present', () => {
    const courses: Course[] = [
      {
        courseId: 1,
        courseName: 'Test',
        courseCode: 'TC101',
        courseUrl: 'https://example.com/1',
        professor: 'Prof',
        term: 'Spring',
      },
    ];
    const weeklyData = new Map<number, WeeklyModule[]>([
      [1, [{ week: '1주차', items: [{ title: 'Intro', completed: true, deadline: null }] }]],
    ]);
    const attendanceData = new Map<number, AttendanceRow[]>([
      [1, [{ week: '1', lesson: '1', classDate: '2024-03-01', lectureType: 'Lecture', status: '출석' }]],
    ]);

    const result = normalize(courses, weeklyData, attendanceData, new Map(), new Map());

    assert.strictEqual(result.courses[0].weeklyModules.length, 1);
    assert.strictEqual(result.courses[0].weeklyModules[0].week, '1주차');
    assert.strictEqual(result.courses[0].attendance.length, 1);
    assert.strictEqual(result.courses[0].attendance[0].status, '출석');
  });

  it('should produce valid ISO 8601 crawledAt timestamp', () => {
    const result = normalize([], new Map(), new Map(), new Map(), new Map());
    const isoRegex = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}.\d{3}Z$/;
    assert.match(result.crawledAt, isoRegex);
  });
});

describe('loadCredentials', () => {
  const originalEnv = process.env;

  beforeEach(() => {
    process.env = { ...originalEnv };
  });

  afterEach(() => {
    process.env = originalEnv;
  });

  it('should throw when HYU_ID is missing', () => {
    delete process.env.HYU_ID;
    delete process.env.HYU_PASSWORD;

    assert.throws(() => loadCredentials(), /Missing or empty HYU_ID/);
  });

  it('should throw when HYU_ID is empty', () => {
    process.env.HYU_ID = '';
    process.env.HYU_PASSWORD = 'password';

    assert.throws(() => loadCredentials(), /Missing or empty HYU_ID/);
  });

  it('should throw when HYU_PASSWORD is missing', () => {
    process.env.HYU_ID = 'user123';
    delete process.env.HYU_PASSWORD;

    assert.throws(() => loadCredentials(), /Missing or empty HYU_PASSWORD/);
  });

  it('should throw when HYU_PASSWORD is empty', () => {
    process.env.HYU_ID = 'user123';
    process.env.HYU_PASSWORD = '';

    assert.throws(() => loadCredentials(), /Missing or empty HYU_PASSWORD/);
  });

  it('should return credentials when valid', () => {
    process.env.HYU_ID = 'user123';
    process.env.HYU_PASSWORD = 'pass123';

    const creds = loadCredentials();
    assert.strictEqual(creds.hyuId, 'user123');
    assert.strictEqual(creds.hyuPassword, 'pass123');
  });
});

describe('error message sanitization', () => {
  const originalEnv = process.env;

  beforeEach(() => {
    process.env = { ...originalEnv };
  });

  afterEach(() => {
    process.env = originalEnv;
  });

  it('should not leak HYU_ID in error message', () => {
    process.env.HYU_ID = 'secret_user_123';
    process.env.HYU_PASSWORD = '';

    try {
      loadCredentials();
      assert.fail('should have thrown');
    } catch (e) {
      const errMsg = (e as Error).message;
      assert.ok(!errMsg.includes('secret_user_123'), 'Error should not contain HYU_ID value');
    }
  });

  it('should not leak HYU_PASSWORD in error message', () => {
    process.env.HYU_ID = '';
    process.env.HYU_PASSWORD = 'secret_password_456';

    try {
      loadCredentials();
      assert.fail('should have thrown');
    } catch (e) {
      const errMsg = (e as Error).message;
      assert.ok(!errMsg.includes('secret_password_456'), 'Error should not contain HYU_PASSWORD value');
    }
  });
});