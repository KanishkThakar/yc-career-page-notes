// Owner-statement drafter: match OTA payouts to bank deposits, split by owner, flag only lines that need judgment.
function parseCSV(text) {
  const lines = String(text).trim().split(/\r?\n/).filter((l) => l.trim());
  const head = lines.shift().split(',').map((h) => h.trim());
  return lines.map((l, i) => {
    const cells = l.split(',').map((c) => c.trim()), o = { _row: i + 2 };
    head.forEach((h, j) => { const v = cells[j] ?? ''; o[h] = v !== '' && !isNaN(+v) ? +v : v; });
    return o;
  });
}
const cents = (x) => Math.round(x * 100);
const money = (c) => (c < 0 ? '−' : '') + '$' + (Math.abs(c) / 100).toFixed(2);
function draft({ bookings, deposits, expenses, feePct, tolerance = 1 }) {
  const flags = [], owners = {};
  const own = (b) => (owners[b.owner] ??= { owner: b.owner, properties: {}, revenue: 0, cleaning: 0, fee: 0, expenses: 0, net: 0, lines: [] });
  // 1. payouts vs deposits
  const byPayout = {};
  for (const b of bookings) (byPayout[b.payout_id] ??= []).push(b);
  const used = new Set();
  for (const [pid, rows] of Object.entries(byPayout)) {
    const expected = rows.reduce((s, b) => s + cents(b.payout), 0);
    const dep = deposits.find((d) => d.ref === pid);
    if (!dep) { flags.push({ kind: 'missing deposit', pid, detail: `payout ${pid} for ${money(expected)} has no bank deposit`, source: rows.map((r) => 'bookings row ' + r._row).join(', ') }); continue; }
    used.add(dep._row);
    const diff = cents(dep.amount) - expected;
    if (Math.abs(diff) > tolerance) flags.push({ kind: diff < 0 ? 'short payout' : 'over payout', pid, detail: `bank ${money(cents(dep.amount))} vs OTA ${money(expected)} (${money(diff)})`, source: `deposits row ${dep._row}; ` + rows.map((r) => 'bookings row ' + r._row).join(', ') });
  }
  for (const d of deposits) if (!used.has(d._row)) flags.push({ kind: 'unmatched deposit', pid: d.ref, detail: `bank deposit ${money(cents(d.amount))} matches no payout`, source: `deposits row ${d._row}` });
  // 2. split to owners
  for (const b of bookings) {
    const o = own(b), pay = cents(b.payout), clean = cents(b.cleaning || 0);
    if (pay < 0) flags.push({ kind: 'guest refund', pid: b.payout_id, detail: `${b.property} refund ${money(pay)} — charge to owner or absorb?`, source: 'bookings row ' + b._row });
    const rev = pay - (pay > 0 ? clean : 0);
    o.revenue += rev; o.cleaning += pay > 0 ? clean : 0; o.properties[b.property] = 1;
    o.lines.push({ property: b.property, nights: b.nights, payout: pay, cleaning: pay > 0 ? clean : 0, row: b._row });
  }
  for (const e of expenses) {
    const ob = bookings.find((b) => b.property === e.property);
    if (!ob) { flags.push({ kind: 'expense with no owner', pid: '', detail: `${e.property}: ${e.desc} ${money(cents(e.amount))}`, source: 'expenses row ' + e._row }); continue; }
    owners[ob.owner].expenses += cents(e.amount);
  }
  for (const o of Object.values(owners)) { o.fee = Math.round(o.revenue * feePct / 100); o.net = o.revenue - o.fee - o.expenses; o.properties = Object.keys(o.properties); }
  // 3. the books must balance: owner revenue + cleaning kept = OTA payouts
  const totalPay = bookings.reduce((s, b) => s + cents(b.payout), 0);
  const split = Object.values(owners).reduce((s, o) => s + o.revenue + o.cleaning, 0);
  return { owners: Object.values(owners), flags, balanced: totalPay === split, totalPay };
}
if (typeof module !== 'undefined') module.exports = { parseCSV, draft, money, cents };
