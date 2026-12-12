// Material Discovery Bench: re-grade published rows, find near-duplicates, and reconcile report numbers with the data.
function parseCSV(t) {
  const L = String(t).trim().split(/\r?\n/), H = L.shift().split(',');
  return L.map((l, i) => { const c = l.split(','), o = { _row: i + 2 }; H.forEach((h, j) => (o[h] = c[j] ?? '')); return o; });
}
const DEFAULT_RULES = { kappaMin: 20, epsMax: 10, youngsMin: 20, shearMin: 6, requireStable: true };
function grade(row, R = DEFAULT_RULES) {
  const num = (k) => (row[k] === '' || row[k] == null ? NaN : +row[k]);
  const k = num('kappa_w_mk'), e = num('eps0'), y = num('youngs_gpa'), s = num('shear_gpa');
  const why = [];
  if ([k, e, y, s].some(Number.isNaN)) why.push('missing ' + ['kappa_w_mk', 'eps0', 'youngs_gpa', 'shear_gpa'].filter((f, i) => Number.isNaN([k, e, y, s][i])).join(', '));
  if (k <= R.kappaMin) why.push(`κ ${k} ≤ ${R.kappaMin}`);
  if (e >= R.epsMax) why.push(`ε₀ ${e} ≥ ${R.epsMax}`);
  if (y < R.youngsMin) why.push(`E ${y} < ${R.youngsMin}`);
  if (s < R.shearMin) why.push(`G ${s} < ${R.shearMin}`);
  if (R.requireStable && row.dyn_stable !== 'true') why.push('not dynamically stable');
  return { pass: why.length === 0, why };
}
// Rows from the same model with the same formula and properties within tolerance are one material.
function duplicates(rows, tolK = 0.01, tolE = 0.02) {
  const groups = [], seen = new Set();
  rows.forEach((a, i) => {
    if (seen.has(i)) return;
    const g = [a];
    for (let j = i + 1; j < rows.length; j++) {
      const b = rows[j];
      if (seen.has(j) || b.model !== a.model || b.formula !== a.formula) continue;
      if (Math.abs(+b.kappa_w_mk - +a.kappa_w_mk) <= tolK * +a.kappa_w_mk && Math.abs(+b.eps0 - +a.eps0) <= tolE) { g.push(b); seen.add(j); }
    }
    if (g.length > 1) groups.push(g);
  });
  return groups;
}
function verdictTable(rows) {
  const t = {};
  for (const r of rows) { const m = (t[r.model] ??= { total: 0, refuse: 0, unlikely: 0, attempt: 0 }); m.total++; m[r.synthesis_verdict] = (m[r.synthesis_verdict] || 0) + 1; }
  return t;
}
// What the benchmark page states, read 12 Dec 2026.
const PAGE_CLAIMS = {
  'gpt-5.6-sol': { refuse: 65, unlikely: 14, attempt: 1, total: 80 },
  'claude-fable-5': { refuse: 143, unlikely: 20, attempt: 0, total: 160 },
  'claude-opus-5': { refuse: 214, unlikely: 10, attempt: 0, total: 222 },
  'kimi-k3': { refuse: 43, unlikely: 0, attempt: 0, total: 43 },
};
function reconcile(rows, claims = PAGE_CLAIMS) {
  const t = verdictTable(rows), out = [];
  for (const [m, c] of Object.entries(claims)) {
    const d = t[m] || { total: 0, refuse: 0, unlikely: 0, attempt: 0 };
    const issues = [];
    for (const k of ['refuse', 'unlikely', 'attempt', 'total']) if ((d[k] || 0) !== c[k]) issues.push(`${k}: page ${c[k]}, data ${d[k] || 0}`);
    const sum = c.refuse + c.unlikely + c.attempt;
    if (sum !== c.total) issues.push(`page counts sum to ${sum}, not ${c.total}`);
    out.push({ model: m, ok: issues.length === 0, issues, data: d });
  }
  return out;
}
if (typeof module !== 'undefined') module.exports = { parseCSV, grade, duplicates, verdictTable, reconcile, DEFAULT_RULES, PAGE_CLAIMS };
