// sitemap-check.mjs: fail the publish if the sitemap lists a URL that is not a
// public 200 page with a self-referencing canonical.
// usage: node sitemap-check.mjs https://www.peardeck.com/sitemap.xml
export function locs(xml) {
  return [...xml.matchAll(/<loc>\s*([^<\s]+)\s*<\/loc>/g)].map(m => m[1]);
}
export function canonicalOf(html) {
  const tag = html.match(/<link\b[^>]*\brel=["']canonical["'][^>]*>/i);
  if (!tag) return null;
  const href = tag[0].match(/\bhref=["']([^"']+)["']/i);
  return href ? href[1] : null;
}
const norm = u => u.replace(/\/+$/, '');
export function judge(url, status, html) {
  const problems = [];
  if (status !== 200) problems.push(`status ${status}`);
  else {
    const c = canonicalOf(html);
    if (!c) problems.push('no canonical');
    else if (norm(c) !== norm(url)) problems.push(`canonical points to ${c}`);
  }
  return problems;
}
export async function check(sitemapUrl, fetchImpl = fetch, limit = 4) {
  const xml = await (await fetchImpl(sitemapUrl)).text();
  const urls = locs(xml);
  const report = [];
  let i = 0;
  async function worker() {
    while (i < urls.length) {
      const url = urls[i++];
      const res = await fetchImpl(url, { redirect: 'manual' });
      const html = res.status === 200 ? await res.text() : '';
      const problems = judge(url, res.status, html);
      if (problems.length) report.push({ url, problems });
    }
  }
  await Promise.all(Array.from({ length: limit }, worker));
  return { checked: urls.length, bad: report };
}
if (import.meta.url === `file://${process.argv[1]}`) {
  const { checked, bad } = await check(process.argv[2]);
  for (const b of bad) console.log(b.problems.join('; ').padEnd(28), b.url);
  console.log(`checked ${checked}, problems ${bad.length}`);
  process.exit(bad.length ? 1 : 0);
}
