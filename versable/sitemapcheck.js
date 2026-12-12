// Sitemap date + coverage check. Pure functions shared by the page demo and Node tests.
function day(s){ return s ? String(s).slice(0,10) : null; }
// pages: [{url, inSitemap, lastmod, published, modified, linkedPostDates:[...], indexable}]
function checkSitemap(entries, pages){
  const out=[]; const byUrl=new Map(entries.map(e=>[e.loc,e]));
  const stamps={}; entries.forEach(e=>{ if(e.lastmod && e.lastmod.length>10) (stamps[e.lastmod]=stamps[e.lastmod]||[]).push(e.loc); });
  for(const p of pages){
    const e=byUrl.get(p.url);
    if(!e){ if(p.indexable) out.push({url:p.url,rule:'missing',msg:'Indexable, linked from the nav, not in sitemap.xml'}); continue; }
    const lm=day(e.lastmod); const truth=day(p.modified||p.published);
    if(truth && lm!==truth) out.push({url:p.url,rule:'post-date',msg:`lastmod ${lm} but the page says modified ${truth}`});
    const newest=(p.linkedPostDates||[]).map(day).sort().pop();
    if(!truth && newest && lm<newest) out.push({url:p.url,rule:'older-than-content',msg:`lastmod ${lm} but the page shows a post dated ${newest}`});
    if(e.lastmod && stamps[e.lastmod] && stamps[e.lastmod].length>2) out.push({url:p.url,rule:'build-stamp',msg:`lastmod ${e.lastmod} is shared by ${stamps[e.lastmod].length} URLs to the millisecond`});
  }
  return out;
}
// The fix: derive lastmod from content, never from build time.
function buildEntries(staticPages, posts){
  const iso=d=>day(d);
  const newestPost=posts.map(p=>iso(p.modified||p.published)).sort().pop();
  const e=[];
  for(const s of staticPages){
    if(s.noindex) continue;
    let lm=iso(s.updated);
    if(s.listsPosts && newestPost && (!lm || newestPost>lm)) lm=newestPost;
    e.push({loc:s.url,lastmod:lm});
  }
  for(const p of posts) e.push({loc:p.url,lastmod:iso(p.modified||p.published)});
  return e;
}
if(typeof module!=='undefined') module.exports={checkSitemap,buildEntries,day};
