const { Server, Device } = require('./checkin.js');
let pass = 0, fail = 0; const t = (n, ok) => ok ? pass++ : (fail++, console.log('FAIL', n));
function rng(s) { return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
// deterministic cases
let S = new Server(), A = new Device('A'), B = new Device('B');
A.online = false; B.online = false;
A.checkin('x', 10); B.checkin('x', 12);
A.online = B.online = true;
const always = () => ({ delivered: true, ackLost: false });
B.flush(S, always); A.flush(S, always);
t('two devices, one badge', S.badges === 1);
t('earlier check-in wins the record', S.state.get('x').device === 'A');
t('both outboxes drained', A.outbox.length === 0 && B.outbox.length === 0);
t('naive count would print 2', A.localBadges + B.localBadges === 2);
S = new Server(); A = new Device('A');
A.checkin('y', 1);
A.flush(S, () => ({ delivered: true, ackLost: true }));
t('ack lost keeps op queued', A.outbox.length === 1 && S.badges === 1);
A.flush(S, always);
t('resend is a no-op on the server', S.badges === 1 && S.seen.size === 1 && S.log.length === 1);
t('outbox empty after resend', A.outbox.length === 0);
S = new Server(); A = new Device('A'); A.checkin('z', 1); A.online = false;
t('offline flush sends nothing', A.flush(S, always) === 0 && S.badges === 0);
// randomized: 3 devices, 300 attendees, lossy network, devices toggle offline
let ok = 0;
for (let k = 0; k < 200; k++) {
  const r = rng(k + 1), srv = new Server(), devs = ['A', 'B', 'C'].map(n => new Device(n)), want = new Set();
  for (let i = 0; i < 400; i++) {
    const d = devs[Math.floor(r() * 3)], id = 'a' + Math.floor(r() * 300);
    if (r() < 0.1) d.online = !d.online;
    if (d.checkin(id, i)) want.add(id);
    d.flush(srv, () => ({ delivered: r() > 0.3, ackLost: r() < 0.2 }));
  }
  devs.forEach(d => d.online = true);
  for (let i = 0; i < 50; i++) devs.forEach(d => d.flush(srv, () => ({ delivered: r() > 0.3, ackLost: r() < 0.2 })));
  devs.forEach(d => d.flush(srv, always));
  const allIn = [...want].every(id => srv.state.get(id) && srv.state.get(id).in);
  if (srv.badges === want.size && allIn && devs.every(d => d.outbox.length === 0)) ok++;
}
t('200 random sessions: one badge per attendee, nothing lost', ok === 200);
console.log(`pass ${pass}, fail ${fail}`); process.exit(fail ? 1 : 0);
