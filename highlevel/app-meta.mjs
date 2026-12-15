// Edge step for marketplace.gohighlevel.com: give each app page its own
// <title>, description, og tags and canonical before the SPA loads,
// and return 404 for app IDs that don't exist.
const APP_PATH = /^\/integration\/([a-f0-9]{24})(?:\/versions\/([a-f0-9]{24}))?\/?$/;
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

export function routeFor(pathname) {
  const m = pathname.match(APP_PATH);
  return m ? { appId: m[1], versionId: m[2] || m[1] } : null;
}

// shell: the static index.html; app: {name, tagline, iconUrl} or null
export function renderAppShell(shell, pathname, app, origin = 'https://marketplace.gohighlevel.com') {
  const r = routeFor(pathname);
  if (!r) return { status: 200, html: shell };            // not an app page: unchanged
  if (!app) return { status: 404, html: shell.replace(/(<meta[^>]*name="robots"[^>]*content=")[^"]*(")/, '$1noindex$2') };
  const url = `${origin}/integration/${r.appId}/versions/${r.versionId}`;
  const title = `${app.name} | HighLevel App Marketplace`;
  const desc = (app.tagline || '').slice(0, 155);
  const head = [
    `<link rel="canonical" href="${esc(url)}">`,
    `<meta property="og:url" content="${esc(url)}">`,
    app.iconUrl ? `<meta property="og:image" content="${esc(app.iconUrl)}">` : '',
  ].join('');
  let html = shell
    .replace(/(<title[^>]*>)[^<]*(<\/title>)/, `$1${esc(title)}$2`)
    .replace(/(<meta[^>]*name="description"[^>]*content=")[^"]*(")/, `$1${esc(desc)}$2`)
    .replace(/(<meta[^>]*property="og:title"[^>]*content=")[^"]*(")/, `$1${esc(title)}$2`)
    .replace(/(<meta[^>]*property="og:description"[^>]*content=")[^"]*(")/, `$1${esc(desc)}$2`)
    .replace('</head>', head + '</head>');
  return { status: 200, html };
}
