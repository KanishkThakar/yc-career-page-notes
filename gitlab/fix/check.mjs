import { gaps } from './robots-match.mjs';
let t = ''; for await (const c of process.stdin) t += c;
const g = gaps(t); const paths = [...new Set(g.map((x) => x.path))];
console.log(`${paths.length} path(s) blocked for * but open to ${new Set(g.map((x) => x.ua)).size} named crawler(s)`); paths.forEach((p) => console.log('  ' + p));
process.exit(paths.length ? 1 : 0);
