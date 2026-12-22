---
name: show-me-your-work
description: "Keep a reviewable decision trail for long-running or unattended work: a TSV log with one row per decision (what, why, evidence, result), plus a three-part evidence delivery format (conclusion / evidence / uncovered scope). Local by default; commit it when a reviewer needs the trail to trust the result. Use for autonomous or multi-phase runs, or work a human reviews after stepping away. Adapted from pstack's show-me-your-work."
---

# Show me your work

Adapted from pstack's `show-me-your-work` by poteto (Lauren Tan), MIT — see LICENSE in this folder.

Keep one canonical log.

## The format

A single TSV file, one row per decision. Cells stay single-line. Evidence is a pointer, not prose.

Copy `references/decision-log-template.tsv` (the header row) to start a clean log. Columns:

- **ts.** ISO8601 timestamp.
- **phase.** The phase or workstream.
- **decision.** What was chosen or done, one line.
- **why.** The reason in plain words. If a principle drove it, say it plainly, not as a jargon tag.
- **evidence.** A link or path that proves it: commit SHA, `file:line`, or an artifact, trace, screenshot, or command-output path. Never a paragraph.
- **result.** The outcome or predicate state: `tests green`, `reverted`, `pixel-diff 0`, `INCONCLUSIVE`, `open`.

An example, plain-spoken so a reviewer reads it at a glance.

```
ts	phase	decision	why	evidence	result
2026-05-24T09:02:00Z	frame	counted the work first, about 100 components and roughly 75 hours	wanted to know the size before starting a long run	commit 3a9f1c2	found 5 things to sort out before starting
2026-05-24T09:40:00Z	harness	took screenshots of the old version before changing anything	so we can compare old against new and catch any visual change	scripts/snapshot.sh, baseline/	saved 120 reference screenshots
2026-05-24T11:15:00Z	widget	moved the widget styles over without changing how it looks	keep the change small and the result identical	commit 7c21e0a, pixel-diff 0	looks identical, tests pass
2026-05-24T12:30:00Z	widget	threw out a helper's work because its screenshots were blank	checked the real files instead of trusting its summary	worktree reset	reverted, tightened the instructions for next time
```

## Logging a row

Write each entry the way you'd tell a teammate what you did. Plain words, concrete actions, no AI speak or abstract jargon.

Use the helper `scripts/log.sh <logfile> <phase> <decision> <why> <evidence> <result>`. It stamps `ts`, writes the header on first use, strips stray tabs/newlines, and prefixes any cell starting with `=`, `+`, `-`, or `@` with a single quote. A bare `printf` appending a row works too, but mind those same bytes if cells come from generated or user-supplied text.

Log decision points and checkpoints, not every action: a fork chosen, a unit completed with its verification result, a pivot or revert with its trigger, a blocker surfaced, a gate fixed. For loop runs, one row per iteration. Skip the trivial and self-evident.

A run is one agent conversation, including its later turns and any summary of it. A pickup, a replacement agent, or a new chat starts a new run. When a run adds to a log that already has rows, its first row has phase `start`, and so does its first row after another run's `start` row. So a run that comes back to a log in a later turn first reads the log's last rows to see whether another run wrote since. A `start` row names the `ts` range of the rows before it that this run did not write, and its evidence names this run, such as its agent id. Use phase `start` for nothing else.

## Where it lives

By default the log is a working artifact, not committed. Keep it at `decisions.tsv` in the work dir, or `.audit/<task-slug>.tsv` when several efforts run at once, and leave it out of git. For long tasks, keep it in the task's persistent workspace directory so it survives restarts, and put its path in the final report.

Commit it only when the work is ambitious enough that a reviewer needs the trail to trust the result. The log complements progress reporting (watcher updates say what is happening now); the TSV is the reviewable trail left behind.

## Rules

- Append-only. A wrong call gets a new row that supersedes it. History stays as written.
- Prefer evidence produced by committed scripts over hand-made one-offs, so the proof can be re-run.

## Evidence delivery format

Any claim of "fixed / passed / faster" is delivered in three parts:

1. **结论 (conclusion)** — one sentence stating what is claimed.
2. **证据 (evidence)** — the independently checkable artifact: test output, command result, screenshot, trace, or TSV row, given as a path or pasted output.
3. **未覆盖范围 (uncovered scope)** — what the evidence does not cover: paths not driven, environments not run, assumptions not yet proven.

## Audit the log against the transcript

At the end of the run, before handing back, check the log told the truth. Walk this run's rows against what actually happened in this run's conversation and tool results. Each stretch of rows begins at one of this run's `start` rows, or at the first row if this run created the log, and ends at the next `start` row of another run:

- Check that every row maps to a real decision or action.
- Check that each row's evidence resolves and shows what the row claims.
- A fork, pivot, or abandoned approach that shaped the work but isn't logged is a gap. Add it.

Correct the log, not the story. The audit adds rows; it does not edit or remove them, even an invented one. When a row records neither a real decision nor a real action, or its claim or evidence is wrong, add a row that supersedes it with what actually happened and a pointer that resolves. This audit does not check rows outside this run's stretches. If this run's own work shows one of them is wrong, supersede it like any wrong call.

## Independent review of the trail

Before handing back, dispatch a fresh-eyes Paseo seat (free Ember for light audit) to review the trail. Self-review is not a substitute. The reviewer seat reads the decision log and the run's evidence artifacts, then flags what the user should pay attention to. Not a redo of the work, a scan for what's suboptimal or risky.

- Decisions logged with weak or absent evidence.
- Verification steps skipped or claimed without proof.
- Choices that look risky in hindsight (premature, scope-creeping, papering over a symptom).
- Gaps the user would otherwise miss on a casual skim.

Every report for a run that produced a trail ends with an "Attention" section listing each flag pointing to specific rows or moments. "No flags" is a valid value.

## Reviewing the trail

Read top to bottom, follow the evidence pointers, spot-check. GitHub renders a committed TSV as a table. `column -s$'\t' -t decisions.tsv` renders it in a terminal.

## Composing this skill

Other skills route their audit trail here instead of inventing one. Reference it by name and let it own the format. Don't restate the columns.

## 规范 (shared rules)

- **评审证据规矩:** a review finding counts toward the conclusion only when a run has proven it, with the repro command and output attached. Unproven critique is listed as a 待证假设 (hypothesis to be proven); it does not block and does not enter the PASS/FAIL judgment. Applied here: flags from the independent trail review that rest on a checked artifact count; flags that are only suspicions are listed as 待证假设 in the Attention section.
- **阶段终止:** every stage of multi-stage work has the right to terminate, and termination is a normal result. Applied here: when a stage stops — triage finds it is not a bug, a repro does not reproduce, a fix's risk is too high — log the termination as its own row (phase, decision to stop, why, evidence, result) and report where it stopped and on what basis. The error does not travel into the next stage, and the log shows the stop as a decision, not a gap.

## Mini rules (Paseo / local agent apps)

- Sub-agent work goes through Paseo dispatch: state provider/model/thinking/role, set a watcher in the same turn, seat routing follows orchestration v8 (light audit on free Ember; architecture sketches on Gemini/GPT/Opus-guest seats). Coding in an isolated worktree on its own branch, never main, never auto-merge/push/deploy/delete; money/push/deploy/delete/live trading pause for the user's order.
- The worker never verifies its own work; acceptance is on the outcome produced, with evidence. Review findings count only when proven by a run; unproven critique is listed as 待证假设 and does not block or enter PASS/FAIL. Every stage of multi-stage work may terminate (not a bug / cannot repro / fix risk too high = stop and report where and why).
- Evidence delivery is the same three-part format as the Muse side: conclusion / evidence / uncovered scope, evidence files in the task workspace persistent directory (long tasks never in /tmp).
- Driving layer by project: local services via project CLI, logged-in pages via ego lite (`ego-browser`), visual judgement via cua-driver, public pages by script. Built-in agent-app browsers are for a quick look, not acceptance.
- Shift Left is the standing rule recorded once in the mini AGENTS.md; cite it, do not restate a second version.
