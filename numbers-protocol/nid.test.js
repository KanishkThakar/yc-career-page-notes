const fs=require('fs'),{nid}=require('./nid.js');
const dir=process.argv[2];let pass=0,fail=0;
(async()=>{for(const f of fs.readdirSync(dir).filter(f=>f.endsWith('.bin'))){const b=new Uint8Array(fs.readFileSync(dir+'/'+f));if(!b.length)continue;const want=f.replace('.bin','');const r=await nid(b);const ok=r.nid===want;ok?pass++:fail++;console.log(ok?'PASS':'FAIL',want,'got',r.nid,r.kind,b.length+' bytes',r.chunks+' chunk(s)');}
console.log(`pass ${pass}, fail ${fail}`);process.exit(fail?1:0)})();
