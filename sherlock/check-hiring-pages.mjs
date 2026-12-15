// check-hiring-pages.mjs: every page linked from /careers must be in the sitemap,
// role pages must carry JobPosting JSON-LD, and every page needs og:title + og:url.
// Usage: node check-hiring-pages.mjs https://sherlockforwork.com
const base = (process.argv[2] || 'https://sherlockforwork.com').replace(/\/$/, '');
const get = async (u) => (await fetch(u, { redirect: 'follow' })).text();

const sitemap = await get(base + '/sitemap.xml');
const inSitemap = new Set([...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1].replace(/\/$/, '')));
const careers = await get(base + '/careers');
const paths = [...new Set([...careers.matchAll(/href="(\/(?:careers|fellowship)(?:\/[a-z0-9-]+)?)"/g)].map((m) => m[1]))];
paths.unshift('/careers');

let ok = 0, bad = 0;
for (const p of [...new Set(paths)]) {
  const url = base + p;
  const html = await get(url);
  const problems = [];
  if (!inSitemap.has(url)) problems.push('not in sitemap');
  if (!/property="og:title"/.test(html)) problems.push('no og:title');
  if (!/property="og:url"/.test(html)) problems.push('no og:url');
  const isRole = /^\/careers\/(?!general$)[^/]+$/.test(p);
  if (isRole) {
    const blocks = [...html.matchAll(/<script[^>]*application\/ld\+json[^>]*>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
    const job = blocks.map((b) => { try { return JSON.parse(b); } catch { return null; } }).find((j) => j && j['@type'] === 'JobPosting');
    if (!job) problems.push('no JobPosting JSON-LD');
  }
  if (problems.length) { bad++; console.log(`FAIL ${p}  (${problems.join(', ')})`); }
  else { ok++; console.log(`ok   ${p}`); }
}
console.log(`sitemap urls ${inSitemap.size} · hiring pages ${ok + bad}: ok ${ok}, fail ${bad}`);
process.exitCode = bad ? 1 : 0;
