// One list of site-wide rules. Every named crawler group inherits it.
const LOCALES = ['', '/de-de', '/es', '/fr-fr', '/it-it', '/ja-jp', '/ko-kr', '/pt-br'];
export const SITE_DISALLOW = [
  ...LOCALES.map((l) => `${l}/search/`),
  '/api/',
  ...LOCALES.map((l) => `${l}/exp/`),
];
export const AI_BOTS = ['GPTBot', 'ChatGPT-User', 'OAI-SearchBot', 'ClaudeBot', 'Claude-Web', 'anthropic-ai',
  'Applebot-Extended', 'Bytespider', 'CCBot', 'cohere-ai', 'Diffbot', 'FacebookBot', 'Google-Extended',
  'ImagesiftBot', 'PerplexityBot', 'omgili', 'omgilibot'];
export const groups = [
  { userAgent: ['*'], disallow: SITE_DISALLOW },
  // A crawler that matches this group ignores the * group (RFC 9309, 2.2.1), so repeat the site rules here.
  { userAgent: AI_BOTS, disallow: [...SITE_DISALLOW, '/resources/it-revolution/'] },
];
export function render(gs) {
  return gs.map((g) => [...g.userAgent.map((u) => `User-agent: ${u}`), ...g.disallow.map((d) => `Disallow: ${d}`)].join('\n')).join('\n\n') + '\n';
}
