import { Page } from 'playwright';
import { LMS_BASE_URL } from '../auth';

export async function parseLectureSchedule(
  page: Page,
  courseId: number
): Promise<string | null> {
  try {
    const syllabusBody = await page.evaluate(async (args: { baseUrl: string; id: number }) => {
      const res = await fetch(`${args.baseUrl}/api/v1/courses/${args.id}?include[]=syllabus_body`);
      const text = await res.text();
      const json = text.startsWith('while(1);') ? text.slice(9) : text;
      const data = JSON.parse(json);
      return data.syllabus_body;
    }, { baseUrl: LMS_BASE_URL, id: courseId });

    if (!syllabusBody) {
      return null;
    }

    const match = /src="([^"]*portal\.hanyang\.ac\.kr[^"]*)"/.exec(syllabusBody);
    if (!match) {
      return null;
    }

    const portalUrl = match[1].replace(/&amp;/g, '&');
    await page.goto(portalUrl, { waitUntil: 'networkidle', timeout: 15000 });

    const bodyText = await page.$eval('body', el => el.innerText);
    const lectureMatch = /강의시간\t(.+)/.exec(bodyText);

    return lectureMatch ? lectureMatch[1].trim() : null;
  } catch {
    return null;
  }
}