// After the CMS template fix: every /videos/ page needs its own title, a description and one h1.
async function main() {
  const xml = await (await fetch('https://www.assetintel.co/sitemap.xml')).text();
  const urls = [...xml.matchAll(/<loc>([^<]+\/videos\/[^<]+)<\/loc>/g)].map((m) => m[1]);
  const titles = new Set(); let desc = 0, h1 = 0;
  for (const u of urls) {
    const h = await (await fetch(u)).text();
    titles.add((h.match(/<title>([^<]*)<\/title>/) || [])[1]);
    if (/<meta[^>]*content="[^"]+"[^>]*name="description"|<meta[^>]*name="description"[^>]*content="[^"]+"/.test(h)) desc++;
    if ((h.match(/<h1[\s>]/g) || []).length === 1) h1++;
  }
  const ok = titles.size === urls.length && desc === urls.length && h1 === urls.length;
  console.log(`videos ${urls.length}: unique titles ${titles.size}, with description ${desc}, with one h1 ${h1} -> ${ok ? 'PASS' : 'FAIL'}`);
  process.exit(ok ? 0 : 1);
}
main();
