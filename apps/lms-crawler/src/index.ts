import 'dotenv/config';
import { writeFileSync } from 'fs';
import { crawl } from './crawler.js';

async function main() {
  try {
    const result = await crawl();
    const json = JSON.stringify(result, null, 2);
    console.log(json);
    writeFileSync('result.json', json, 'utf-8');
    console.error('결과가 result.json 에 저장되었습니다.');
    process.exit(0);
  } catch (err) {
    console.error(err instanceof Error ? err.message : 'Unknown error');
    process.exit(1);
  }
}

main();