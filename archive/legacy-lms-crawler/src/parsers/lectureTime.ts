import { Page } from 'playwright';

const LMS_BASE_URL = 'https://hyon.hanyang.ac.kr';

export async function parseLectureTime(
  page: Page,
  courseId: number
): Promise<string | null> {
  if (process.env.ENABLE_LECTURE_TIME !== 'true') {
    return null;
  }

  try {
    const url = `${LMS_BASE_URL}/courses/${courseId}/assignments/syllabus`;
    await page.goto(url, { waitUntil: 'domcontentloaded' });

    // Try to find lecture time in page content
    const content = await page.content();
    const patterns = ['강의시간', 'lecture time', '강의 시간', '수업 시간'];

    for (const pattern of patterns) {
      const idx = content.toLowerCase().indexOf(pattern.toLowerCase());
      if (idx !== -1) {
        // Extract text around the pattern
        const start = Math.max(0, idx - 50);
        const end = Math.min(content.length, idx + 200);
        const snippet = content.slice(start, end);
        // Return the snippet containing the pattern
        return snippet.trim();
      }
    }

    // Try iframe if exists
    try {
      const iframe = await page.$('iframe[name="tool_content"]');
      if (iframe) {
        const frame = await iframe.contentFrame();
        if (frame) {
          const frameContent = await frame.content();
          for (const pattern of patterns) {
            const idx = frameContent.toLowerCase().indexOf(pattern.toLowerCase());
            if (idx !== -1) {
              const start = Math.max(0, idx - 50);
              const end = Math.min(frameContent.length, idx + 200);
              return frameContent.slice(start, end).trim();
            }
          }
        }
      }
    } catch {
      // Cross-origin or other iframe error - return null
      return null;
    }

    return null;
  } catch {
    return null;
  }
}