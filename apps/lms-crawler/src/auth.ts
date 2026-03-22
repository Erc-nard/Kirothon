import { chromium, Browser, Page } from 'playwright';
import { Credentials, AuthResult } from './types';

export const LMS_BASE_URL = 'https://learning.hanyang.ac.kr';

export async function login(credentials: Credentials): Promise<AuthResult> {
  let browser: Browser | null = null;

  try {
    browser = await chromium.launch({ headless: true });
    const context = await browser.newContext();
    const page = await context.newPage();

    // Navigate to LMS — redirects to OAuth login page
    await page.goto(LMS_BASE_URL);
    await page.waitForSelector('#uid', { timeout: 15000 });

    await page.fill('#uid', credentials.hyuId);
    await page.fill('#upw', credentials.hyuPassword);

    await Promise.all([
      page.waitForNavigation({ timeout: 20000 }),
      page.keyboard.press('Enter'),
    ]);

    await page.waitForLoadState('networkidle', { timeout: 20000 });

    const url = page.url();
    if (url.includes('learning.hanyang.ac.kr') && !url.includes('api.hanyang.ac.kr')) {
      return { success: true, page };
    }

    await browser.close();
    return { success: false, error: 'Login failed: unable to authenticate' };
  } catch (err) {
    if (browser) await browser.close();
    let message = err instanceof Error ? err.message : 'Unknown error';
    const escapedId = credentials.hyuId.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const escapedPw = credentials.hyuPassword.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    message = message.replace(new RegExp(escapedId, 'g'), '[REDACTED]');
    message = message.replace(new RegExp(escapedPw, 'g'), '[REDACTED]');
    return { success: false, error: `Login failed: ${message}` };
  }
}
