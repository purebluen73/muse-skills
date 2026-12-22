---
name: correct
description: "Find the mistakes agents keep repeating in this repo and make each one impossible: architecture first, then types, then a lint whose error names the fix, then a test, docs last. Prove each new check fails on a real past mistake. Use when the user corrects the same kind of error again, or a review shows a repeated mistake class. 用户纠正同类错误、复盘发现反复犯错时用。"
---

# Correct — 让同类错误不可能再犯

Adapted from pstack `correct` by poteto / Lauren Tan, MIT; see LICENSE in this folder.

本技能是左移（Shift Left）总纲的执行件：总纲原文只记在长期记忆与 `AGENTS.md` 一处，这里引用它、不另写一套。纠正发生时先修当前问题，再按下面的顺序把拦截前置，产出是仓库改动，不是又一条提醒。

触发点：用户纠正同类错误时，或复盘发现某类错误反复出现时。每次触发都跑一遍。

前提假设：每个贡献者都是只看过自己打开的文件、照抄最近的例子、走能编译的最短路径的 agent。仓库要设计成「从一个文件看是对的改动，对整个仓库也是对的」。

## 找出错误类别

先读最近的提交、revert、评审意见、agent 指令文件，以及解释绕行方案的注释。把错误归成类别；一类错误发生过两次才算一类。

## 按顺序在最高可行层修复

对每一类，依次试下面的层，停在第一个能落地的层：

1. **架构消除**。每份状态一个主人，每个任务一条受支持的路。藏起内部实现，让错误的 import 直接失败。手工同步的清单换成单一事实源。删掉旧路和死代码，免得 agent 照抄。
2. **类型约束**。让坏状态写不出来：用类型、枚举、构造器把非法组合排除在可表达范围之外。
3. **lint / CI 检查**。坏代码还能编译时，加 lint 或 CI 检查，报错信息写明该改用哪个文件、类型或函数（报错即修法）。该模式在仓库里已经普遍时，检查只在改动新增同类时失败（只许减少）。
4. **测试行为**。修掉或删掉那种「行为坏了还通过、只改内部实现就失败」的测试；新测试测行为不测实现细节。
5. **文档最后**。文档和 agent 规则只留给需要判断力的事——agent 跳过它们时什么都不会失败，所以它们排在最后。

## 修复并证明

现在就修最高频的几类，一类一个提交。每个新检查都要用一个真实旧错证明它会失败：把旧错的真实代码（旧提交、revert 前的版本、或原样复现那次错误）喂给检查，贴出失败输出；再在当前代码上跑同一命令贴出通过输出。本地和 CI 跑同一条命令。例外写在出事的那一行，带理由、过期日期和人的批准。

## 维护规则表

在 agent 指令文件里维护一张表：每条规则配上「什么在强制它」。用户纠正时，修错误并加规则；规则已在表里但什么都不强制它，说明这是复发，在同一次改动里按上面的顺序升到最高可行层修。某类错误已经不可能发生时，把对应规则从表里删掉。

**回复格式**：每一类给证据（旧错出处 + 检查失败/通过输出）、选的层、为什么更高一层行不通。

## Mini rules (Paseo / local agent apps)

- Sub-agent work goes through Paseo dispatch: state provider/model/thinking/role, set a watcher in the same turn, seat routing follows orchestration v8 (light audit on free Ember; architecture sketches on Gemini/GPT/Opus-guest seats). Coding in an isolated worktree on its own branch, never main, never auto-merge/push/deploy/delete; money/push/deploy/delete/live trading pause for the user's order.
- The worker never verifies its own work; acceptance is on the outcome produced, with evidence. Review findings count only when proven by a run; unproven critique is listed as 待证假设 and does not block or enter PASS/FAIL. Every stage of multi-stage work may terminate (not a bug / cannot repro / fix risk too high = stop and report where and why).
- Evidence delivery is the same three-part format as the Muse side: conclusion / evidence / uncovered scope, evidence files in the task workspace persistent directory (long tasks never in /tmp).
- Driving layer by project: local services via project CLI, logged-in pages via ego lite (`ego-browser`), visual judgement via cua-driver, public pages by script. Built-in agent-app browsers are for a quick look, not acceptance.
- Shift Left is the standing rule recorded once in the mini AGENTS.md; cite it, do not restate a second version.
