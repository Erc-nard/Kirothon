// HY-ON LMS Course Crawler Entry Point
import { crawl } from './crawler';

crawl()
  .then((result) => {
    console.log(JSON.stringify(result, null, 2));
  })
  .catch((error) => {
    console.error('Crawl failed:', error);
    process.exit(1);
  });