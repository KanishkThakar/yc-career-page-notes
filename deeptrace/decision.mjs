export function decision(upstream, release) {
  if (upstream && release) {
    return "Conflicting evidence. Compare observation windows and route IDs before recommending a change.";
  }
  if (upstream) {
    return "Upstream failure is better supported. Confirm dependency ownership and leave the release unchanged while the upstream path is investigated.";
  }
  if (release) {
    return "Canary regression is better supported. Recommend pausing or rolling back the canary for human approval, then compare the same routes again.";
  }
  return "Evidence is insufficient. Request a stable-versus-canary comparison and an independent inventory health check.";
}
