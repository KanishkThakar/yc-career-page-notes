// Quote checker: does each quoted verse exist, and does its wording match a translation word for word?
(function (root) {
  'use strict';
  const ALIAS = { psalm: 'Psalms', ps: 'Psalms', psa: 'Psalms', gen: 'Genesis', ex: 'Exodus', exod: 'Exodus', lev: 'Leviticus', num: 'Numbers', deut: 'Deuteronomy', josh: 'Joshua', judg: 'Judges', sam: 'Samuel', prov: 'Proverbs', pr: 'Proverbs', eccl: 'Ecclesiastes', ecc: 'Ecclesiastes', song: 'Song of Solomon', 'song of songs': 'Song of Solomon', isa: 'Isaiah', jer: 'Jeremiah', lam: 'Lamentations', ezek: 'Ezekiel', dan: 'Daniel', hos: 'Hosea', mic: 'Micah', hab: 'Habakkuk', zeph: 'Zephaniah', zech: 'Zechariah', mal: 'Malachi', matt: 'Matthew', mt: 'Matthew', mk: 'Mark', lk: 'Luke', jn: 'John', rom: 'Romans', cor: 'Corinthians', gal: 'Galatians', eph: 'Ephesians', phil: 'Philippians', col: 'Colossians', thess: 'Thessalonians', tim: 'Timothy', heb: 'Hebrews', jas: 'James', pet: 'Peter', rev: 'Revelation' };
  const REF = /\b((?:[1-3]\s?)?[A-Z][a-z]+(?:\s(?:of\s)?[A-Z][a-z]+)?)\.?\s(\d{1,3}):(\d{1,3})(?:\s?[-–]\s?(\d{1,3}))?/;
  const norm = (s) => String(s || '').normalize('NFKD').replace(/[‘’]/g, "'").toLowerCase().replace(/[^\w\s']/g, ' ').replace(/'/g, '').replace(/\s+/g, ' ').trim();

  function makeChecker(DATA) {
    const byName = new Map(DATA.books.map((b, i) => [b.toLowerCase(), i]));
    function bookIndex(raw) {
      let s = raw.toLowerCase().replace(/\s+/g, ' ').trim();
      const m = s.match(/^([1-3])\s?(.*)$/);
      const num = m ? m[1] + ' ' : '';
      let rest = m ? m[2] : s;
      rest = (ALIAS[rest] || rest).toLowerCase();
      if (byName.has(num + rest)) return byName.get(num + rest);
      for (const [name, i] of byName) if (name.startsWith(num + rest)) return i;
      return -1;
    }
    function parseRef(text) {
      const m = String(text).match(REF);
      if (!m) return null;
      const bi = bookIndex(m[1]);
      const ref = { raw: m[0], book: bi >= 0 ? DATA.books[bi] : m[1], bi, ch: +m[2], v: +m[3], end: m[4] ? +m[4] : null };
      ref.key = (ref.book === 'Psalms' ? 'Psalm' : ref.book) + ' ' + ref.ch + ':' + ref.v + (ref.end ? '-' + ref.end : '');
      return ref;
    }
    function exists(ref) {
      if (ref.bi < 0) return { ok: false, why: `“${ref.book}” is not a book of the Bible` };
      const chs = DATA.counts[ref.bi];
      if (ref.ch < 1 || ref.ch > chs.length) return { ok: false, why: `${ref.book} has ${chs.length} chapter${chs.length > 1 ? 's' : ''}` };
      const n = chs[ref.ch - 1];
      const last = ref.end || ref.v;
      if (ref.v < 1 || last > n || last < ref.v) return { ok: false, why: `${ref.book} ${ref.ch} has ${n} verses` };
      return { ok: true };
    }
    function candidates(ref) {
      // exact key first, then any stored range that covers the reference
      const out = [];
      const book = ref.book === 'Psalms' ? 'Psalm' : ref.book;
      for (const [k, t] of Object.entries(DATA.v)) {
        const m = k.match(/^(.+) (\d+):(\d+)(?:-(\d+))?$/);
        if (!m || m[1] !== book || +m[2] !== ref.ch) continue;
        const a = +m[3], b = m[4] ? +m[4] : a;
        if (a <= ref.v && (ref.end || ref.v) <= b) out.push([k, t]);
      }
      return out;
    }
    function wordDiff(quote, truth) {
      const a = norm(quote).split(' '), b = norm(truth).split(' ');
      const L = Array.from({ length: a.length + 1 }, () => new Array(b.length + 1).fill(0));
      for (let i = a.length - 1; i >= 0; i--) for (let j = b.length - 1; j >= 0; j--) L[i][j] = a[i] === b[j] ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
      const ops = []; let i = 0, j = 0;
      while (i < a.length && j < b.length) {
        if (a[i] === b[j]) { ops.push(['=', a[i]]); i++; j++; }
        else if (L[i + 1][j] >= L[i][j + 1]) { ops.push(['-', a[i]]); i++; }
        else { ops.push(['+', b[j]]); j++; }
      }
      while (i < a.length) ops.push(['-', a[i++]]);
      while (j < b.length) ops.push(['+', b[j++]]);
      return { ops, same: L[0][0] / Math.max(a.length, 1) };
    }
    const LABEL = { b: 'BSB (current)', k: 'KJV', o: 'BSB (older wording)' };
    function check(line) {
      const ref = parseRef(line);
      const q = (String(line).match(/[“"]([^”"]+)[”"]/) || [])[1];
      if (!ref) return { status: 'skip', why: 'no reference found' };
      const ex = exists(ref);
      if (!ex.ok) return { status: 'invented', ref, why: 'No such verse: ' + ex.why };
      const cands = candidates(ref);
      if (!q) return { status: 'ref-only', ref, why: 'Reference exists. No quoted text to check.' };
      if (!cands.length) return { status: 'unknown', ref, why: 'Reference exists, but its text is not in this page’s 845-passage set.' };
      const nq = norm(q);
      let best = null;
      for (const [k, t] of cands) for (const tr of ['b', 'k', 'o']) {
        if (!t[tr]) continue;
        const nt = norm(t[tr]);
        if (nt.includes(nq) && nq.split(' ').length >= 4) {
          if (tr === 'o') return { status: 'older', ref, key: k, tr, why: 'Matches the older BSB wording, not the current BSB. Older → current:', truth: t.b, diff: wordDiff(t.o, t.b) };
          return { status: 'exact', ref, key: k, tr, why: 'Word for word ' + LABEL[tr] + '.' };
        }
        const d = wordDiff(q, t[tr]);
        const exactKey = k === ref.key ? 1 : 0;
        if (tr !== 'o' && (!best || exactKey > best.x || (exactKey === best.x && d.same > best.d.same))) best = { k, tr, d, t: t[tr], x: exactKey };
      }
      return { status: 'misquote', ref, key: best.k, tr: best.tr, why: 'Not word for word. Closest: ' + LABEL[best.tr] + '.', truth: best.t, diff: best.d };
    }
    return { parseRef, exists, check, norm, wordDiff };
  }
  if (typeof module !== 'undefined') module.exports = { makeChecker };
  else root.makeChecker = makeChecker;
})(this);
