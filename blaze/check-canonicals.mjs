// Usage: node check-canonicals.mjs https://blaze.money/sitemap.xml   (Node 18+, no deps)
export function verdict(url, html) {
  const norm = (u) => (u || '').replace(/\/+$/, '');
  const canon = (html.match(/<link[^>]+rel="canonical"[^>]+href="([^"]*)"/i) || [])[1];
  const og = (html.match(/<meta[^>]+property="og:url"[^>]+content="([^"]*)"/i) || [])[1];
  if (!canon) return { url, ok: false, why: 'no canonical' };
  if (norm(canon) !== norm(url)) return { url, ok: false, why: `canonical -> ${canon}` };
  if (og && norm(og) !== norm(url)) return { url, ok: false, why: `og:url -> ${og}` };
  return { url, ok: true };
}
if (import.meta.url === `file://${process.argv[1]}`) {
  const sm = await (await fetch(process.argv[2])).text();
  const urls = [...sm.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);
  const out = [];
  for (let i = 0; i < urls.length; i += 4)
    out.push(...await Promise.all(urls.slice(i, i + 4).map(async (u) => verdict(u, await (await fetch(u)).text()))));
  const bad = out.filter((r) => !r.ok);
  bad.forEach((r) => console.log('FAIL', r.url, r.why));
  console.log(`${urls.length} sitemap URLs, ${urls.length - bad.length} pass, ${bad.length} fail`);
  process.exit(bad.length ? 1 : 0);
}
