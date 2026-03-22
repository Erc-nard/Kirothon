import { Page } from 'playwright';
import { WeeklyModule, LearningItem } from '../types';
import { LMS_BASE_URL } from '../auth';

export async function parseWeeklyModules(
  page: Page,
  courseId: number
): Promise<WeeklyModule[]> {
  const url = `${LMS_BASE_URL}/courses/${courseId}/external_tools/140`;

  try {
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 15000 });
  } catch {
    return [];
  }

  let iframeEl;
  try {
    iframeEl = await page.waitForSelector('iframe[name="tool_content"]', {
      timeout: 10000,
    });
  } catch {
    return [];
  }

  if (!iframeEl) return [];

  const frame = await iframeEl.contentFrame();
  if (!frame) return [];

  await frame.waitForLoadState('networkidle').catch(() => {});

  try {
    await frame.waitForSelector('.xnmb-module-list', { timeout: 10000 });
  } catch {
    return [];
  }

  const moduleList = await frame.$('.xnmb-module-list');
  if (!moduleList) return [];

  const weekBlocks = await moduleList.$$(':scope > *');
  const modules: WeeklyModule[] = [];

  for (const block of weekBlocks) {
    const className = await block.getAttribute('class');
    if (className && className.trim()) continue;

    const weekEl = await block.$('.xnmb-module-title');
    const week = weekEl ? ((await weekEl.textContent())?.trim() ?? '') : '';
    if (!week) continue;

    const itemWrappers = await block.$$('.xnmb-module_item-outer-wrapper');
    const items: LearningItem[] = [];

    for (const wrapper of itemWrappers) {
      const titleEl = await wrapper.$('.xnmb-module_item-left-title');
      const title = titleEl ? ((await titleEl.textContent())?.trim() ?? '') : '';
      if (!title) continue;

      const completedEl = await wrapper.$('.xnmb-module_item-completed');
      const completed = completedEl !== null;

      const deadlineEl = await wrapper.$('.xncb-component-sub-d_day');
      let deadline: string | null = null;
      if (deadlineEl) {
        const deadlineText = (await deadlineEl.textContent())?.trim() ?? '';
        deadline = deadlineText || null;
      }

      items.push({ title, completed, deadline });
    }

    modules.push({ week, items });
  }

  return modules;
}