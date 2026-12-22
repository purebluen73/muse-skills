---
name: why
description: "Use for 'why does X work this way', 'why we picked Y', design rationale, regressions, postmortems, or data-backed thresholds. Answers from the record — git commits, repository docs, memory files — citing what the authors wrote and marking inferences as inferences. Use how for runtime behavior."
---

# Why

Adapted from pstack (poteto / Lauren Tan); see LICENSE in this folder.

Answer from the record, not the code. The evidence sources here are:

- **Git history** — the commits that introduced the target and each later change (`git log --follow`, `git blame`, commit messages, linked issues or PR discussions when reachable).
- **Repository documents** — README, design docs, ADRs, plan and handover files in the repo.
- **Memory files** — long-term memory, topic notes, goal files, and decision logs that record why something was decided.

Read the introducing change and each later change that reshaped it. When the trail in one source is thin, check the others before concluding. Cite what the authors actually wrote (quote or paraphrase with the commit, file, or note it came from), mark your own inferences explicitly as inferences, and say plainly what the record does not answer. A plausible reason reconstructed from the code's shape is an inference, not a finding — label it that way.

Sibling skills: `how` for what the code does, `teach` to blend how + why into a plain explanation.

## Mini rules (Paseo / local agent apps)

- Sub-agent work goes through Paseo dispatch: state provider/model/thinking/role, set a watcher in the same turn, seat routing follows orchestration v8 (light audit on free Ember; architecture sketches on Gemini/GPT/Opus-guest seats). Coding in an isolated worktree on its own branch, never main, never auto-merge/push/deploy/delete; money/push/deploy/delete/live trading pause for the user's order.
- The worker never verifies its own work; acceptance is on the outcome produced, with evidence. Review findings count only when proven by a run; unproven critique is listed as 待证假设 and does not block or enter PASS/FAIL. Every stage of multi-stage work may terminate (not a bug / cannot repro / fix risk too high = stop and report where and why).
- Evidence delivery is the same three-part format as the Muse side: conclusion / evidence / uncovered scope, evidence files in the task workspace persistent directory (long tasks never in /tmp).
- Driving layer by project: local services via project CLI, logged-in pages via ego lite (`ego-browser`), visual judgement via cua-driver, public pages by script. Built-in agent-app browsers are for a quick look, not acceptance.
- Shift Left is the standing rule recorded once in the mini AGENTS.md; cite it, do not restate a second version.
