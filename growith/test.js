const B = require('./booking.js');
let pass = 0, fail = 0;
const t = (n, c) => { if (c) pass++; else { fail++; console.log('FAIL', n); } };
const biz = {
  services: [
    { name: 'Haircut', minutes: 30, aka: ['cut', 'trim my hair'] },
    { name: 'Color', minutes: 90, aka: ['colour', 'highlights', 'dye'] },
    { name: 'Beard trim', minutes: 15, aka: ['beard'] }
  ],
  hours: { tuesday: ['09:00', '18:00'], wednesday: ['09:00', '18:00'], thursday: ['09:00', '18:00'], friday: ['09:00', '19:00'], saturday: ['09:00', '16:00'] }
};
const today = '2026-12-16'; // Wednesday
const booked = [{ date: '2026-12-17', time: '15:00', minutes: 30 }];

let e = B.extract("Hi, this is Maria Lopez, can I get a haircut tomorrow at 3pm? 214-555-0199", biz, today);
t('service', e.service === 'Haircut'); t('tomorrow', e.date === '2026-12-17'); t('3pm', e.time === '15:00');
t('name', e.name === 'Maria Lopez'); t('phone digits', e.phone === '2145550199');
t('taken slot gets next free offer', B.place(e, biz, booked, today).status === 'offer' && /15:30/.test(B.place(e, biz, booked, today).slot));
e = B.extract("I'm Dev. Highlights on Friday 10:30 please, +1 469 555 0142", biz, today);
t('aka maps to Color', e.service === 'Color'); t('weekday', e.date === '2026-12-18'); t('24h time', e.time === '10:30');
t('free slot books', B.place(e, biz, booked, today).status === 'booked');
t('closed Monday', B.place({ service: 'Haircut', date: '2026-12-21', time: '10:00' }, biz, booked, today).reason === 'closed on Monday');
t('past date', B.place({ service: 'Haircut', date: '2026-12-01', time: '10:00' }, biz, booked, today).reason === 'date is in the past');
t('runs past closing → offer earlier', B.place({ service: 'Color', date: '2026-12-19', time: '15:30' }, biz, [], today).status === 'offer');
t('missing phone is a reply, not a guess', B.validate({ service: 'Haircut', date: '2026-12-17', time: '10:00', name: 'A' }, biz).includes('missing phone'));
t('unknown service rejected', B.validate({ service: 'Massage', date: '2026-12-17', time: '10:00', name: 'A', phone: '2145550199' }, biz)[0].startsWith('unknown service'));
t('vague time asks', B.run(["This is Sam, beard tomorrow morning? 972 555 0101"], biz, [], today)[0].reason.includes('time is vague'));
t('two services asks', B.run(["This is Kim, haircut and beard friday 2pm 972 555 0102"], biz, [], today)[0].reason.includes('more than one service'));
t('month-day date', B.extract("Dec 23 at 11am", biz, today).date === '2026-12-23');
const r = B.run(["This is Ann, haircut tomorrow 4pm 972 555 0103", "This is Bo, haircut tomorrow 4pm 972 555 0104"], biz, [], today);
t('second request sees first booking', r[0].status === 'booked' && r[1].status === 'offer');
console.log(`pass ${pass}, fail ${fail}`);
process.exitCode = fail ? 1 : 0;
