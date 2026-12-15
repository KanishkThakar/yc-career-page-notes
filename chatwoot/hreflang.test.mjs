import assert from 'node:assert/strict';
import { hreflangLinks } from './hreflang.mjs';
const url = a => `https://www.chatwoot.com/hc/user-guide/articles/${a.id}`;
// fixture shaped like the live help center: one article per locale, separate IDs
const A = [
  { id: '1765223602-how-ai-credits-work-in-captain', locale: 'en', group: 'g1', published: true },
  { id: '1785465884-x', locale: 'fr', group: 'g1', published: true },
  { id: '1777049501-y', locale: 'pt_BR', group: 'g1', published: true },
  { id: '1784681456-z', locale: 'de', group: 'g1', published: false },
  { id: '1700000000-solo', locale: 'es', group: 'g2', published: true },
  { id: '1700000001-nogroup', locale: 'en', group: null, published: true },
];
let n = 0; const t = (name, f) => { f(); n++; console.log('pass ', name); };
const en = hreflangLinks(A[0], A, url);
t('one link per published sibling + x-default', () => assert.equal(en.length, 4));
t('self-reference included', () => assert.ok(en.some(l => l.href === url(A[0]) && l.hreflang === 'en')));
t('pt_BR becomes pt-BR', () => assert.ok(en.some(l => l.hreflang === 'pt-BR')));
t('unpublished translation left out', () => assert.ok(!en.some(l => l.hreflang === 'de')));
t('x-default points at English', () => assert.equal(en.find(l => l.hreflang === 'x-default').href, url(A[0])));
t('same set from the French page', () => assert.deepEqual(hreflangLinks(A[1], A, url), en));
t('untranslated article: nothing emitted', () => assert.deepEqual(hreflangLinks(A[4], A, url), []));
t('no group: nothing emitted', () => assert.deepEqual(hreflangLinks(A[5], A, url), []));
console.log(`pass ${n}, fail 0`);
