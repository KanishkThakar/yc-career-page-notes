// Time-in-condition-rating (TICR) samples and a Markov stay-probability model, following the rules in
// AssetIntel's "Decoding Bridge Deterioration" article: data window start, clipping rule, first-TICR multiplier,
// rise-and-fall smoothing, and excluding multi-level improvements.
(function (root) {
  'use strict';
  function parse(text) {
    const rows = String(text).trim().split(/\r?\n/).filter((l) => l.trim() && !/^\s*#/.test(l));
    const head = rows.shift().split(',').map((s) => s.trim().toLowerCase());
    const ix = (k) => head.indexOf(k);
    if (ix('bridge') < 0 || ix('year') < 0 || ix('rating') < 0) throw new Error('need columns bridge,year,rating');
    const by = new Map(); const errors = [];
    rows.forEach((r, i) => {
      const c = r.split(',').map((s) => s.trim());
      const y = Number(c[ix('year')]), g = Number(c[ix('rating')]);
      if (!Number.isInteger(y) || !Number.isInteger(g) || g < 0 || g > 9) { errors.push(`line ${i + 2}: bad year or rating`); return; }
      if (!by.has(c[ix('bridge')])) by.set(c[ix('bridge')], []);
      by.get(c[ix('bridge')]).push({ year: y, rating: g });
    });
    for (const s of by.values()) s.sort((a, b) => a.year - b.year);
    return { series: by, errors };
  }
  // A one-level rise that falls back within `maxRise` years is treated as inspection noise.
  function smooth(s, maxRise) {
    const out = s.map((x) => ({ ...x }));
    for (let i = 1; i < out.length; i++) {
      if (out[i].rating === out[i - 1].rating + 1) {
        let j = i; while (j < out.length && out[j].rating === out[i].rating) j++;
        if (j < out.length && out[j].rating <= out[i - 1].rating && out[j].year - out[i].year <= maxRise) for (let k = i; k < j; k++) out[k].rating = out[i - 1].rating;
      }
    }
    return out;
  }
  function samples(series, opt) {
    const o = Object.assign({ windowStart: 1992, initial: 'clip', clip: 3, multiplier: 2, maxRise: 2 }, opt || {});
    const res = []; const notes = [];
    for (const [id, raw] of series) {
      const s = smooth(raw, o.maxRise);
      if (s.some((x, i) => i && x.rating - s[i - 1].rating >= 2)) { notes.push(`${id}: improved by 2+ levels (likely rehab), excluded`); continue; }
      let start = 0;
      for (let i = 1; i <= s.length; i++) {
        if (i < s.length && s[i].rating === s[start].rating) continue;
        const run = { bridge: id, rating: s[start].rating, from: s[start].year, to: i < s.length ? s[i].year : s[s.length - 1].year };
        const first = start === 0 && s[0].year <= o.windowStart;
        const last = i === s.length;
        let t = run.to - run.from;
        if (last) { notes.push(`${id}: rating ${run.rating} still current at ${run.to}, censored, not used`); }
        else if (first && o.initial === 'drop') { notes.push(`${id}: first rating ${run.rating} began before ${o.windowStart}, dropped`); }
        else if (first && t <= o.clip) { notes.push(`${id}: first run ${t} yr ≤ clip ${o.clip}, dropped`); }
        else {
          if (first && o.initial === 'clip-mult') t *= o.multiplier;
          if (s[i].rating > run.rating) notes.push(`${id}: ${run.rating}→${s[i].rating} improvement at ${s[i].year}`);
          else res.push({ ...run, ticr: t, firstRun: first });
        }
        start = i;
      }
    }
    return { samples: res, notes };
  }
  function model(sm) {
    const by = {};
    for (const x of sm) (by[x.rating] = by[x.rating] || []).push(x.ticr);
    const out = {};
    for (const [r, v] of Object.entries(by)) {
      const mean = v.reduce((a, b) => a + b, 0) / v.length;
      out[r] = { n: v.length, meanTicr: mean, stay: mean > 1 ? 1 - 1 / mean : 0 };
    }
    return out;
  }
  // Expected rating after each year, starting at `from`, with one-step Markov drops.
  function forecast(m, from, years) {
    let p = { [from]: 1 }; const curve = [];
    for (let y = 0; y <= years; y++) {
      curve.push(Object.entries(p).reduce((a, [r, q]) => a + Number(r) * q, 0));
      const n = {};
      for (const [r, q] of Object.entries(p)) {
        const st = m[r] ? m[r].stay : 1;
        n[r] = (n[r] || 0) + q * st;
        if (Number(r) > 0) n[Number(r) - 1] = (n[Number(r) - 1] || 0) + q * (1 - st);
      }
      p = n;
    }
    return curve;
  }
  const api = { parse, smooth, samples, model, forecast };
  if (typeof module !== 'undefined') module.exports = api; else root.TICR = api;
})(this);
