# Grill

A relentless interview until you and the user share one understanding.

## The design tree

Every decision branches into the decisions that hang off it. The **frontier** is every decision whose prerequisites are settled: the questions you can ask now without guessing answers you have not heard.

## Rounds

Ask the whole frontier in one round: number each question and give your recommended answer, then wait for the user's answers before the next round. The round is a message that ends your turn, and holds the round only: the mode, the facts found, and the status go before it in a line of their own, or after it. The user answers in their own words, all the questions at once or a few, and can push back on any of them. A form of buttons turns the interview into a pick among your options; use the harness's question tool only for a round of one question between named options.

Format a round like so:

```markdown
❓ **Q1** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>

---

❓ **Q2** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>
```

- The recommendation stands on its own line, never inside the body, so the user sees at a glance what a yes accepts.
- Word each question so "yes" accepts your recommendation.
- A question whose answer depends on another open question in this round waits for a later round.
- Dig into each answer. An answer that opens a branch, names a case you had not seen, or hesitates gets its follow-up in the next round, until the branch is settled, not only the question answered.
- Each round of answers moves the frontier. Recompute it and ask the next round.
- When a subagent returns while a round waits on the user, send nothing new. Its facts go into the next round; when one changes a question already asked, send the round again with that question changed, in the same format.

## What the code already does

The design tree of every spec has this branch, and every question about how the app behaves is asked here, never in `shape-architecture`. When the interview starts, spawn a fresh subagent to read the code the feature touches and list the behaviors already there that the feature collides with: data a delete removes with it, a copy that carries a value forward, a default, a total built from every record, a check that blocks the new case. Each one cites its `file:line`.

For each collision that leaves open what a user sees or loses, put a product question on the frontier. Describe a concrete case from the user's side. For example, does someone still owe a share of rent if it was due before they left but the app created the expense afterward? Use settled behavior in the draft. Keep internal facts for the builder. Only the questions that hang off the subagent's findings wait for it.

## Draft while you grill

Draft a journey per story, the promises with their harm, and what cannot be verified, using the [spec template](spec.md). Include edge cases in hard zones. Walk through the cases as decisions settle. When a case exposes an open product decision, ask it in the next round its prerequisites allow.

## A heavy visual change

When step 1 of the skill found one, two decisions hang off the stories. Visit them once the stories are settled so the targets can go in the draft.

- **The design mode.** Ground the area's design system first: a fact a subagent finds, as [ui.md](../../constitution/references/ui.md#the-design-system-comes-from-the-code) says. Recommend a mode from what it found and what the story is for, with the reason; the user confirms.
- **The pick.** Run [investigate](../../investigate/SKILL.md) in prototype mode on the visual decision, in the confirmed design mode, until the user picks a variant. Draft the spec's Visual targets from the pick: a capture of each state the stories need at each width, a recording with its effect list for each part that moves, and the measured checks and bans of ui.md that apply. Save their files to `~/.agents/projects/<project>/targets/<spec>/`, outside the repo, and link them from the issue when the tracker can host files. Include the targets and thresholds in the draft confirmation.

Done when: the user confirmed the design mode, picked a variant, and the draft holds its visual targets.

## Facts are yours, decisions are the user's

When a question needs a fact from the code, the docs, or a tool, spawn a fresh subagent to find it, and keep only its findings: the agent who interviews reads no code itself, so the code never buries the interview in its context. Never ask the user for something you could look up. Do not wait for it: only the questions downstream of that fact wait; ask the rest now.

When an answer is something you could observe by running a small experiment, prototype instead of asking.

A decision on the shape of the code that the user states unasked, such as a storage or a library, is theirs: keep it for Technical decisions, and ask nothing more about the shape.

## Confirm the draft

Before asking for confirmation, finish any fact-finding that can change the draft and ask about any product decisions it reveals. When the frontier is empty, show the draft and ask one question in the grill's format. A yes confirms the shared understanding, including `done_when`, journeys, promises, visual targets when present, what cannot be verified, and the seams. Use this same confirmation when a conversation already settled the decisions. If feedback opens a product decision, return to the grill, then confirm the revised draft.
