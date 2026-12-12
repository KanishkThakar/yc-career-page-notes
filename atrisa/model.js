// Two-stage Miller op-amp loop gain (standard small-signal model, RHP zero included).
// p = {gm1, gm2, R1, R2, C1, C2, Cc} in S, ohm, F.
const TAU = 2 * Math.PI;
function tf(f, p) {
  const w = TAU * f;
  const a = p.R1 * (p.C1 + p.Cc) + p.R2 * (p.C2 + p.Cc) + p.gm2 * p.R1 * p.R2 * p.Cc;
  const b = p.R1 * p.R2 * (p.C1 * p.C2 + p.Cc * (p.C1 + p.C2));
  const A0 = p.gm1 * p.R1 * p.gm2 * p.R2;
  // numerator 1 - jw Cc/gm2 ; denominator (1 - w^2 b) + jw a
  const nr = 1, ni = -w * p.Cc / p.gm2, dr = 1 - w * w * b, di = w * a;
  const mag = A0 * Math.hypot(nr, ni) / Math.hypot(dr, di);
  // unwrapped phase: zero and two poles, each contributes 0..-90 / 0..-180
  const ph = Math.atan2(ni, nr) - Math.atan2(di, dr);
  return { mag, db: 20 * Math.log10(mag), deg: ph * 180 / Math.PI };
}
function measure(p) {
  const A0 = p.gm1 * p.R1 * p.gm2 * p.R2;
  if (!(A0 > 1) || ![p.gm1, p.gm2, p.R1, p.R2, p.C1, p.C2, p.Cc].every((v) => Number.isFinite(v) && v > 0))
    return { ok: false, error: 'invalid parameters or DC gain below 1' };
  let lo = 1, hi = 1e13;
  for (let i = 0; i < 200; i++) { const m = Math.sqrt(lo * hi); if (tf(m, p).mag > 1) lo = m; else hi = m; }
  const r = tf(lo, p);
  return { ok: true, gainDb: 20 * Math.log10(A0), ugfHz: lo, pmDeg: 180 + r.deg };
}
// Preset fitted to the starting point Atrisa's demo states: 72.4 dB, 38 deg at 320 MHz with Cc = 2 pF.
const PRESET = { gm1: 5.389e-3, gm2: 20e-3, R1: 64.6 / 5.389e-3, R2: 64.6 / 20e-3, C1: 0.5e-12, C2: 6.687e-12, Cc: 2e-12 };
// Read the numbers an agent reports: "Cc to 4 pF ... 62° at 28 MHz GBW"
function parseClaim(text) {
  const t = String(text).replace(/°/g, ' deg');
  const num = (re) => { const m = t.match(re); return m ? parseFloat(m[1]) : null; };
  const cc = num(/Cc[^0-9]{0,20}([0-9.]+)\s*pF/i);
  const pm = num(/(?:phase margin|PM)[^0-9]{0,20}([0-9.]+)\s*deg/i) ?? num(/([0-9.]+)\s*deg\s*phase margin/i);
  const gbwM = t.match(/([0-9.]+)\s*(k|M|G)Hz/i);
  const gbw = gbwM ? parseFloat(gbwM[1]) * { k: 1e3, m: 1e6, g: 1e9 }[gbwM[2].toLowerCase()] : null;
  return { ccPf: cc, pmDeg: pm, gbwHz: gbw };
}
// Check a claim against the model. Tolerances: PM +-5 deg, GBW +-25 %.
function checkClaim(text, base = PRESET) {
  const c = parseClaim(text);
  if (c.ccPf == null) return { ok: false, reason: 'no Cc value in the claim', claim: c };
  const m = measure({ ...base, Cc: c.ccPf * 1e-12 });
  if (!m.ok) return { ok: false, reason: m.error, claim: c };
  const issues = [];
  if (c.pmDeg != null && Math.abs(c.pmDeg - m.pmDeg) > 5) issues.push(`PM: claimed ${c.pmDeg} deg, model ${m.pmDeg.toFixed(1)} deg`);
  if (c.gbwHz != null && Math.abs(Math.log(c.gbwHz / m.ugfHz)) > Math.log(1.25)) issues.push(`GBW: claimed ${(c.gbwHz / 1e6).toFixed(1)} MHz, model ${(m.ugfHz / 1e6).toFixed(1)} MHz`);
  return { ok: issues.length === 0, issues, claim: c, model: m };
}
// Smallest Cc that meets a PM target, logged step by step (what an agent run should record).
function tuneCc(target = 60, base = PRESET, lo = 0.5e-12, hi = 200e-12) {
  const log = [];
  const sim = (cc) => { const m = measure({ ...base, Cc: cc }); log.push({ step: log.length + 1, ccPf: +(cc * 1e12).toFixed(3), ...m }); return m; };
  if (sim(hi).pmDeg < target) return { ok: false, reason: `target ${target} deg not reachable below ${hi * 1e12} pF`, log };
  if (sim(lo).pmDeg >= target) return { ok: true, ccPf: lo * 1e12, log };
  for (let i = 0; i < 24 && hi / lo > 1.005; i++) { const m = Math.sqrt(lo * hi); if (sim(m).pmDeg >= target) hi = m; else lo = m; }
  const fin = measure({ ...base, Cc: hi });
  return { ok: true, ccPf: hi * 1e12, result: fin, log };
}
// Map to the SVG frame Atrisa's homepage uses (1 Hz at x=88, 50.33 px/decade; 0 dB at y=165, 1.3625 px/dB; phase 0 at y=225, -180 at y=330).
function bodePaths(p, f0 = 1, f1 = 4.7e9, n = 120) {
  const X = (f) => 88 + Math.log10(f) * (151 / 3), Ym = (db) => 165 - db * (109 / 80), Yp = (deg) => 225 - deg * (105 / 180);
  let m = '', ph = '';
  for (let i = 0; i <= n; i++) {
    const f = f0 * Math.pow(f1 / f0, i / n), r = tf(f, p);
    const c = i ? ' L ' : 'M ';
    m += c + X(f).toFixed(1) + ' ' + Ym(r.db).toFixed(1); ph += c + X(f).toFixed(1) + ' ' + Yp(r.deg).toFixed(1);
  }
  return { magnitude: m, phase: ph };
}
if (typeof module !== 'undefined') module.exports = { tf, measure, PRESET, parseClaim, checkClaim, tuneCc, bodePaths };
