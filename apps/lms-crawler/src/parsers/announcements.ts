import { Page } from 'playwright';
import { LMS_BASE_URL } from '../auth';

export interface Announcement {
  id: number;
  title: string;
  postedAt: string;
  message: string;
}

function parseCanvasAPIResponse(text: string): unknown {
  const jsonStr = text.startsWith('while(1);') ? text.slice(9) : text;
  return JSON.parse(jsonStr);
}

export async function parseAnnouncements(
  page: Page,
  courseId: number
): Promise<Announcement[]> {
  const url = `${LMS_BASE_URL}/api/v1/announcements?context_codes[]=course_${courseId}&per_page=20&include[]=message`;

  try {
    const result = await page.evaluate(async (apiUrl) => {
      const response = await fetch(apiUrl);
      const text = await response.text();
      return text;
    }, url);

    const data = parseCanvasAPIResponse(result);

    if (!Array.isArray(data)) return [];

    return data.map((item: Record<string, unknown>) => ({
      id: Number(item.id) || 0,
      title: String(item.title ?? ''),
      postedAt: String(item.posted_at ?? ''),
      message: String(item.message ?? ''),
    }));
  } catch {
    return [];
  }
}