import fullData from '../data/full-data.json';
import supplementalPages from '../data/supplemental-pages.json';
import { blogPosts, blogPageCount, blogPageUrl, POSTS_PER_PAGE } from '../lib/blog.js';
import redirects from '../data/service-redirects.json';
import { canonicalUrl, normalizePath } from '../lib/seo.js';
import { BILBAO_URGENT_ALTERNATE, BILBAO_URGENT_PATH } from '../lib/bilbao-urgent.js';
import { latestContentDate, SERVICE_REVIEW_DATE } from '../lib/page-dates.js';
import { cityService } from '../lib/city-services.js';
import reviewedServices from '../data/services-bilbao.json';
import localGuides from '../data/service-local-content.json';

export const prerender = true;
const escapeXml = (value) => value.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&apos;');

export function GET() {
  const entries = new Map();
  const add = (path, lastmod) => {
    if (normalizePath(path) === BILBAO_URGENT_ALTERNATE || Object.hasOwn(redirects, normalizePath(path))) return;
    const url = canonicalUrl(path);
    entries.set(url, latestContentDate(entries.get(url), lastmod));
  };
  for (const page of [...fullData.pages, ...supplementalPages]) {
    const path = normalizePath(page.path);
    const city = cityService(path);
    const reviewDate = city?.review?.date || ((city || reviewedServices[path] || localGuides[path] || path === '/servicios/') ? SERVICE_REVIEW_DATE : undefined);
    // Use recorded publication/review dates, never the build or deployment date.
    add(path, latestContentDate(page.date, page.modified, reviewDate,
      path === '/' ? '2026-11-13' : path === BILBAO_URGENT_PATH ? '2026-11-12' : undefined));
  }
  for (let page = 1; page <= blogPageCount; page++) {
    const posts = blogPosts.slice((page - 1) * POSTS_PER_PAGE, page * POSTS_PER_PAGE);
    add(blogPageUrl(page), latestContentDate(...posts.flatMap(({ date, modified }) => [date, modified])));
  }
  const xml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${[...entries].map(([url, lastmod]) => `  <url><loc>${escapeXml(url)}</loc>${lastmod ? `<lastmod>${lastmod}</lastmod>` : ''}</url>`).join('\n')}\n</urlset>\n`;
  return new Response(xml, { headers: { 'Content-Type': 'application/xml; charset=utf-8' } });
}
