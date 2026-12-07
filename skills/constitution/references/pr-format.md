# PR format

The user reads the PR body to decide the merge without running anything. It is a one-minute briefing, not a lab notebook: what is visible says why, what is covered, what is not, the risk, and the verdict. Proof, breakage, and decisions are folded below, there to dig into. See [coverage.md](coverage.md), and write it as [writing.md](writing.md) says.

```markdown
<title that says why, not what>

Closes #<n> | Part of #<n>, when the task is an issue, in the form the repo's tracker file gives; none for an issue the PR's readers cannot open

## Why
Who notices the change and what changes for them, then the problem, in one or two sentences. Then one line on what the next engineer who owns this code inherits. If you cannot say what either would notice, the change or the explanation is off.

## Done when
The `done_when`, and the run that showed it red on the base.

## Coverage
| # | Case | Evidence | Level |
One row per case of the case list. A case without evidence points to Not verified.

## Demo
The video, when coverage.md requires one, with its chapters listed by case number.
The state chart, when the journey moves between states, each arrow marked with its case number.

## Not verified
What no run could prove. Write "nothing" when everything was proven.

## Risk
Class: low | medium | high. Door: two-way | one-way, and the irreversible choice when one-way.
Verdict: behavior <outcome>, code <outcome>, base-sha <full SHA>, sha <full head SHA>, <link to the verifier's comment>
State: in progress | ready | needs-human, <what it waits on, in one sentence>

<details><summary>Proof, breakage, decisions</summary>

## Proof
The commands and scripts that replay the evidence, the demo included.

## Breakage
The safety fact and its certainty level, or `unproven`.
Confirmed risks with their evidence. Cleared risks with the reason.
(`medium` and `high` only.)

## Design
The design note, when the change crossed a boundary and was sketched, as `ship`'s [design-note.md](../../ship/references/design-note.md) shapes it. Omit the section otherwise.

## Decisions
Choices made without the user, if any, each with the id of the principle that drove it when one did.

</details>

Created with <model> in <harness> (+ subagent models, never guessed)
```

## Rules

- **Title**: the reason for the change, in the imperative. "Prevent duplicate notes on double click", not "Update save handler".
- **Every claim in Coverage, Proof, and Breakage carries its certainty level** (see [proof.md](proof.md)).
- **No case is dropped from Coverage.** A case the agent could not prove stays in the table and points to Not verified.
- **A `one-way` door** names the irreversible choice on the Risk line, outside the folded part, so the user sees it before merging.
- **Captures and videos** go through a secret scan before upload, frames included. A video plays only as a bare `https://github.com/user-attachments/assets/<uuid>` alone in its paragraph, one per demo. Upload it with `gh pr create --attach` on `gh` 2.99 or later, or with [attach_media.py](../../ship/scripts/attach_media.py) when `gh` is older. Run the same script with `--check-body` on the body before handback, adding `--captures` when the body embeds screenshots: an uploaded file's URL carries no type, so only the author can say an image embed is not the demo. A release asset, `blob`, `raw`, branch, or CI artifact URL renders as a link, never as a player, so it never stands in for the demo. An upload that fails leaves the PR `needs-human`, with the failure under Not verified.
- **The State line is the PR's state**, the one the skills read and write: `in progress` until a skill sets `ready` or `needs-human`, and again when a skill drops `ready`; always exactly one of the three. A skill that sets `ready` or `needs-human` also adds the label of that name and removes the other, when the label exists on the code host; only `setup-repo` creates one, with the user's go. A PR without the line, opened before it existed, takes its state from its label.
- **The task's issue** is linked at the top: the PR that completes it closes it when the user merges; an earlier PR of a stack only refers to it, so the issue stays open until the last one merges.
- **Out of scope findings** of the builder become issues, linked from the PR when its readers can open them, listed by title otherwise. They never grow the PR. The verifier's notes stay notes until the user asks (rule 4).
- **A docs PR**, such as `setup-repo`'s or `shape-spec`'s, has as `done_when` that each file holds what the step that wrote it asks, and one case per file; its Proof is the runs of those steps.
- **Model names** come from the session, never from a guess.
