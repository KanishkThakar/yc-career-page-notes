// Drop-in replacement for formatPlace() in the /careers jobs board script.
// Keeps the region when a remote role is limited to one ("Remote · India").
function formatPlace(j) {
  var loc = (j.location || '').replace(/^Remote\s*\|\s*/i, '').trim();
  var remote = j.isRemote || j.workplaceType === 'Remote';
  if (remote) return loc && !/^(remote|global|anywhere)$/i.test(loc) ? 'Remote · ' + loc : 'Remote';
  if (j.workplaceType === 'Hybrid') return loc ? 'Hybrid · ' + loc : 'Hybrid';
  return loc;
}
if (typeof module !== 'undefined') module.exports = { formatPlace };
