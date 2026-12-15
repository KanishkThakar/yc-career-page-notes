// Same logic as the Rails helper sketch on the page, in JS so it can be tested here.
export function hreflangLinks(article, all, urlFor) {
  if (!article.group) return [];
  const sibs = all.filter(a => a.group === article.group && a.published);
  if (sibs.length < 2) return [];
  const links = sibs.map(a => ({ hreflang: a.locale.replace('_', '-'), href: urlFor(a) }));
  const en = sibs.find(a => a.locale === 'en');
  if (en) links.push({ hreflang: 'x-default', href: urlFor(en) });
  return links;
}
