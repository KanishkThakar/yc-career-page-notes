// node check-live.js  -> fetches versableai.com sitemap + pages, prints pass/fail per URL
const {checkSitemap}=require('./sitemapcheck.js');
const O='https://versableai.com';
const get=u=>fetch(u,{headers:{'user-agent':'Mozilla/5.0'}}).then(r=>r.text());
(async()=>{
  const xml=await get(O+'/sitemap.xml');
  const entries=[...xml.matchAll(/<url>([\s\S]*?)<\/url>/g)].map(m=>({loc:(m[1].match(/<loc>(.*?)<\/loc>/)||[])[1],lastmod:(m[1].match(/<lastmod>(.*?)<\/lastmod>/)||[])[1]}));
  const home=await get(O+'/');
  const nav=[...new Set([...home.matchAll(/href="(\/[a-z0-9-\/]*)"/g)].map(m=>O+m[1]).filter(u=>!u.includes('/_next/')&&!u.includes('favicon')))];
  const urls=[...new Set([...entries.map(e=>e.loc),...nav])];
  const pages=[];
  for(const url of urls){
    const h=await get(url);
    const meta=n=>(h.match(new RegExp(`property="${n}" content="([^"]+)"`))||[])[1];
    const robots=(h.match(/name="robots" content="([^"]+)"/)||[])[1]||'';
    const linked=[...h.matchAll(/((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2}, 20\d\d)/g)].map(m=>new Date(m[1]+' UTC').toISOString());
    pages.push({url,indexable:!/noindex/.test(robots),published:meta('article:published_time'),modified:meta('article:modified_time'),linkedPostDates:linked});
  }
  // homepage links a dated case study; use the linked post's own date
  const hp=pages.find(p=>p.url===O+'/'); const cs=pages.find(p=>p.url.endsWith('/jegs-case-study/')); if(hp&&cs) hp.linkedPostDates.push(cs.published);
  const issues=checkSitemap(entries,pages);
  const bad=new Set(issues.map(i=>i.url));
  console.log(new Date().toISOString(),'sitemap entries',entries.length,'pages checked',pages.length);
  for(const p of pages) console.log(bad.has(p.url)?'FAIL':'pass',p.url,issues.filter(i=>i.url===p.url).map(i=>i.rule+': '+i.msg).join(' | '));
  console.log(`pass ${pages.length-bad.size}, fail ${bad.size}`);
})();
