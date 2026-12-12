// Compare three encoders for Zulip narrow operands:
// web  = web/src/internal_url.ts encodeHashComponent (7 replacements)
// spec = https://zulip.com/api/zulip-urls as written: "URL-encoded" (read as encodeURIComponent in JS) + 4 substitutions
// server = zerver/lib/url_encoding.py: urllib.parse.quote(s, safe="") + 4 substitutions (emulated)
const webMap = new Map([["%", "."], ["!", ".21"], ["'", ".27"], ["(", ".28"], [")", ".29"], ["*", ".2A"], [".", ".2E"]]);
const web = s => encodeURIComponent(s).replaceAll(/[%!'()*.]/g, m => webMap.get(m));
const specMap = new Map([["%", "."], ["(", ".28"], [")", ".29"], [".", ".2E"]]);
const spec = s => encodeURIComponent(s).replaceAll(/[%().]/g, m => specMap.get(m));
const pyQuote = s => encodeURIComponent(s).replace(/[!'()*]/g, c => "%" + c.charCodeAt(0).toString(16).toUpperCase()); // quote(safe="") also escapes !'()*
const server = s => pyQuote(s).replaceAll(/[%().]/g, m => specMap.get(m));
const decode = s => decodeURIComponent(s.replaceAll(".", "%"));
const cases = ["design review", "v1.2 release", "Hello! (it's *done*)", "naïve café", "100% sure", "a/b?c#d", "don't panic"];
let agree = 0, differ = 0;
for (const c of cases) {
  const w = web(c), sp = spec(c), sv = server(c);
  const ok = w === sv && w === sp; ok ? agree++ : differ++;
  console.log(JSON.stringify(c).padEnd(24), "web:", w.padEnd(34), "server:", sv.padEnd(34), "spec-as-written:", sp, ok ? "" : "  <-- differs", decode(sp) === c ? "" : " (spec form does not round-trip)");
}
console.log(`cases ${cases.length}: all three agree ${agree}, spec-as-written differs ${differ}`);
