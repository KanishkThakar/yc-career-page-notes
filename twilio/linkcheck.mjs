// linkcheck.mjs: fail the docs build if a page links to a /docs path that 404s.
// usage: node linkcheck.mjs <page-url> [<page-url> ...]
export function docsLinks(html, base) {
  const out = new Set();
  for (const m of html.matchAll(/<a\b[^>]*\bhref="([^"#]+)/g)) {
    const u = new URL(m[1].replace(/&amp;/g, '&'), base);
    if (u.pathname.startsWith('/docs')) out.add(u.origin + u.pathname);
  }
  return [...out];
}
export async function check(pages, fetchImpl = fetch) {
  const linkedFrom = new Map();
  for (const p of pages) {
    const html = await (await fetchImpl(p)).text();
    for (const l of docsLinks(html, p)) linkedFrom.set(l, [...(linkedFrom.get(l) || []), p]);
  }
  const broken = [];
  for (const [l, from] of linkedFrom) {
    const r = await fetchImpl(l, { method: 'HEAD' });
    if (r.status === 404 || r.status === 410) broken.push({ link: l, status: r.status, from });
  }
  return { links: linkedFrom.size, broken };
}
if (import.meta.url === `file://${process.argv[1]}`) {
  const { links, broken } = await check(process.argv.slice(2));
  for (const b of broken) console.log(b.status, b.link, '\n    linked from', b.from.join('\n                '));
  console.log(`links ${links}, broken ${broken.length}`);
  process.exit(broken.length ? 1 : 0);
}
