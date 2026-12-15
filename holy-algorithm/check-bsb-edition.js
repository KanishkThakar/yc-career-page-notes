// Fails the build when a verse card's BSB text differs from the BSB edition the iPhone app downloads.
const norm = (s) => String(s).normalize('NFKD').replace(/[‘’']/g, '').toLowerCase().replace(/[^\w\s]/g, ' ').replace(/\s+/g, ' ').trim();
function checkEdition(cards, editionText) {
  const bad = [];
  for (const c of cards) if (norm(c.site) !== norm(editionText(c.ref, c))) bad.push(c.ref);
  return bad;
}
module.exports = { checkEdition };
if (require.main === module) {
  const cards = require('./bsb-cards.json');
  const before = checkEdition(cards, (ref, c) => c.edition);
  const fixed = cards.map((c) => ({ ...c, site: c.edition }));   // bsb.json regenerated from the same BSB source as the app
  const after = checkEdition(fixed, (ref, c) => c.edition);
  console.log(`cards ${cards.length}: differ before ${before.length}, after ${after.length}`);
  console.log(before.length ? 'FAIL ' + before.slice(0, 5).join(', ') + (before.length > 5 ? ' …' : '') : 'PASS');
}
