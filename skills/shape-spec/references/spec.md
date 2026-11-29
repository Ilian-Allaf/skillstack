# Spec

Synthesize what the interview settled in the draft. When editing a spec in place, preserve existing case ids and technical decisions. Update the parts affected by the new product decision.

## Before writing

1. Use the subagent's findings on the code the spec touches. If the conversation settled the decisions without a code review, have a subagent read the area first. Consult the repo glossary and the ADRs of the area, and use the glossary's terms throughout.
2. Draft the seams the feature will be tested at. Prefer existing seams and use as few as possible at the highest level. Use the journeys' surfaces as their seams and list only those beyond them, such as a library's API.
3. Look up the drivers and formal checks of the area as [proof.md](../../constitution/references/proof.md#drivers-and-formal-checks) says, stale or not. For a touched surface with no driver, ask the user for what only they can give, the account, the access, and where the secret lives. Record the access in `~/.agents/projects/<project>/access/<app>.md` and keep the secret in its store. The means of proof stay out of the spec.

## Template

Publish it to the issue tracker, labeled `spec`.

```markdown
## Problem
The user's problem, from the user's side.

## Solution
The solution, from the user's side.

## Done when
The observable condition that says the whole spec is delivered, agreed with the user in the grill: a command, a test, or an app journey that answers yes or no. `ship` takes it as the task's `done_when`.

## User stories
S1. As a <actor>, I want <feature>, so that <benefit>.
   Journey: on <surface>, <steps>, then <the result the user expects>.
(A long list that covers every part of the feature, edge cases included. Every story has its journey, confirmed with the user.)

## Promises
- **P1. <what must never break, in one product sentence>.** Harm: <what the user loses when it breaks>.
(Each one confirmed with the user. Write "none" when the grill found none.)

## Visual targets
Only for a heavy visual change; otherwise "none".
Design mode: <follow, extend, or break away>, because <reason>.
- **V1. <screen and state, such as the empty inbox>.** Still, at <the widths of the UI rules, or others>. Captures: <their files in the project folder's `targets/`, and a link when the tracker hosts them>. Serves: <S1>.
- **V2. <what moves, such as a card opening>.** Motion, at <a width>. Recording: <its file, as for captures>. Effects: <its effect list, one line each: the trigger, what moves, the duration, the easing, the direction>. Serves: <S1>.
Checks: <the measured checks of the UI rules this design takes, with any threshold the user set>.
Banned: <the generic defaults this design must not use, and the user's own bans>.
(Each target confirmed with the user, who picked it from the prototypes.)

## Not verifiable
What no run can prove, and why, agreed in the grill. Write "nothing" when everything can be.

## Seams
The public interfaces the tests will use beyond the journeys' surfaces, agreed with the user.

## Decisions
The product decisions the grill settled that the stories do not show, such as a rule, a limit, or a policy. Link an ADR if the decision rests on one.
No file paths and no code: they go stale. Exception: a snippet from a prototype that pins a decision better than prose (a state machine, a type, a schema), trimmed to the decision.

## Technical decisions
None: the shape is left to the builder.
(`shape-architecture` replaces this section when the user shapes the architecture. A decision on the shape of the code that the user stated in the grill goes here already, as its [decisions.md](../../shape-architecture/references/decisions.md) shapes one, without a Grounded on line, so `ship` builds within it.)

## Testing decisions
What a good test is here (external behavior only), which modules get tests, and the existing tests to copy.

## Out of scope
What this spec will not do.
```

## From spec to proof

Each journey, promise, and visual target becomes a case in `frame` (see [coverage.md](../../constitution/references/coverage.md)), so the coverage table of the final PR answers the spec story by story and promise by promise. The template numbers them, `S1`, `S2` for stories, `P1`, `P2` for promises, and `V1`, `V2` for visual targets, so the evidence record names each one; technical decisions are numbered `D1`, `D2`, but they bind the design and are no case. A second journey of a story takes the next letter, `S1b`. A journey, a promise, or a visual target no case covers goes under Not verified.
