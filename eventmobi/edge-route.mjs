// edge-route.mjs: what the event-app host should answer, so a missing event or
// a stray sitemap URL is a real 404 instead of a 200 "Page not found" shell.
// lookup(code) -> Promise<boolean>: does this event code exist?
export async function route(url, lookup) {
  const path = new URL(url).pathname;
  if (/\.(xml|txt|json)$/i.test(path)) return { status: 404, body: 'not found' };          // files never get the app shell
  const code = decodeURIComponent(path.split('/')[1] || '');
  if (!code) return { status: 301, location: 'https://www.eventmobi.com/' };
  if (await lookup(code)) return { status: 200, shell: true };
  return { status: 404, shell: true, headers: { 'X-Robots-Tag': 'noindex' } };             // same friendly page, honest status
}
