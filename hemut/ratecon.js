// Rate confirmation text -> draft order, with every field traced to its line and a review list.
function parseRateCon(text) {
  const lines = String(text).split(/\r?\n/);
  const find = (re) => { for (let i = 0; i < lines.length; i++) { const m = lines[i].match(re); if (m) return { value: m[1].trim(), line: i + 1 }; } return null; };
  const money = (s) => (s == null ? null : Math.round(parseFloat(String(s).replace(/[$,\s]/g, '')) * 100));
  const stop = (label) => {
    const i = lines.findIndex((l) => new RegExp('^\\s*' + label + '\\b', 'i').test(l));
    if (i < 0) return null;
    const block = lines.slice(i, i + 5).join('\n');
    const when = block.match(/(\d{1,2}\/\d{1,2}\/\d{4})(?:\s+(\d{1,2}:\d{2}))?/);
    const addr = lines.slice(i + 1, i + 4).find((l) => /,\s*[A-Z]{2}\s+\d{5}/.test(l));
    const name = (lines[i].split(/:\s*/)[1] || '').trim();
    return { name, address: addr ? addr.trim() : null, date: when ? when[1] : null, time: when && when[2] ? when[2] : null, line: i + 1 };
  };
  const o = {
    loadNumber: find(/(?:load|ref(?:erence)?|order)\s*(?:#|no\.?|number)\s*:?\s*([A-Z0-9-]+)/i),
    broker: find(/^\s*broker\s*:\s*(.+)$/i),
    mc: find(/\bMC\s*#?\s*:?\s*(\d{5,8})\b/i),
    equipment: find(/equipment\s*:\s*(.+)$/i),
    weight: find(/weight\s*:\s*([\d,]+)\s*(?:lbs?)?/i),
    lineHaul: find(/line\s*haul\s*:?\s*\$?\s*([\d,]+(?:\.\d{2})?)/i),
    fuel: find(/fuel(?:\s*surcharge)?\s*:?\s*\$?\s*([\d,]+(?:\.\d{2})?)/i),
    accessorials: find(/(?:detention|lumper|accessorials?)\s*:?\s*\$?\s*([\d,]+(?:\.\d{2})?)/i),
    total: find(/total(?:\s*(?:rate|pay|carrier pay))?\s*:?\s*\$?\s*([\d,]+(?:\.\d{2})?)/i),
    pickup: stop('pick\\s*-?up|shipper'),
    delivery: stop('deliver(?:y)?|consignee'),
  };
  const review = [];
  for (const k of ['loadNumber', 'broker', 'mc', 'equipment', 'total']) if (!o[k]) review.push({ field: k, why: 'not found' });
  for (const k of ['pickup', 'delivery']) {
    if (!o[k]) review.push({ field: k, why: 'stop not found' });
    else { if (!o[k].address) review.push({ field: k, why: 'no address with state and ZIP', line: o[k].line }); if (!o[k].date) review.push({ field: k, why: 'no date', line: o[k].line }); }
  }
  const lh = money(o.lineHaul?.value), fs = money(o.fuel?.value) || 0, ac = money(o.accessorials?.value) || 0, tot = money(o.total?.value);
  if (lh != null && tot != null && lh + fs + ac !== tot) review.push({ field: 'total', why: `line items add to $${((lh + fs + ac) / 100).toFixed(2)}, total says $${(tot / 100).toFixed(2)}`, line: o.total.line });
  if (o.pickup?.date && o.delivery?.date) {
    const d = (s) => { const [m, dd, y] = s.split('/').map(Number); return new Date(y, m - 1, dd).getTime(); };
    if (d(o.delivery.date) < d(o.pickup.date)) review.push({ field: 'delivery', why: 'delivery date is before pickup', line: o.delivery.line });
  }
  const w = o.weight ? parseInt(o.weight.value.replace(/,/g, ''), 10) : null;
  if (w != null && w > 45000) review.push({ field: 'weight', why: `${w.toLocaleString('en-US')} lbs is above a typical 45,000 lb van/reefer limit`, line: o.weight.line });
  const order = {
    load_number: o.loadNumber?.value ?? null, broker: o.broker?.value ?? null, broker_mc: o.mc?.value ?? null,
    equipment: o.equipment?.value ?? null, weight_lbs: w,
    pickup: o.pickup && { name: o.pickup.name, address: o.pickup.address, date: o.pickup.date, time: o.pickup.time },
    delivery: o.delivery && { name: o.delivery.name, address: o.delivery.address, date: o.delivery.date, time: o.delivery.time },
    pay_cents: { line_haul: lh, fuel: fs, accessorials: ac, total: tot },
    status: review.length ? 'needs_review' : 'draft',
  };
  return { order, review, sources: o };
}
// IFTA member jurisdictions: 48 contiguous U.S. states + 10 Canadian provinces.
const IFTA_US = ['AL','AZ','AR','CA','CO','CT','DE','FL','GA','ID','IL','IN','IA','KS','KY','LA','ME','MD','MA','MI','MN','MS','MO','MT','NE','NV','NH','NJ','NM','NY','NC','ND','OH','OK','OR','PA','RI','SC','SD','TN','TX','UT','VT','VA','WA','WV','WI','WY'];
const IFTA_CA = ['AB','BC','MB','NB','NL','NS','ON','PE','QC','SK'];
if (typeof module !== 'undefined') module.exports = { parseRateCon, IFTA_US, IFTA_CA };
