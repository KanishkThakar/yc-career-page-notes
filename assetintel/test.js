const assert = require('assert');
const T = require('./ticr.js');
const fs = require('fs');
const { series, errors } = T.parse(fs.readFileSync(__dirname + '/sample.csv', 'utf8'));
let pass = 0, fail = 0;
const t = (n, f) => { try { f(); pass++; } catch (e) { fail++; console.log('FAIL', n, e.message); } };
const runs = (o) => T.samples(series, o);
t('parses 4 bridges, no errors', () => { assert.equal(series.size, 4); assert.equal(errors.length, 0); });
t('article example: 7 from 1992 to 1997 with clip 3 -> TICR-7 = 5', () => {
  const s = runs({ initial: 'clip', clip: 3 }).samples.find((x) => x.bridge === 'B-01' && x.rating === 7);
  assert.equal(s.ticr, 5);
});
t('clip + multiplier 2 doubles only the first run', () => {
  const r = runs({ initial: 'clip-mult', clip: 3, multiplier: 2 }).samples.filter((x) => x.bridge === 'B-01');
  assert.deepEqual(r.map((x) => [x.rating, x.ticr]), [[7, 10], [6, 12]]);
});
t('drop mode ignores runs that start at the window', () => assert.ok(!runs({ initial: 'drop' }).samples.some((x) => x.firstRun)));
t('first run shorter than clip is dropped', () => assert.ok(!runs({ clip: 3 }).samples.some((x) => x.bridge === 'B-02' && x.rating === 8)));
t('rise-and-fall 7->8->7 is smoothed', () => { const s = T.smooth(series.get('B-02'), 2).map((x) => x.rating); assert.deepEqual(s, [8, 8, 7, 7, 7, 6, 6, 5, 5]); });
t('B-02 TICR-7 spans the blip: 1995..2005 = 10', () => assert.equal(runs({}).samples.find((x) => x.bridge === 'B-02' && x.rating === 7).ticr, 10));
t('multi-level improvement (5->4->7) excludes the bridge', () => { const r = runs({}); assert.ok(!r.samples.some((x) => x.bridge === 'B-04')); assert.ok(r.notes.some((n) => /B-04: improved by 2\+/.test(n))); });
t('last run is censored', () => assert.ok(!runs({}).samples.some((x) => x.bridge === 'B-03' && x.rating === 5)));
t('B-03 starts after window: no clipping, full TICR-8 = 6', () => assert.equal(runs({}).samples.find((x) => x.bridge === 'B-03' && x.rating === 8).ticr, 6));
t('stay probability = 1 - 1/mean TICR', () => { const m = T.model([{ rating: 6, ticr: 4 }, { rating: 6, ticr: 8 }]); assert.equal(m[6].stay, 1 - 1 / 6); });
t('forecast starts at the given rating and never rises', () => { const m = T.model(runs({}).samples); const c = T.forecast(m, 7, 30); assert.equal(c[0], 7); for (let i = 1; i < c.length; i++) assert.ok(c[i] <= c[i - 1] + 1e-12); });
t('bad rating line reported', () => assert.deepEqual(T.parse('bridge,year,rating\nX,2000,12').errors, ['line 2: bad year or rating']));
console.log(`pass ${pass}, fail ${fail}`);
process.exit(fail ? 1 : 0);
