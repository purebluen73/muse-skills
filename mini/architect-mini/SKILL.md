---
name: architect
description: "Sketch types, signatures, and module structure before writing code, then stay in the loop while implementation fills in. Use when asked to architect or design something, or for non-trivial work where jumping to code would lock in the wrong shape. Adapted from pstack's architect."
---

# Architect

Adapted from pstack's `architect` by poteto (Lauren Tan), MIT — see LICENSE in this folder.

Before writing code, trace every system the change touches, then sketch two different shapes for it (types, signatures, module boundaries) and pick the one where each piece of state has one owner, each task has one way to do it, and callers need to know least. Redesign instead of patching if workarounds repeat.

## How to run it

1. **Trace first.** Follow the change through the systems it touches: who owns each piece of state today, who calls whom, where data crosses a boundary (API payload, DB column, wire format, file on disk). The sketch is only as good as this trace.
2. **Sketch two shapes.** Each sketch names the types, the function/module signatures, and the module boundaries — enough that the difference between the two is visible at the seams, not in prose about them. Two genuinely different shapes, not one shape and a strawman.
3. **Pick by ownership and caller burden.** The better shape is the one where each piece of state has a single owner, each task has one way to do it, and callers need to know the least. State the pick and the reason in those terms.
4. **Stay in the loop.** While implementation fills the sketch in, watch for workarounds: a bypass, a special case, a second path to the same state. One workaround is a local fix; workarounds repeating around the same seam mean the shape is wrong — redraw the sketch instead of patching around it.

For a large or contested design, don't sketch alone: dispatch Paseo seats in parallel (provider/model/thinking/role stated, watcher set in the same turn), each producing one shape sketch from the same trace, then cross-review the sketches against each other (each reviewer reads the other sketches, not just its own) before picking. Different seats catch different seam problems. Record the sketches considered, the pick, and the reason in the decision log (see the `show-me-your-work` skill) so the choice stays reviewable after the fact.

## 规范 (shared rules)

- **评审证据规矩:** a review finding counts toward the conclusion only when a run has proven it, with the repro command and output attached. Unproven critique is listed as a 待证假设 (hypothesis to be proven); it does not block and does not enter the PASS/FAIL judgment. Applied here: an objection to a sketch ("this boundary will leak state") is either shown with a concrete trace or a small runnable check, or it is recorded as a 待证假设 next to the pick.
- **阶段终止:** every stage of multi-stage work has the right to terminate, and termination is a normal result. Applied here: if the trace shows the change rests on a wrong premise (the system doesn't work the way the request assumes, or the real fix is elsewhere), the design stage stops and reports that, instead of sketching shapes for the wrong problem. Report where it stopped and on what basis; an error does not travel into the next stage.

## Mini rules (Paseo / local agent apps)

- Sub-agent work goes through Paseo dispatch: state provider/model/thinking/role, set a watcher in the same turn, seat routing follows orchestration v8 (light audit on free Ember; architecture sketches on Gemini/GPT/Opus-guest seats). Coding in an isolated worktree on its own branch, never main, never auto-merge/push/deploy/delete; money/push/deploy/delete/live trading pause for the user's order.
- The worker never verifies its own work; acceptance is on the outcome produced, with evidence. Review findings count only when proven by a run; unproven critique is listed as 待证假设 and does not block or enter PASS/FAIL. Every stage of multi-stage work may terminate (not a bug / cannot repro / fix risk too high = stop and report where and why).
- Evidence delivery is the same three-part format as the Muse side: conclusion / evidence / uncovered scope, evidence files in the task workspace persistent directory (long tasks never in /tmp).
- Driving layer by project: local services via project CLI, logged-in pages via ego lite (`ego-browser`), visual judgement via cua-driver, public pages by script. Built-in agent-app browsers are for a quick look, not acceptance.
- Shift Left is the standing rule recorded once in the mini AGENTS.md; cite it, do not restate a second version.
