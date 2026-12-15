// checkin.js: offline-first check-in sync. Devices queue ops locally; the server
// applies each opId once and lets the earliest check-in win, so one badge per attendee.
function Server() { this.seen = new Set(); this.state = new Map(); this.badges = 0; this.log = []; }
Server.prototype.apply = function (op) {
  if (this.seen.has(op.opId)) return { opId: op.opId, status: 'duplicate' };
  this.seen.add(op.opId);
  const cur = this.state.get(op.attendeeId);
  let res;
  if (op.type === 'checkin') {
    if (!cur || !cur.in) { this.state.set(op.attendeeId, { in: true, at: op.clientTs, device: op.device }); this.badges++; res = 'checked_in'; }
    else if (op.clientTs < cur.at) { cur.device = op.device; cur.at = op.clientTs; res = 'earlier_wins'; }
    else res = 'already_in';
  } else if (op.type === 'undo') {
    if (cur && cur.in && cur.device === op.device) { cur.in = false; this.badges--; res = 'undone'; }
    else res = 'undo_ignored';
  }
  this.log.push([op.opId, res]);
  return { opId: op.opId, status: res, state: this.state.get(op.attendeeId) };
};
let seq = 0;
function Device(name) { this.name = name; this.outbox = []; this.local = new Map(); this.online = true; this.localBadges = 0; }
Device.prototype.checkin = function (attendeeId, ts) {
  if (this.local.get(attendeeId)) return null;
  this.local.set(attendeeId, true); this.localBadges++;
  const op = { opId: this.name + '-' + (++seq), attendeeId, type: 'checkin', clientTs: ts, device: this.name };
  this.outbox.push(op); return op;
};
// net(op) -> {delivered: bool, ackLost: bool}; returns number of ops acknowledged
Device.prototype.flush = function (server, net) {
  if (!this.online) return 0;
  let acked = 0; const keep = [];
  for (const op of this.outbox) {
    const n = net(op);
    if (!n.delivered) { keep.push(op); continue; }
    const r = server.apply(op);
    if (n.ackLost) { keep.push(op); continue; }   // server applied it, device will resend; opId makes that safe
    acked++;
    if (r.state) this.local.set(op.attendeeId, r.state.in);
  }
  this.outbox = keep; return acked;
};
if (typeof module !== 'undefined') module.exports = { Server, Device };
