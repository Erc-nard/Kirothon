import type { Page } from 'playwright';
import type { AttendanceRow } from '../types';
import { LMS_BASE_URL } from '../auth';

export async function parseAttendance(
  page: Page,
  courseId: number
): Promise<AttendanceRow[]> {
  try {
    const url = `${LMS_BASE_URL}/courses/${courseId}/external_tools/138`;
    await page.goto(url, { waitUntil: 'domcontentloaded' });

    const frame = await page.waitForSelector(
      'iframe[name="tool_content"]',
      { timeout: 10000 }
    );
    if (!frame) return [];

    const frameContent = await frame.contentFrame();
    if (!frameContent) return [];

    const rows = await frameContent.locator('table tbody tr').all();
    if (rows.length === 0) return [];

    const results: AttendanceRow[] = [];

    for (const row of rows) {
      // Skip header rows that contain th elements
      const hasTh = await row.locator('th').count();
      if (hasTh > 0) continue;

      const cells = await row.locator('td').allTextContents();
      if (cells.length < 5) continue;

      const week = cells[0]?.trim() ?? '';
      const lesson = cells[1]?.trim() ?? '';
      const classDate = cells[2]?.trim() ?? '';
      const lectureType = cells[3]?.trim() ?? '';
      const status = cells[4]?.trim() ?? '';

      // Validate non-empty fields per property attendance_row_validity
      if (!week || !lesson || !classDate || !lectureType || !status) {
        continue;
      }

      results.push({ week, lesson, classDate, lectureType, status });
    }

    return results;
  } catch {
    return [];
  }
}