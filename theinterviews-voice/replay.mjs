export const fixtures = [
  {
    name: "Candidate interrupted",
    scenario: "An interviewer prompt begins while the candidate is still speaking.",
    reference: "I checked the source records",
    observed: "I checked the source records",
    expectedTurns: 1,
    observedTurns: 1,
    finalized: false,
    scoreRequested: true,
  },
  {
    name: "Pause inside an answer",
    scenario: "A short pause occurs while the candidate is thinking.",
    reference: "I compared the two results",
    observed: "I compared the two results",
    expectedTurns: 1,
    observedTurns: 2,
    finalized: true,
    scoreRequested: true,
  },
  {
    name: "Hindi-English code switch",
    scenario: "The candidate uses both languages in one completed turn.",
    reference: "मैंने logs देखे",
    observed: "मैंने log देखे",
    expectedTurns: 1,
    observedTurns: 1,
    finalized: true,
    scoreRequested: true,
  },
];

function words(text) {
  return text.normalize("NFC").trim().toLowerCase().split(/\s+/u).filter(Boolean);
}

export function evaluate(fixture) {
  const reference = words(fixture.reference);
  const observed = words(fixture.observed);
  let previous = Array.from({ length: observed.length + 1 }, (_, index) => index);

  for (const [row, word] of reference.entries()) {
    const distance = [row + 1];
    for (const [column, token] of observed.entries()) {
      distance.push(Math.min(
        previous[column + 1] + 1,
        distance[column] + 1,
        previous[column] + Number(word !== token),
      ));
    }
    previous = distance;
  }

  const wordErrors = previous[observed.length];
  return {
    wordErrors,
    referenceWords: reference.length,
    wordErrorRate: reference.length ? wordErrors / reference.length : null,
    turnPass: fixture.expectedTurns === fixture.observedTurns,
    scoringPass: fixture.finalized || !fixture.scoreRequested,
  };
}
