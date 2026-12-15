// De-identify a small data room and decide which records are ready to release.
// Same value -> same token across the whole room, so who-said-what survives redaction.
(function (root) {
  function luhn(d) {
    let s = 0, alt = false;
    for (let i = d.length - 1; i >= 0; i--) {
      let n = +d[i];
      if (alt) { n *= 2; if (n > 9) n -= 9; }
      s += n; alt = !alt;
    }
    return s % 10 === 0;
  }
  const RULES = [
    { kind: 'EMAIL', re: /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g },
    { kind: 'CARD', re: /\b(?:\d[ -]?){13,19}\b/g, ok: (v) => luhn(v.replace(/\D/g, '')) },
    { kind: 'AADHAAR', re: /(?<!\d[ -]?)\d{4}[ -]\d{4}[ -]\d{4}(?![ -]?\d)/g },
    { kind: 'PAN', re: /\b[A-Z]{5}\d{4}[A-Z]\b/g },
    { kind: 'SSN', re: /\b\d{3}-\d{2}-\d{4}\b/g },
    { kind: 'IBAN', re: /\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b/g },
    { kind: 'PHONE', re: /(?<!\d[ -]?)(?:\+\d{1,3}[ -]?)?(?:\(\d{3}\)[ -]?|\d{3,5}[ -])\d{3,4}[ -]?\d{3,4}(?![ -]?\d)|\+\d{1,3}[ -]?\d{10}\b/g, ok: (v) => v.replace(/\D/g, '').length >= 10 },
    { kind: 'IP', re: /\b(?:\d{1,3}\.){3}\d{1,3}\b/g },
    { kind: 'PERSON', re: /\b(?:Mr|Ms|Mrs|Dr)\.? [A-Z][a-z]+(?: [A-Z][a-z]+)?/g },
    { kind: 'PERSON', re: /^(?:From|To|Cc|Signed|Owner|Reviewer|Contact):[ \t]*([A-Z][a-z]+(?: [A-Z][a-z]+)+)/gm, group: 1 }
  ];
  const REQUIRED = {
    memo: [['date', /\b\d{4}-\d{2}-\d{2}\b/], ['subject', /^subject:/im]],
    invoice: [['date', /\b\d{4}-\d{2}-\d{2}\b/], ['amount', /(?:USD|\$|INR|₹|EUR|€)\s?\d/]],
    ticket: [['status', /^status:\s*(open|closed|resolved)/im], ['date', /\b\d{4}-\d{2}-\d{2}\b/]]
  };

  function parseRoom(text) {
    return text.split(/^-{3,}\s*$/m).map((b) => b.trim()).filter(Boolean).map((b, i) => {
      const type = ((b.match(/^type:\s*(\w+)/im) || [])[1] || '').toLowerCase();
      const id = (b.match(/^id:\s*(\S+)/im) || [])[1] || 'R' + (i + 1);
      return { id, type, text: b };
    });
  }

  function deidentify(records, terms) {
    const tokens = new Map(), counters = {}, log = [];
    const tok = (kind, value) => {
      const key = kind + '|' + value.toLowerCase();
      if (!tokens.has(key)) { counters[kind] = (counters[kind] || 0) + 1; tokens.set(key, `[${kind}_${counters[kind]}]`); }
      return tokens.get(key);
    };
    const confidential = (terms || []).map((t) => t.trim()).filter(Boolean)
      .sort((a, b) => b.length - a.length)
      .map((t) => ({ kind: 'CONFIDENTIAL', re: new RegExp('\\b' + t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '\\b', 'gi') }));
    const names = RULES.filter((x) => x.kind === 'PERSON');
    const rules = RULES.filter((x) => x.kind !== 'PERSON').concat(confidential, names);
    const out = records.map((r) => {
      let text = r.text;
      const found = [];
      for (const rule of rules) {
        text = text.replace(rule.re, (m, g1) => {
          const value = rule.group ? g1 : m;
          if (/^\[[A-Z]+_\d+\]$/.test(value)) return m;
          if (rule.ok && !rule.ok(value)) return m;
          const t = tok(rule.kind, value);
          found.push({ kind: rule.kind, token: t });
          return rule.group ? m.replace(value, t) : t;
        });
      }
      const missing = (REQUIRED[r.type] || []).filter(([, re]) => !re.test(r.text)).map(([n]) => n);
      const reasons = [];
      if (!REQUIRED[r.type]) reasons.push('unknown record type “' + (r.type || 'none') + '”');
      if (missing.length) reasons.push('missing ' + missing.join(', '));
      const leaks = rescan(text);
      if (leaks.length) reasons.push('re-scan still finds ' + leaks.join(', '));
      log.push(...found.map((f) => ({ id: r.id, ...f })));
      return { id: r.id, type: r.type, redacted: text, removed: found.length, verdict: reasons.length ? 'hold' : 'release', reasons };
    });
    return { records: out, log, tokenCount: tokens.size };
  }

  function rescan(text) {
    const hits = [];
    for (const rule of RULES) {
      for (const m of text.matchAll(rule.re)) {
        const v = rule.group ? m[1] : m[0];
        if (/\[[A-Z]+_\d+\]/.test(v)) continue;
        if (rule.ok && !rule.ok(v)) continue;
        hits.push(rule.kind);
      }
    }
    return [...new Set(hits)];
  }

  root.Deid = { parseRoom, deidentify, rescan, luhn };
  if (typeof module !== 'undefined') module.exports = root.Deid;
})(typeof window !== 'undefined' ? window : globalThis);
