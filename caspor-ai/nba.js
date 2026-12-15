// Next-best-action for CRM deals: rules decide the action, and a follow-up draft may only use facts from the deal record.
(function (root) {
  'use strict';
  const DAY = 86400000;
  const STAGE_SLA = { Lead: 2, Contacted: 4, Estimate: 5, Proposal: 7, Negotiation: 5 };
  const parseCSV = (text) => {
    const rows = String(text).trim().split(/\r?\n/).filter((l) => l.trim());
    const head = rows.shift().split(',').map((s) => s.trim());
    return rows.map((r, i) => { const c = r.split(',').map((s) => s.trim()); const o = { line: i + 2 }; head.forEach((h, j) => (o[h] = c[j] ?? '')); return o; });
  };
  function score(d, today) {
    const days = Math.floor((today - Date.parse(d.last_touch)) / DAY);
    const value = Number(d.value) || 0;
    let s = 0; const why = [];
    if (d.opened_last === 'yes') { s += 25; why.push('opened the last email'); }
    if (d.replied === 'yes') { s += 30; why.push('replied'); }
    if (value >= 20000) { s += 20; why.push('value $' + value.toLocaleString('en-US')); }
    if (d.source === 'referral') { s += 15; why.push('referral'); }
    if (days > 14) { s -= 20; why.push(days + ' days without contact'); }
    return { score: Math.max(0, Math.min(100, s + 10)), why, days };
  }
  function nextAction(d, today) {
    const sc = score(d, today);
    const problems = [];
    if (!d.email) problems.push('no email on the deal');
    if (!STAGE_SLA[d.stage]) problems.push('unknown stage "' + d.stage + '"');
    if (Number.isNaN(Date.parse(d.last_touch))) problems.push('last_touch is not a date');
    if (problems.length) return { action: 'Fix the record', due: 'today', score: sc, problems };
    const sla = STAGE_SLA[d.stage];
    const overdue = sc.days - sla;
    let action;
    if (d.replied === 'yes') action = 'Call ' + d.contact + ' today: they replied';
    else if (overdue > 7) action = 'Send a break-up email, then move to Nurture';
    else if (overdue > 0) action = 'Follow up on the ' + d.stage.toLowerCase();
    else action = 'No action yet';
    const due = overdue > 0 || d.replied === 'yes' ? 'today' : 'in ' + (sla - sc.days) + ' day' + (sla - sc.days === 1 ? '' : 's');
    return { action, due, score: sc, overdue, problems };
  }
  function draft(d, today) {
    const na = nextAction(d, today);
    if (na.action === 'No action yet' || na.action === 'Fix the record') return null;
    const first = (d.contact || '').split(' ')[0];
    const lines = [`Hi ${first},`];
    if (na.action.startsWith('Send a break-up')) lines.push(`I haven't heard back about the ${d.project} ${d.stage.toLowerCase()}, so I'll close this out for now. If the timing changes, reply here and I'll pick it up.`);
    else if (d.replied === 'yes') lines.push(`Thanks for getting back to me about ${d.project}. Do you have time for a call today or tomorrow to go through the ${d.stage.toLowerCase()}?`);
    else lines.push(`Following up on the ${d.stage.toLowerCase()} for ${d.project} we sent on ${d.last_touch}. Is there anything you need from us to move ahead?`);
    lines.push('', d.owner);
    return lines.join('\n');
  }
  // Grounding check: every number, date and capitalised name in a draft must appear in the deal record.
  function ungrounded(text, d) {
    const facts = Object.values(d).join(' ').toLowerCase();
    const toks = String(text).match(/\$?\d[\d,.-]*\d|\b\d+\b|\b[A-Z][a-z]+\b/g) || [];
    const STOP = new Set(['Hi', 'Hello', 'Thanks', 'Following', 'Is', 'Do', 'If', 'I', 'The', 'We', 'Best', 'Regards']);
    return [...new Set(toks)].filter((t) => !STOP.has(t) && !facts.includes(t.toLowerCase().replace(/^\$/, '')));
  }
  const api = { parseCSV, score, nextAction, draft, ungrounded, STAGE_SLA };
  if (typeof module !== 'undefined') module.exports = api; else root.NBA = api;
})(this);
