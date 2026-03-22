import { Page } from 'playwright';
import { LMS_BASE_URL } from '../auth';

export async function parseLectureTime(
  page: Page,
  courseId: number
): Promise<string | null> {
  if (process.env.ENABLE_LECTURE_TIME !== 'true') {
    return null;
  }

  try {
    const url = `${LMS_BASE_URL}/courses/${courseId}/assignments/syllabus`;
    await page.goto(url, { timeout: 10000 });

    const iframe = page.frameLocator('iframe[name="tool_content"]');
    const content = iframe.locator('body').first();
    const text = await content.textContent();

    if (!text || text.trim() === '') {
      return null;
    }

    return text.trim();
  } catch {
    return null;
  }
}