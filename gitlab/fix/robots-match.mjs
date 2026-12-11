// Minimal RFC 9309 matcher: pick the group whose user-agent matches, else '*'; longest rule wins; Allow wins ties.
export function parse(txt) {
  const groups = []; let cur = null, lastWasUA = false;
  for (const raw of txt.split(/\r?\n/)) {
    const line = raw.replace(/#.*/, '').trim(); if (!line) continue;
    const m = line.match(/^([A-Za-z-]+)\s*:\s*(.*)$/); if (!m) continue;
    const k = m[1].toLowerCase(), v = m[2].trim();
    if (k === 'user-agent') { if (!lastWasUA) { cur = { agents: [], rules: [] }; groups.push(cur); } cur.agents.push(v.toLowerCase()); lastWasUA = true; continue; }
    lastWasUA = false;
    if (cur && (k === 'allow' || k === 'disallow') && v) cur.rules.push({ allow: k === 'allow', path: v });
  }
  return groups;
}
export function rulesFor(groups, ua) {
  const name = ua.toLowerCase();
  const named = groups.filter((g) => g.agents.includes(name));
  const use = named.length ? named : groups.filter((g) => g.agents.includes('*'));
  return use.flatMap((g) => g.rules);
}
function hit(rule, path) {
  const re = new RegExp('^' + rule.replace(/[.+?^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*').replace(/\\\$$/, '$'));
  return re.test(path);
}
export function allowed(groups, ua, path) {
  let best = null;
  for (const r of rulesFor(groups, ua)) if (hit(r.path, path) && (!best || r.path.length > best.path.length || (r.path.length === best.path.length && r.allow))) best = r;
  return !best || best.allow;
}
// Paths that '*' blocks but a named group lets through.
export function gaps(txt) {
  const gs = parse(txt); const star = rulesFor(gs, '*').filter((r) => !r.allow).map((r) => r.path);
  const out = [];
  for (const g of gs) for (const ua of g.agents) if (ua !== '*') for (const p of star) if (allowed(gs, ua, p)) out.push({ ua, path: p });
  return out;
}
