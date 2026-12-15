// forks.mjs: per-call forked-audio budget, using only rules stated on Twilio's
// Voice docs pages (Media Streams, <Stream>, <Siprec>, <Transcription>, AMD), 16 Dec 2026.
export const LIMIT = 4; // "a maximum of four forked streams allowed per call"
const TRACK_COST = { inbound_track: 1, outbound_track: 1, both_tracks: 2 };
export const DEFAULT_TRACK = { Stream: 'inbound_track', Siprec: 'inbound_track', Transcription: 'both_tracks' };
export function forkCost(noun, track) {
  const t = track || DEFAULT_TRACK[noun];
  if (!(t in TRACK_COST)) throw new Error(`unknown track "${t}" on <${noun}>`);
  return TRACK_COST[t];
}
// items: [{noun:'Stream'|'Siprec'|'Transcription', track?}], asyncAmd: boolean
export function budget(items, asyncAmd = false) {
  let used = asyncAmd ? 1 : 0; // Async AMD uses one fork while analyzing; sync AMD uses none
  const rows = [];
  if (asyncAmd) rows.push({ what: 'Async AMD (while analyzing)', cost: 1, total: 1, started: true });
  for (const it of items) {
    const cost = forkCost(it.noun, it.track);
    const started = used + cost <= LIMIT; // "If starting a Stream would exceed the limit, Twilio doesn't start it"
    if (started) used += cost;
    rows.push({ what: `<Start><${it.noun}${it.track ? ` track="${it.track}"` : ''}>`, cost, total: used, started });
  }
  return { used, rows, refused: rows.filter(r => !r.started) };
}
