---
name: recall
description: "Reconstruct recent working context from memory files, goal files, and recent logs, then hand back a tight current-state brief. Use for 'recall my work on X', 'catch me up', 'what have I been working on', 'where did I leave off', before starting or resuming work."
---

# Recall

Adapted from pstack (poteto / Lauren Tan); see LICENSE in this folder.

**Before you start or resume work, you rebuild the recent working context and hand back a tight capsule of where things stand now and what to do next.**

Keep it tight and on-topic. Read only what the in-scope threads need, then stop.

The context lives in the written record:

- **Memory files** — long-term memory and topic notes: decisions, standing rules, who owns what.
- **Goal files** — each goal's notes, documents, and activity log: what was planned, what was done, what is still open.
- **Recent logs** — daily memory notes, decision logs (show-me-your-work TSVs), run and check logs, and the repository state itself (git log, branches, uncommitted work).

A feature with a long bug tail keeps most of its story in that record, so don't reconstruct it from one source alone. Cross-check the sources against each other and against live state.

1. Lock the scope before searching. Pin the window ("recent" is a real range, default the last 7 days), the topic if named, and the project (default the active one). State the scope back. Never quietly turn "all" into "recent N". If the user already gave a full state capsule (paths, branch, the change), use it and skip the mining.
2. Search memory first for the topic, then read the matching topic notes and goal files in full where they matter. For a wide sweep across many files, fan out read-only Paseo seats, each taking one slice (one goal, one topic area, one log set) and returning the same schema: thread, goal, decisions, open items, corrections, artifacts, each citing its source file. For one or two files, read them directly. Raw file dumps stay in the seats; the main thread gets only findings.
3. Verify against live state. Take what the record surfaced — branches, commits, services, scheduled jobs, files — and check what is actually true now with git and direct inspection. A note saying something was planned is not evidence it happened; a note saying it finished is checked against the artifact.
4. Write the brief to the contract below. Group by thread. Stay on the named topic. Null results are findings: if a source has nothing on the topic, say so instead of filling the gap from general knowledge.

## Output contract

Lead with the capsule, then the thread status, then the problems, then the next move. Deeper detail goes below or gets cut.

- **Capsule.** At most 5 bullets. What this work is and where it stands overall.
- **Threads.** One line each, prefixed with exactly one status tag: `[merged]`, `[in flight <branch>]`, `[verified, uncommitted]`, `[reverted]`, or `[planned, not started]`. A thread with no tag is not done yet, so tag it.
- **Problems.** At most 5, the recurring ones, including fixes that shipped and were reverted, so the next attempt starts where the last one failed.
- **Next move.** The single most useful next action, concrete.

An adjacent topic stays out unless it blocks this one. When the capsule and thread lines outgrow a screen, cut detail before you cut threads. Cite findings by their source (memory note, goal file, commit, log path), and keep private context out of any public output.

**Reply:** the brief, to the contract above.

## Mini rules (Paseo / local agent apps)

- Sub-agent work goes through Paseo dispatch: state provider/model/thinking/role, set a watcher in the same turn, seat routing follows orchestration v8 (light audit on free Ember; architecture sketches on Gemini/GPT/Opus-guest seats). Coding in an isolated worktree on its own branch, never main, never auto-merge/push/deploy/delete; money/push/deploy/delete/live trading pause for the user's order.
- The worker never verifies its own work; acceptance is on the outcome produced, with evidence. Review findings count only when proven by a run; unproven critique is listed as 待证假设 and does not block or enter PASS/FAIL. Every stage of multi-stage work may terminate (not a bug / cannot repro / fix risk too high = stop and report where and why).
- Evidence delivery is the same three-part format as the Muse side: conclusion / evidence / uncovered scope, evidence files in the task workspace persistent directory (long tasks never in /tmp).
- Driving layer by project: local services via project CLI, logged-in pages via ego lite (`ego-browser`), visual judgement via cua-driver, public pages by script. Built-in agent-app browsers are for a quick look, not acceptance.
- Shift Left is the standing rule recorded once in the mini AGENTS.md; cite it, do not restate a second version.
