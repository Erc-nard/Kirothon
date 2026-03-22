import { Page } from 'playwright';
import { AttendanceRow } from '../types';

const LMS_BASE_URL = 'https://hyon.hanyang.ac.kr';
const IFRAME_TIMEOUT = 10000;

export async function parseAttendance(
  page: Page,
  courseId: number
): Promise<AttendanceRow[]> {
  try {
    const url = `${LMS_BASE_URL}/courses/${courseId}/external_tools/138`;
    await page.goto(url, { waitUntil: 'domcontentloaded' });

    const iframe = await page.waitForSelector(
      'iframe[name="tool_content"]',
      { timeout: IFRAME_TIMEOUT }
    );
    if (!iframe) return [];

    const frame = await iframe.contentFrame();
    if (!frame) return [];

    const rows = await frame.$$('table tr');
    if (rows.length <= 1) return [];

    const attendance: AttendanceRow[] = [];

    for (let i = 1; i < rows.length; i++) {
      const cells = await rows[i].$$('td');
      if (cells.length < 5) continue;

      const week = (await cells[0].textContent())?.trim() ?? '';
      const lesson = (await cells[1].textContent())?.trim() ?? '';
      const classDate = (await cells[2].textContent())?.trim() ?? '';
      const lectureType = (await cells[3].textContent())?.trim() ?? '';
      const status = (await cells[4].textContent())?.trim() ?? '';

      if (week || lesson || classDate || lectureType || status) {
        attendance.push({ week, lesson, classDate, lectureType, status });
      }
    }

    return attendance;
  } catch {
    return [];
  }
}