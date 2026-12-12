// Nid (IPFS Kubo CIDv1, `ipfs add --cid-version=1`: raw leaves, 256 KiB chunks, balanced DAG, 174 links/node)
const CHUNK = 262144, MAXLINKS = 174;
function varint(n){const o=[];while(n>=0x80){o.push((n&0x7f)|0x80);n=Math.floor(n/128);}o.push(n);return o;}
function cat(...a){let n=0;for(const x of a)n+=x.length;const o=new Uint8Array(n);let i=0;for(const x of a){o.set(x,i);i+=x.length;}return o;}
function field(num,wire,payload){return wire===0?Uint8Array.from([...varint(num<<3|0),...varint(payload)]):cat(Uint8Array.from([...varint(num<<3|2),...varint(payload.length)]),payload);}
const B32='abcdefghijklmnopqrstuvwxyz234567';
function base32(b){let bits=0,v=0,s='';for(const x of b){v=(v<<8)|x;bits+=8;while(bits>=5){s+=B32[(v>>>(bits-5))&31];bits-=5;}}if(bits>0)s+=B32[(v<<(5-bits))&31];return s;}
async function sha256(sub,b){return new Uint8Array(await sub.digest('SHA-256',b));}
function cidBytes(codec,digest){return cat(Uint8Array.from([1,...varint(codec),0x12,0x20]),digest);}
const cidStr=b=>'b'+base32(b);
async function nid(bytes,sub){
  sub=sub||globalThis.crypto.subtle;
  if(bytes.length<=CHUNK){const c=cidBytes(0x55,await sha256(sub,bytes));return {nid:cidStr(c),kind:'raw',chunks:1};}
  // leaves
  let level=[];
  for(let o=0;o<bytes.length;o+=CHUNK){const ch=bytes.subarray(o,Math.min(o+CHUNK,bytes.length));level.push({cid:cidBytes(0x55,await sha256(sub,ch)),size:ch.length,tsize:ch.length});}
  const chunks=level.length;
  while(level.length>1){
    const next=[];
    for(let i=0;i<level.length;i+=MAXLINKS){
      const kids=level.slice(i,i+MAXLINKS);
      const filesize=kids.reduce((a,k)=>a+k.size,0);
      let ufs=cat(field(1,0,2),field(3,0,filesize));
      for(const k of kids) ufs=cat(ufs,field(4,0,k.size));
      let node=new Uint8Array(0);
      for(const k of kids){const link=cat(field(1,2,k.cid),field(2,2,new Uint8Array(0)),field(3,0,k.tsize));node=cat(node,field(2,2,link));}
      node=cat(node,field(1,2,ufs));
      next.push({cid:cidBytes(0x70,await sha256(sub,node)),size:filesize,tsize:node.length+kids.reduce((a,k)=>a+k.tsize,0)});
    }
    level=next;
  }
  return {nid:cidStr(level[0].cid),kind:'dag-pb',chunks};
}
if(typeof module!=='undefined')module.exports={nid,base32};
