// check-weight.mjs: HTML budget and real 404s for growith.io.
// Fails if a page's HTML is over the budget, if inline state is most of the page,
// or if a made-up URL answers 200.  Usage: node check-weight.mjs [base] [budgetKB]
const base = (process.argv[2] || 'https://www.growith.io').replace(/\/$/, '');
const budget = +(process.argv[3] || 300) * 1000;
const paths = ['/', '/contact-us', '/pricing', '/features/growith-features/online-booking-platform/3908671491251063'];
let ok = 0, bad = 0;
for (const p of paths) {
  const html = await (await fetch(base + p)).text();
  const bytes = Buffer.byteLength(html);
  const state = Math.max(0, ...[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map((m) => Buffer.byteLength(m[1])));
  const share = Math.round((100 * state) / bytes);
  const fails = [];
  if (bytes > budget) fails.push(`html ${(bytes / 1e6).toFixed(2)} MB > ${budget / 1000} KB`);
  if (share > 50) fails.push(`inline state ${share}% of html`);
  fails.length ? (bad++, console.log(`FAIL ${p}  (${fails.join(', ')})`)) : (ok++, console.log(`ok   ${p}  ${(bytes / 1000).toFixed(0)} KB`));
}
const probe = '/no-such-page-' + Date.now();
const r = await fetch(base + probe);
if (r.status === 200) { bad++; console.log(`FAIL ${probe}  (answers 200, want 404)`); } else { ok++; console.log(`ok   ${probe}  ${r.status}`); }
console.log(`checks ${ok + bad}: ok ${ok}, fail ${bad}`);
process.exitCode = bad ? 1 : 0;
