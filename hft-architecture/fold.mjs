export function splitFold(observations, cutoff, horizon) {
  const training = [];
  const purged = [];
  const validation = [];

  for (const timestamp of observations) {
    if (timestamp >= cutoff) {
      validation.push(timestamp);
    } else if (timestamp + horizon >= cutoff) {
      purged.push(timestamp);
    } else {
      training.push(timestamp);
    }
  }
  return { training, purged, validation };
}
