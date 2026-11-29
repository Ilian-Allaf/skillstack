# Domain model

The repo's own words for its domain, kept while you design, so the next agent reads one term per idea in the code, the spec, and the PRs.

## Files in the project folder

```text
~/.agents/projects/<project>/glossary.md          the domain terms of the repo
~/.agents/projects/<project>/adr/0001-<slug>.md   one file per decision worth recording
```

When the team keeps its glossary or its ADRs in the repo, these entries are routes to them, as [target-repo.md](../../constitution/references/target-repo.md) describes: read and edit the team's files. A repo with several contexts keeps a map of its glossaries, each with its own ADRs; `glossary.md` is that map, or routes to it. Create files only when you have something to write.

The glossary holds terms and nothing else: no implementation details, no spec, no scratch notes. Each entry: the term, its meaning in one or two sentences, and the words to avoid for it.

## While you design

- **Challenge against the glossary.** When the user uses a term that conflicts with the repo glossary, say so at once: "Your glossary defines cancellation as X, but you seem to mean Y. Which is it?"
- **Sharpen fuzzy words.** For an overloaded word, propose one precise term: "By account, do you mean the Customer or the User?"
- **Test with scenarios.** Invent concrete edge cases that force the boundaries between concepts.
- **Check against the code.** When the user says how something works, use the subagent's findings to surface any contradiction with the code.
- **Write as you go.** When a term is settled, update the repo glossary right then. In the project folder, write it in place. In a file the team shares, write it on a docs branch of its own: the glossary and the ADRs land through one docs PR, linked from the spec, which the user merges like any other.

## ADRs, sparingly

Default to no ADR. Apply `encode-lessons-in-structure` to the intended implementation, including its types, names, constraints, and tests. Code that has yet to be written still counts. Record product behavior in the spec as decisions, journeys, or promises. Record a code shape the user settles under Technical decisions. A check goes to `add-guardrail` when it should guard a class of mistakes.

Before offering an ADR, name the specific fact or reason a maintainer would still need after reading that code and its tests, and what costly mistake they could make without it. Offer one only when all three hold for that remaining context:

1. **hard to reverse**: changing your mind later costs something real;
2. **surprising without context**: a future reader would ask why;
3. **a real trade-off**: there were real alternatives, and one was picked for a reason.

For example, the spec and tests can say which recurring expenses stop when a participant leaves and which are recalculated. A choice that would otherwise keep charging the person is visible from those cases, so it needs no ADR. A database constraint kept for an external system with a migration deadline may need an ADR if the code cannot show that dependency and removing the constraint would break it.

An ADR is a dated record of a decision, not a description of the present. It holds:

- **Status**: `proposed`, `accepted`, `deprecated`, or `superseded by ADR-NNNN`;
- **Applies to**: the paths whose code the decision governs, such as `src/sync/`;
- the decision in enough words to identify it, and only the context, rejected alternatives, and consequences that explain the reason the code cannot carry;
- **Enforced by**: the check that holds the decision, when one can.

Keep it true in two ways:

- **Never rewrite an accepted decision.** When a replacement warrants an ADR under the test above, the old one gets the status `superseded by ADR-NNNN` and stays as history. If the entire old record can be retired and the replacement belongs in the spec and code, propose deprecating it and record the replacement in the spec.
- **Read before you touch.** Work that touches a path an accepted ADR applies to reads it first. To propose again what an ADR rejected, cite it and say what changed since. The user decides whether to change the decision and retire the old record.
