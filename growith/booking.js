// Booking requests in, validated bookings out.
// extract() stands in for the model's structured output; validate() and place()
// are the layer that decides whether that output may touch the calendar.
(function (root) {
  const DAYS = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'];
  const MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
  const pad = (n) => String(n).padStart(2, '0');
  const iso = (d) => `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())}`;
  const addDays = (d, n) => new Date(d.getTime() + n * 86400000);
  const toMin = (hhmm) => { const [h, m] = hhmm.split(':').map(Number); return h * 60 + m; };
  const toHHMM = (m) => `${pad(Math.floor(m / 60))}:${pad(m % 60)}`;

  function extract(text, biz, todayISO) {
    const t = text.toLowerCase();
    const today = new Date(todayISO + 'T00:00:00Z');
    const out = { service: null, date: null, time: null, name: null, phone: null, notes: [] };
    const hits = biz.services.filter((s) => [s.name].concat(s.aka || []).some((w) => t.includes(w.toLowerCase())));
    if (hits.length === 1) out.service = hits[0].name;
    else if (hits.length > 1) out.notes.push('more than one service: ' + hits.map((s) => s.name).join(' + '));
    let m;
    if (/\btoday\b/.test(t)) out.date = iso(today);
    else if (/\btomorrow\b/.test(t)) out.date = iso(addDays(today, 1));
    else if ((m = t.match(new RegExp('\\b(' + MONTHS.join('|') + ')[a-z]*\\.? (\\d{1,2})\\b'))) || (m = t.match(new RegExp('\\b(\\d{1,2}) (' + MONTHS.join('|') + ')')))) {
      const mon = isNaN(m[1]) ? m[1] : m[2], day = isNaN(m[1]) ? m[2] : m[1];
      let d = new Date(Date.UTC(today.getUTCFullYear(), MONTHS.indexOf(mon), +day));
      if (d < today) d = new Date(Date.UTC(today.getUTCFullYear() + 1, MONTHS.indexOf(mon), +day));
      out.date = iso(d);
    } else if ((m = t.match(new RegExp('\\b(next )?(' + DAYS.join('|') + ')\\b')))) {
      let diff = (DAYS.indexOf(m[2]) - today.getUTCDay() + 7) % 7 || 7;
      if (m[1] && diff < 7) diff += 7;
      out.date = iso(addDays(today, diff));
    }
    if ((m = t.match(/\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b/))) {
      let h = +m[1] % 12; if (m[3] === 'pm') h += 12;
      out.time = `${pad(h)}:${m[2] || '00'}`;
    } else if ((m = t.match(/\b([01]?\d|2[0-3]):([0-5]\d)\b/))) out.time = `${pad(+m[1])}:${m[2]}`;
    else if (/\b(morning|afternoon|evening|anytime|whenever)\b/.test(t)) out.notes.push('time is vague');
    if ((m = text.match(/\b(?:this is|i'm|i am|name is|it's)\s+([A-Z][a-z]+(?: [A-Z][a-z]+)?)/i))) out.name = m[1].replace(/\b\w/g, (c) => c.toUpperCase());
    if ((m = text.match(/\+?\d[\d ()-]{8,}\d/))) out.phone = m[0].replace(/[^\d+]/g, '');
    return out;
  }

  const SCHEMA = { service: 'string', date: 'date', time: 'time', name: 'string', phone: 'phone' };
  function validate(b, biz) {
    const errors = [];
    for (const [k, type] of Object.entries(SCHEMA)) {
      const v = b[k];
      if (v == null || v === '') { errors.push('missing ' + k); continue; }
      if (type === 'date' && !/^\d{4}-\d{2}-\d{2}$/.test(v)) errors.push('bad date');
      if (type === 'time' && !/^([01]\d|2[0-3]):[0-5]\d$/.test(v)) errors.push('bad time');
      if (type === 'phone' && !/^\+?\d{10,15}$/.test(v)) errors.push('bad phone');
    }
    if (b.service && !biz.services.some((s) => s.name === b.service)) errors.push('unknown service “' + b.service + '”');
    return errors;
  }

  function place(b, biz, booked, todayISO) {
    const svc = biz.services.find((s) => s.name === b.service);
    const dow = new Date(b.date + 'T00:00:00Z').getUTCDay();
    const hours = biz.hours[DAYS[dow]];
    if (b.date < todayISO) return { status: 'reply', reason: 'date is in the past' };
    if (!hours) return { status: 'reply', reason: `closed on ${DAYS[dow][0].toUpperCase() + DAYS[dow].slice(1)}` };
    const [open, close] = hours.map(toMin);
    const clash = (start) => booked.some((x) => x.date === b.date && start < toMin(x.time) + x.minutes && toMin(x.time) < start + svc.minutes);
    const fits = (start) => start >= open && start + svc.minutes <= close && !clash(start);
    const start = toMin(b.time);
    if (fits(start)) return { status: 'booked', slot: `${b.date} ${b.time}–${toHHMM(start + svc.minutes)}` };
    const why = start < open || start + svc.minutes > close ? 'outside opening hours' : 'slot taken';
    const slots = [];
    for (let s = open; s + svc.minutes <= close; s += 15) if (fits(s)) slots.push(s);
    const best = slots.find((s) => s >= start) ?? slots[slots.length - 1];
    if (best != null) return { status: 'offer', reason: why, slot: `${b.date} ${toHHMM(best)}–${toHHMM(best + svc.minutes)}` };
    return { status: 'reply', reason: 'no free slot that day' };
  }

  function run(messages, biz, booked, todayISO) {
    const cal = booked.slice();
    return messages.map((text) => {
      const b = extract(text, biz, todayISO);
      const errors = validate(b, biz).concat(b.notes);
      if (errors.length) return { text, booking: b, status: 'reply', reason: errors.join('; ') };
      const r = place(b, biz, cal, todayISO);
      if (r.status === 'booked') cal.push({ date: b.date, time: b.time, minutes: biz.services.find((s) => s.name === b.service).minutes });
      return Object.assign({ text, booking: b }, r);
    });
  }

  root.Booking = { extract, validate, place, run };
  if (typeof module !== 'undefined') module.exports = root.Booking;
})(typeof window !== 'undefined' ? window : globalThis);
