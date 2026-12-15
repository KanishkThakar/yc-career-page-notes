import { locs, canonicalOf, judge, check } from './sitemap-check.mjs';
let pass = 0, fail = 0;
const t = (name, ok) => { ok ? pass++ : (fail++, console.log('FAIL', name)); };
const page = c => `<html><head>${c ? `<link href="${c}" rel="canonical"/>` : ''}</head></html>`;
t('locs parses', locs('<urlset><url><loc>https://a/x</loc></url><url><loc> https://a/y </loc></url></urlset>').length === 2);
t('canonical either attr order', canonicalOf('<link rel="canonical" href="https://a/x">') === 'https://a/x' && canonicalOf(page('https://a/y')) === 'https://a/y');
t('no canonical is null', canonicalOf('<link rel="stylesheet" href="s.css">') === null);
t('401 flagged', judge('https://a/p', 401, '').join() === 'status 401');
t('301 flagged', judge('https://a/p', 301, '').join() === 'status 301');
t('missing canonical flagged', judge('https://a/p', 200, page()).join() === 'no canonical');
t('self canonical ok', judge('https://a/p', 200, page('https://a/p')).length === 0);
t('trailing slash ok', judge('https://a/p', 200, page('https://a/p/')).length === 0);
t('wrong canonical flagged', judge('https://a/p', 200, page('https://a/')).join().startsWith('canonical points'));
// end to end with a fake site shaped like what was observed on 16 Dec 2026
const site = {
  'https://s/sitemap.xml': [200, '<urlset>' + ['https://s/', 'https://s/pricing', 'https://s/policies-updates/a', 'https://s/policies-updates/b'].map(u => `<url><loc>${u}</loc></url>`).join('') + '</urlset>'],
  'https://s/': [200, page()], 'https://s/pricing': [200, page()],
  'https://s/policies-updates/a': [401, ''], 'https://s/policies-updates/b': [401, ''],
};
const fake = async u => ({ status: site[u][0], text: async () => site[u][1] });
const before = await check('https://s/sitemap.xml', fake);
t('before: 4 checked', before.checked === 4);
t('before: 4 problems', before.bad.length === 4);
t('before: 2 are 401', before.bad.filter(b => b.problems[0] === 'status 401').length === 2);
// after the fix: drafts out of the sitemap, global canonical on
site['https://s/sitemap.xml'][1] = '<urlset><url><loc>https://s/</loc></url><url><loc>https://s/pricing</loc></url></urlset>';
site['https://s/'][1] = page('https://s/'); site['https://s/pricing'][1] = page('https://s/pricing');
const after = await check('https://s/sitemap.xml', fake);
t('after: 2 checked, 0 problems', after.checked === 2 && after.bad.length === 0);
console.log(`pass ${pass}, fail ${fail}`);
process.exit(fail ? 1 : 0);
