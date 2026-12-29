---
name: verify-skill-builder
description: "Generate a project-local verification skill (skills/verify-<app>/) that drives the real app the way a user does and captures evidence: a verification CLI, a Feature Map, and maintenance notes. Use when asked to make a control/verification skill for a repo, or when a project has no scripted way to prove UI/CLI/service behavior. Adapted from pstack's create-verification-skill."
---

# Verify skill builder

Adapted from pstack's `create-verification-skill` by poteto (Lauren Tan), MIT — see LICENSE in this folder.

Every serious project needs a scripted way to drive the real app and prove behavior: launch it, exercise a feature the way a user would, and capture evidence. This skill generates that as a project-local skill at `skills/verify-<app>/` inside the project repo (or the project's existing skills directory), so it travels with the project instead of binding to one editor. You write the generated skill for the next agent, not for a human: it will be read cold, mid-task, by an agent that has never seen the app.

## 1. Interview the repo, not the user

Answer these from the codebase and only ask the user what you cannot observe:

- **Surface:** what does a user actually touch? A web UI, a CLI/TUI, a desktop app, an API, a mobile app, a library? A repo can have several; pick the primary one and note the rest.
- **Run:** how does the app start locally? Prefer the repo's own documented dev command (package scripts, Makefile, README quickstart). Note ports, env vars, seed data, auth.
- **Drive:** how can an agent interact with it programmatically? Existing harnesses first — the project's own CLI/API/logs, test specs, expect scripts, PTY helpers, curl-able endpoints. Then pick the driving layer by project type:
  - **Local service / CLI:** drive through the project's own CLI, API, and logs. This is the default and the most deterministic layer.
  - **Public pages (no login):** scripted direct access — `curl` for HTTP-level checks, Camoufox (see the `camoufox` skill) when a real browser engine is needed.
  - **Pages that need a logged-in session:** drive it through ego lite (`ego-browser`), where the login state lives; record the preconditions in the generated skill.
  - The agent's built-in browser is for temporary viewing; acceptance runs go through the scripted layers above so they are repeatable and produce evidence files.
- **Observe:** what evidence can be captured? Screenshots, terminal transcripts, response bodies, logs, exit codes, DB state.
- **Isolate:** can two instances run side by side (ports, data dirs, profiles)? If not, say so in the generated skill: declining to double-drive a shared instance beats corrupting the user's session.

If the checkout doesn't build or start as-is, fix that first (or report it precisely) before generating; a skill written against a broken base teaches wrong steps. When an irrelevant missing asset blocks startup (a static dir the API never serves, a sample config), the generated skill may create it, clearly marked as verification scaffolding, and remove it in cleanup.

## 2. Generate the skill — three fixed pieces

The generated `skills/verify-<app>/` contains three pieces:

1. **Verification CLI** — one executable entry point (e.g. `verify-<app>` or `control-<app>`) with layered subcommands (`doctor`, `launch`, `drive <feature>`, `evidence`, `cleanup`), `--dry-run` on destructive commands, JSON output for machine-checkable results, and error messages that name the next step.
2. **Feature Map** — `features/README.md` index plus one file per feature (section 3).
3. **Maintenance notes** — how to keep the map and CLI in sync when the product changes (section 5).

Write `skills/verify-<app>/SKILL.md` with YAML frontmatter (`name: verify-<app>` and a `description` that names the app, the surface, and when to reach for it — without frontmatter the skill never registers) and these sections, each grounded in what the interview actually found (no placeholders left):

- **Launch:** the exact command that starts the app for verification, and how to tell it's ready (a log line, a prompt). Launch must reach a usable state from an empty data dir, including any migrations and seed data. Ready means usable, not just that a process answers — a database health check can pass while its init scripts are still running. Include teardown. For a short-lived CLI or TUI there is no server to keep alive: launch means build the binary (or install deps) once, then start each drive in its own isolated PTY or tmux session.
- **Doctor:** one read-only check that answers "is this instance worth driving?" — process up, right version/build, port owned by us, auth valid. An agent runs this first whenever anything looks off.
- **Drive:** the harness recipe with real selectors/commands from this repo, not examples, using the driving layer chosen in section 1. Prefer stable handles (ARIA labels, data attributes, prompt strings, route paths) over coordinates and tab order. Paths that need a logged-in session run through ego lite with their preconditions recorded; visual judgement goes through cua-driver.
- **Evidence:** what to capture for a proof and where it goes. Proof standards: exercise the real user path, not internal setters or test-only endpoints; capture the action and the resulting state, not just the final screen; verify side effects (files written, rows inserted, messages sent) alongside what's visible; mocks only where a production boundary already isolates the external system. When the safe path is a dry-run or test mode, verify what it actually skips by observing (files, network, git refs) rather than trusting its name: some dry-runs still touch the network or open a browser.
- **Cleanup:** how to tear down instances the run created — kill what you started, by recorded PID/handle rather than by process name. Cleanup removes instances and scratch state and keeps the evidence: proof artifacts survive the teardown, in a location the skill names.
- **Helpers:** any script the skill ships is executable and its invocation is shown in the skill body. A helper the reader has to reverse-engineer is not a helper.

## 3. Seed the feature map

Create `skills/verify-<app>/features/README.md` plus one file per user-facing feature you can identify (aim for the top 3–5 to start, from routes, commands, menus, or docs). The README is the index: baseline preconditions (launch address, disposable data dir, seed data, doctor requirement), driving conventions, and proof/skip reporting rules. Each feature file answers, from the user's point of view: what the feature is, how to reach it, how to drive it with the harness, and what observable end state proves it works. The four H2s are `Sub-features`, `How to get to it (user POV)`, `Driving it with <harness>`, and `Gotchas`. If the seed data lacks a precondition that a journey needs, the journey reports a failure and the reason goes in that feature's `Gotchas`; the journey itself stays as written. The map is the repo's maintained verification source; a proof that drives one convenient entry point is incomplete when the map lists others, and a skipped entry point is reported as skipped, with the attempted command and the unmet precondition.

## 4. Prove the generated skill before handing it over

Run its own instructions end to end once: launch, doctor, drive ONE mapped feature (one is enough; the map exists so later runs can cover the rest), capture evidence, clean up. After cleanup, confirm the evidence still exists at the named location — a cleanup that eats the proof fails this step. Fix what fails, and run the generated cleanup after every failed iteration too, so broken attempts don't strand processes and ports. A generated skill that was never executed is a draft, not a deliverable. If you proved it in a stand-in for the real target (a container in place of a fresh VM, a local stack in place of a remote one), list every setup step the stand-in did that the target will not; those steps stay unverified until a run on the real target covers them. A leg that needs ego stays listed as unverified until it has actually run there.

## 5. Maintenance loop

The maintenance notes in the generated skill say how the map stays honest as the app changes: when a route, command, or user path changes, update the matching feature file and the CLI subcommand in the same change, then re-run that feature's drive once to confirm. Suggest a review cadence only if the user asks.

## 规范 (shared rules)

- **评审证据规矩:** a review finding counts toward the conclusion only when a run has proven it, with the repro command and output attached. Unproven critique is listed as a 待证假设 (hypothesis to be proven); it does not block and does not enter the PASS/FAIL judgment. Applied here: a feature counts as verified only from a drive that actually ran and left evidence; anything else is reported as unverified or as a 待证假设.
- **阶段终止:** every stage of multi-stage work has the right to terminate, and termination is a normal result. Applied here: if the repo does not build or start, generation stops at that stage and reports precisely where and why; if a feature cannot be driven (missing precondition, login leg unavailable), that leg stops and is reported as skipped rather than carried downstream as if verified. Report where it stopped and on what basis; an error does not travel into the next stage.

## Verified reference pattern & macOS path pitfall (2026-12-29)

A two-round independent-review-passed reference pattern on the mini follows this minimal shape (zero edits to production `src/`, `config/`, or `systemd/` relative to the base commit):

- Single offline Python CLI (`doctor`, multi-scenario `drive`, `baseline-capture`, `diff-baseline`, `cleanup`, with socket-layer outbound network blocking).
- Project-local skill (`SKILL.md`, `features/README.md`, and 5 concise feature cards covering ranking/domain invariants, idempotency, degradation, schedule/delivery contracts, and shadow mode).
- Boundary regression tests (`tests/test_verify_*.py`) run alongside the existing project test suite.
- Verified macOS pitfall: production and temp path prefix guards must normalize lexical paths, `os.path.realpath`, **and** explicit `/private` mirrors (`/var` ↔ `/private/var`, `/tmp` ↔ `/private/tmp`) so direct `/private/var/...` inputs cannot bypass prefix checks.

## Mini rules (Paseo / local agent apps)

- Sub-agent work goes through Paseo dispatch: state provider/model/thinking/role, set a watcher in the same turn, seat routing follows orchestration v8 (light audit on free Ember; architecture sketches on Gemini/GPT/Opus-guest seats). Coding in an isolated worktree on its own branch, never main, never auto-merge/push/deploy/delete; money/push/deploy/delete/live trading pause for the user's order.
- The worker never verifies its own work; acceptance is on the outcome produced, with evidence. Review findings count only when proven by a run; unproven critique is listed as 待证假设 and does not block or enter PASS/FAIL. Every stage of multi-stage work may terminate (not a bug / cannot repro / fix risk too high = stop and report where and why).
- Evidence delivery is the same three-part format as the Muse side: conclusion / evidence / uncovered scope, evidence files in the task workspace persistent directory (long tasks never in /tmp).
- Driving layer by project: local services via project CLI, logged-in pages via ego lite (`ego-browser`), visual judgement via cua-driver, public pages by script. Built-in agent-app browsers are for a quick look, not acceptance.
- Shift Left is the standing rule recorded once in the mini AGENTS.md; cite it, do not restate a second version.
