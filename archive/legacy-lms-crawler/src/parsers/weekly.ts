import { Page } from 'playwright';
import { WeeklyModule, LearningItem } from '../types';

const LMS_BASE_URL = 'https://hyon.hanyang.ac.kr';
const IFRAME_TIMEOUT = 10000;

export async function parseWeeklyModules(
  page: Page,
  courseId: number
): Promise<WeeklyModule[]> {
  try {
    const url = `${LMS_BASE_URL}/courses/${courseId}/external_tools/140`;
    await page.goto(url, { waitUntil: 'domcontentloaded' });

    const iframe = await page.waitForSelector(
      'iframe[name="tool_content"]',
      { timeout: IFRAME_TIMEOUT }
    );
    if (!iframe) return [];

    const frame = await iframe.contentFrame();
    if (!frame) return [];

    await frame.waitForSelector('.xnmb-module-title', { timeout: 5000 }).catch(() => null);
    if (!await frame.$('.xnmb-module-title')) return [];

    const modules = await frame.evaluate(() => {
      const results: Array<{
        week: string;
        items: Array<{ title: string; completed: boolean; deadline: string | null }>;
      }> = [];
      document.querySelectorAll('.xnmb-module').forEach((moduleEl) => {
        const week = moduleEl.querySelector('.xnmb-module-title')?.textContent?.trim() ?? '';
        if (!week) return;
        const items: Array<{ title: string; completed: boolean; deadline: string | null }> = [];
        moduleEl.querySelectorAll('.xnmb-module_item').forEach((itemEl) => {
          const title = itemEl.querySelector('.xnmb-module_item-left-title')?.textContent?.trim() ?? '';
          if (!title) return;
          const completed = itemEl.querySelector('.xnmb-module_item-completed') !== null;
          const deadlineText = (itemEl.querySelector('.xncb-component-sub_d_day, [class*="d_day"]') as HTMLElement | null)?.innerText?.trim() || null;
          items.push({ title, completed, deadline: deadlineText });
        });
        results.push({ week, items });
      });
      return results;
    });
    return modules;
  } catch {
    return [];
  }
}