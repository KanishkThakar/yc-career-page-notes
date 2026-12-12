// Usage: curl -s https://atrisa.ai/lib/atrisa-demo.js | node check-demo.js
const M = require('./model.js');
let src = ''; process.stdin.on('data', (d) => (src += d)).on('end', () => {
  const lines = src.split('\n').map((l, i) => [i + 1, l]).filter(([, l]) => /Cc[^'"]*pF[^'"]*MHz/.test(l));
  let fail = 0;
  for (const [n, l] of lines) {
    const text = (l.match(/'([^']*)'/) || [, l])[1];
    const r = M.checkClaim(text);
    if (!r.ok) fail++;
    console.log(`${r.ok ? 'PASS' : 'FAIL'} line ${n}: ${text}${r.ok ? '' : '  -> ' + (r.issues || [r.reason]).join('; ')}`);
  }
  console.log(`${lines.length} claims checked, ${fail} failing`); process.exit(fail ? 1 : 0);
});
