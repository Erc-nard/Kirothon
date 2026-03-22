import { chromium, Browser, Page } from 'playwright';
import { Credentials, AuthResult } from './types';

const LMS_BASE_URL = 'https://hyon.hanyang.ac.kr';

export async function login(credentials: Credentials): Promise<AuthResult> {
  let browser: Browser | null = null;

  try {
    browser = await chromium.launch({ headless: true });
    const context = await browser.newContext();
    const page = await context.newPage();

    // Navigate to login page
    await page.goto(`${LMS_BASE_URL}/login`);

    // Wait for OAuth redirect and form to appear
    await page.waitForLoadState('networkidle');

    // Fill credentials
    // Note: Field selectors may need adjustment based on actual OAuth provider form
    const idField = page.locator('input[name="username"], input[name="id"], input[type="text"]').first();
    const pwField = page.locator('input[name="password"], input[type="password"]').first();

    await idField.fill(credentials.hyuId);
    await pwField.fill(credentials.hyuPassword);

    // Submit form
    const submitBtn = page.locator('button[type="submit"], input[type="submit"]').first();
    await submitBtn.click();

    // Wait for navigation after login
    await page.waitForLoadState('networkidle');

    // Check for login success: URL must be under LMS_BASE_URL and dashboard element must be visible.
    // Using dashboard element as the authoritative gate to avoid false-positives on SSO intermediary pages.
    const currentUrl = page.url();
    const urlCheck = currentUrl.startsWith(LMS_BASE_URL) &&
      !currentUrl.includes('/login') &&
      !currentUrl.includes('/oauth') &&
      !currentUrl.includes('/sso') &&
      !currentUrl.includes('/saml') &&
      !currentUrl.includes('/callback') &&
      !currentUrl.includes('/auth');

    const dashboardElement = page.locator('#dashboard, .ic-Dashboard, [data-component="Dashboard"], #content').first();
    const hasDashboard = await dashboardElement.isVisible().catch(() => false);

    if (urlCheck && hasDashboard) {
      return { success: true, page };
    }

    // Check for error indicators on page
    const errorElement = page.locator('.error, .alert, [role="alert"]').first();
    const hasError = await errorElement.isVisible().catch(() => false);

    if (hasError) {
      await browser.close();
      return { success: false, error: 'Login failed: authentication rejected' };
    }

    await browser.close();
    return { success: false, error: 'Login failed: authentication rejected' };

  } catch (e) {
    if (browser) await browser.close();
    return { success: false, error: 'Login failed: authentication rejected' };
  }
  // Note: Browser cleanup is caller's responsibility
}