// Partner data health check: find duplicates, mixed date formats, bad phone numbers
// and missing fields in a field-collected CSV, explain them plainly, and emit a cleaned copy.
(function (root) {
  function parseCSV(text) {
    const rows = [];
    let row = [], cell = '', q = false;
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      if (q) { if (c === '"' && text[i + 1] === '"') { cell += '"'; i++; } else if (c === '"') q = false; else cell += c; }
      else if (c === '"') q = true;
      else if (c === ',') { row.push(cell); cell = ''; }
      else if (c === '\n' || c === '\r') { if (c === '\r' && text[i + 1] === '\n') i++; row.push(cell); rows.push(row); row = []; cell = ''; }
      else cell += c;
    }
    if (cell !== '' || row.length) { row.push(cell); rows.push(row); }
    const clean = rows.filter((r) => r.some((x) => x.trim() !== ''));
    const head = clean.shift().map((h) => h.trim().toLowerCase());
    return clean.map((r) => Object.fromEntries(head.map((h, i) => [h, (r[i] || '').trim()])));
  }

  function phone(v) {
    let d = (v || '').replace(/\D/g, '');
    if (d.length === 12 && d.startsWith('91')) d = d.slice(2);
    if (d.length === 11 && d.startsWith('0')) d = d.slice(1);
    return /^[6-9]\d{9}$/.test(d) ? d : null;
  }

  const ALIAS = [[/\bmohd\.?\b|\bmohammad\b|\bmuhammad\b/g, 'mohammed'], [/\bsk\.?\b/g, 'shaikh'], [/\bkumari\b/g, ''], [/\b(smt|shri|sri|mr|mrs|ms)\.?\b/g, '']];
  function nameKey(v) {
    let s = (v || '').toLowerCase().replace(/[^a-z\s]/g, ' ');
    for (const [re, to] of ALIAS) s = s.replace(re, to);
    return s.replace(/([aeiou])\1+/g, '$1').replace(/\s+/g, ' ').trim();
  }

  // Dates: decide day-first vs month-first per column from rows that can only be read one way.
  function dateConvention(values) {
    let dayFirst = 0, monthFirst = 0;
    for (const v of values) {
      const m = (v || '').match(/^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})$/);
      if (!m) continue;
      if (+m[1] > 12) dayFirst++;
      if (+m[2] > 12) monthFirst++;
    }
    return dayFirst && !monthFirst ? 'DMY' : monthFirst && !dayFirst ? 'MDY' : dayFirst || monthFirst ? 'MIXED' : 'UNKNOWN';
  }
  function toISO(v, conv) {
    const pad = (n) => String(n).padStart(2, '0');
    let m = (v || '').match(/^(\d{4})-(\d{1,2})-(\d{1,2})$/);
    if (m) return { iso: `${m[1]}-${pad(m[2])}-${pad(m[3])}`, fmt: 'ISO' };
    m = (v || '').match(/^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})$/);
    if (!m) return { iso: null, fmt: v ? 'unreadable' : 'empty' };
    let [a, b, y] = [+m[1], +m[2], +m[3]];
    if (y < 100) y += y < 50 ? 2000 : 1900;
    let d, mo;
    if (a > 12) { d = a; mo = b; } else if (b > 12) { d = b; mo = a; }
    else if (a === b) { d = a; mo = b; }
    else if (conv === 'DMY') { d = a; mo = b; } else if (conv === 'MDY') { d = b; mo = a; }
    else return { iso: null, fmt: 'ambiguous' };
    if (mo > 12 || d > 31) return { iso: null, fmt: 'unreadable' };
    return { iso: `${y}-${pad(mo)}-${pad(d)}`, fmt: a > 12 || conv === 'DMY' ? 'DMY' : 'MDY' };
  }

  const GENDER = { m: 'M', male: 'M', man: 'M', boy: 'M', f: 'F', female: 'F', woman: 'F', girl: 'F' };

  function check(rows, opts) {
    const required = (opts && opts.required) || ['name', 'phone', 'village'];
    const dateCols = Object.keys(rows[0] || {}).filter((k) => /date|dob|_on$/.test(k));
    const conv = Object.fromEntries(dateCols.map((c) => [c, dateConvention(rows.map((r) => r[c]))]));
    const issues = [], cleaned = [];
    rows.forEach((r, i) => {
      const n = i + 2; // spreadsheet row number (header is row 1)
      const out = Object.assign({}, r);
      for (const f of required) if (!r[f]) issues.push({ row: n, kind: 'missing', msg: `${f} is empty` });
      if (r.phone) { const p = phone(r.phone); if (p) out.phone = p; else issues.push({ row: n, kind: 'phone', msg: `phone “${r.phone}” is not a 10-digit Indian mobile` }); }
      for (const c of dateCols) {
        if (!r[c]) continue;
        const t = toISO(r[c], conv[c]);
        if (t.iso) out[c] = t.iso; else issues.push({ row: n, kind: 'date', msg: `${c} “${r[c]}” is ${t.fmt}` });
      }
      if ('gender' in r && r.gender) { const g = GENDER[r.gender.toLowerCase()]; if (g) out.gender = g; else issues.push({ row: n, kind: 'value', msg: `gender “${r.gender}” not recognised` }); }
      if ('age' in r && r.age !== '') { const a = +r.age; if (!(a >= 0 && a <= 110)) issues.push({ row: n, kind: 'value', msg: `age ${r.age} is out of range` }); }
      cleaned.push(out);
    });
    // duplicates: same phone, or same normalised name in the same village
    const groups = new Map();
    cleaned.forEach((r, i) => {
      const keys = [];
      if (phone(r.phone)) keys.push('p:' + phone(r.phone));
      if (r.name && r.village) keys.push('n:' + nameKey(r.name) + '|' + r.village.toLowerCase().trim());
      for (const k of keys) { if (!groups.has(k)) groups.set(k, new Set()); groups.get(k).add(i); }
    });
    const seen = new Set(), dupes = [];
    for (const [k, s] of groups) {
      if (s.size < 2) continue;
      const ids = [...s].sort((a, b) => a - b), sig = ids.join(',');
      if (seen.has(sig)) continue; seen.add(sig);
      dupes.push({ rows: ids.map((i) => i + 2), by: k.startsWith('p:') ? 'same phone' : 'same name and village', names: ids.map((i) => cleaned[i].name) });
    }
    for (const c of dateCols) if (conv[c] === 'MIXED') issues.push({ row: '—', kind: 'date', msg: `column ${c} mixes day-first and month-first dates` });
    return { rows: rows.length, issues, dupes, conventions: conv, cleaned };
  }

  function toCSV(rows) {
    if (!rows.length) return '';
    const cols = Object.keys(rows[0]);
    const esc = (v) => (/[",\n]/.test(v) ? '"' + String(v).replace(/"/g, '""') + '"' : v);
    return [cols.join(',')].concat(rows.map((r) => cols.map((c) => esc(r[c] ?? '')).join(','))).join('\n');
  }

  root.DataCheck = { parseCSV, phone, nameKey, dateConvention, toISO, check, toCSV };
  if (typeof module !== 'undefined') module.exports = root.DataCheck;
})(typeof window !== 'undefined' ? window : globalThis);
