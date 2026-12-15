const D = require('./deid.js');
let pass = 0, fail = 0;
const t = (name, cond) => { if (cond) pass++; else { fail++; console.log('FAIL', name); } };

const room = `id: M-1
type: memo
date: 2026-11-03
subject: Pricing review for Northwind
From: Priya Raman
Mr. Daniel Ortiz asked for the model by Friday. Reach him at d.ortiz@northwind.example or +1 415 555 0134.
---
id: I-7
type: invoice
date: 2026-10-30
Amount: USD 12,400 billed to Northwind. Card 4111 1111 1111 1111. PAN ABCDE1234F.
---
id: T-3
type: ticket
Status: open
Customer d.ortiz@northwind.example reports login errors from 10.2.3.4.
---
id: X-9
type: spreadsheet
date: 2026-11-01
Aadhaar 1234 5678 9012 on file.`;

const recs = D.parseRoom(room);
t('parses 4 records', recs.length === 4);
t('reads ids and types', recs[0].id === 'M-1' && recs[1].type === 'invoice');
const r = D.deidentify(recs, ['Northwind']);
const byId = Object.fromEntries(r.records.map((x) => [x.id, x]));
t('email removed', !/northwind\.example/.test(byId['M-1'].redacted));
t('same email gets same token in two records', byId['M-1'].redacted.includes('[EMAIL_1]') && byId['T-3'].redacted.includes('[EMAIL_1]'));
t('phone removed', !/555 0134/.test(byId['M-1'].redacted));
t('honorific name removed', !/Daniel Ortiz/.test(byId['M-1'].redacted));
t('From: name removed, label kept', /From: \[PERSON_\d\]/.test(byId['M-1'].redacted));
t('client term removed everywhere', !/Northwind/i.test(r.records.map((x) => x.redacted).join('\n')));
t('valid card removed', !/4111 1111 1111 1111/.test(byId['I-7'].redacted));
t('PAN removed', !/ABCDE1234F/.test(byId['I-7'].redacted));
t('IP removed', !/10\.2\.3\.4/.test(byId['T-3'].redacted));
t('aadhaar removed', !/1234 5678 9012/.test(byId['X-9'].redacted));
t('amount kept (useful data stays)', /USD 12,400/.test(byId['I-7'].redacted));
t('memo and invoice release', byId['M-1'].verdict === 'release' && byId['I-7'].verdict === 'release');
t('ticket without date is held', byId['T-3'].verdict === 'hold' && /missing date/.test(byId['T-3'].reasons.join()));
t('unknown type is held', byId['X-9'].verdict === 'hold' && /unknown record type/.test(byId['X-9'].reasons.join()));
t('re-scan of every output is clean', r.records.every((x) => D.rescan(x.redacted).length === 0));
t('non-Luhn 16-digit order number is kept', /9999 0000 1111 2222/.test(D.deidentify(D.parseRoom('type: memo\ndate: 2026-01-01\nsubject: x\nOrder 9999 0000 1111 2222'), []).records[0].redacted));
console.log(`pass ${pass}, fail ${fail}`);
process.exitCode = fail ? 1 : 0;
