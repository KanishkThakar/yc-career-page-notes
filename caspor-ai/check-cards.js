// Every "Explore" card on a product hub must land on a live page. Run in CI after deploy.
const HUBS = ['https://caspor.ai/marketing/seo', 'https://caspor.ai/marketing/social-media'];
async function main() {
  let ok = 0, bad = [];
  for (const hub of HUBS) {
    const html = await (await fetch(hub)).text();
    const prefix = new URL(hub).pathname + '/';
    const links = [...new Set([...html.matchAll(/href="([^"#?]+)"/g)].map((m) => m[1]).filter((h) => h.startsWith(prefix)))];
    for (const l of links) {
      const r = await fetch(new URL(l, hub), { redirect: 'follow' });
      if (r.status === 200) ok++; else bad.push(`${r.status} ${l}  (from ${new URL(hub).pathname})`);
    }
  }
  console.log(`cards ${ok + bad.length}: ok ${ok}, broken ${bad.length}`);
  bad.forEach((b) => console.log('  ' + b));
  process.exit(bad.length ? 1 : 0);
}
main();
