import assert from 'node:assert/strict';
import test from 'node:test';

function parseCoverLetter(value) {
  if (value === undefined || value === null) return null;
  if (typeof value !== 'string' || value.length > 5000) {
    throw new Error('Invalid cover letter');
  }
  return value.trim() || null;
}

test('missing, null and blank fields normalize to null', () => {
  for (const value of [undefined, null, '', '  ']) {
    assert.equal(parseCoverLetter(value), null);
  }
});

test('preserve content at the stated boundary', () => {
  assert.equal(parseCoverLetter('  sample  '), 'sample');
  assert.equal(parseCoverLetter('A'.repeat(5000)).length, 5000);
});

test('reject oversized and unexpected input', () => {
  for (const value of ['A'.repeat(5001), 42, {}]) {
    assert.throws(() => parseCoverLetter(value), /Invalid cover letter/);
  }
});
