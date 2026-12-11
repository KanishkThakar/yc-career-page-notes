import test from 'node:test'; import assert from 'node:assert/strict'; import { readFileSync } from 'node:fs';
import { groups, render, AI_BOTS, SITE_DISALLOW } from './robots-groups.mjs';
import { parse, allowed, gaps } from './robots-match.mjs';
const fixed = render(groups); const live = readFileSync(new URL('./live-robots.txt', import.meta.url), 'utf8');
test('live file: AI crawlers can reach localized search and exp pages that * cannot', () => {
  const g = gaps(live); assert.equal(new Set(g.map((x) => x.path)).size, 14); assert.equal(new Set(g.map((x) => x.ua)).size, 17);
  assert.equal(allowed(parse(live), 'GPTBot', '/de-de/search/?q=ci'), true);
});
test('fixed file: no path that * blocks is open to a named crawler', () => assert.deepEqual(gaps(fixed), []));
test('fixed file: every AI crawler is blocked from all 17 site paths', () => {
  const gs = parse(fixed); for (const ua of AI_BOTS) for (const p of SITE_DISALLOW) assert.equal(allowed(gs, ua, p), false, `${ua} ${p}`);
});
test('fixed file: the partner-paper folder stays AI-only', () => {
  const gs = parse(fixed); assert.equal(allowed(gs, 'GPTBot', '/resources/it-revolution/x'), false); assert.equal(allowed(gs, 'Googlebot', '/resources/it-revolution/x'), true);
});
test('fixed file: normal pages stay open to everyone', () => {
  const gs = parse(fixed); for (const ua of ['Googlebot', 'GPTBot', 'ClaudeBot']) assert.equal(allowed(gs, ua, '/blog/'), true);
});
