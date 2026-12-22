---
name: no-comments
description: "Audit and clean up code comments with a fresh-eyes reviewer seat: delete narration and stale comments, flag workaround-justifying comments for root-cause fixes, and move key decisions into an ADR or an enforceable check. Use when the user asks to clean comments, audit comments, or remove comment clutter in a repo or diff. 注释审计、清理注释、删冗余注释时用。"
---

# No Comments — 注释审计与清理

Adapted from pstack `no-comments` (with its Comment Sicko auditor) by poteto / Lauren Tan, MIT; see LICENSE in this folder.

审计派一个新鲜视角的 Paseo 席位（轻量审计用免费 Ember），总控审查并处理被接受的发现。审计者没写过这段代码、没参与当时的讨论，它看不懂、觉得多余的注释，通常就是该处理的那批。

## 范围

用调用方给的文件或 diff；没给时用当前分支相对基线分支（默认 `main`）的 diff，含工作区改动。

## 四类注释的处理

审计时每条注释归入一类，处理方式随类走：

1. **同义复述**：旁白式复述代码在做什么、横幅分隔、注释掉的死代码。直接删，代码本身已经说了。
2. **过时注释**：与当前代码矛盾、描述已不存在的行为或参数。核对代码后直接删。
3. **为烂实现找借口**：为绕行、临时方案、别扭实现写长篇辩护，或用 `IMPORTANT`、`do not remove`、`too risky`、`fine for now` 撑场面。删注释，同时把确切的符号标为 `MUST KILL`——要修的是实现本身（改名、抽取、加类型、重构到行为自明），不是把辩护写短。根因在本次范围外时，建单记录根因，本次做范围内最小修复并在报告里留作未结项。
4. **关键决策与约束**：记录了为什么选这个方案、或「改这里之前先找 X」这类约束。迁入 ADR / 决策记录后删注释；约束类注释优先提出最便宜的可执行编码（类型、运行时检查、测试、CI lint），经批准后编码再删注释，未批准则删注释并把约束列为未强制的未结项。

保留的例外只有这几类，审计时逐条给证据：法律/许可证头；外部依赖、平台、厂商或协议强加的非显而易见行为（自己代码里的意外行为归第 3 类，标 `MUST KILL` 做 reshape）；`prettier-ignore` 一类格式化指令，以及规则本身有缺陷、过于 pedantic 或纯风格的 lint 抑制；定义公共 API 契约的文档注释；解释代码表达不了的约束的 issue / RFC 链接。

lint / 类型抑制（`eslint-disable`、`@ts-ignore`、`@ts-expect-error` 等）单独审：查它抑制的规则，若规则抓真实 bug 或保护正确性/安全性，删抑制并把确切符号标 `MUST KILL`。

## 步骤

1. **派审计席位**。任务写清范围和上面四类处理与例外清单，要求只出报告、不改应用代码：触及文件、每类删除候选（文件:行 + 一句理由）、`MUST KILL` 标记（确切符号 + 一句理由）、保留项及证据、跳过项。审计者的新鲜视角是这一步的价值所在，主代理不在派活里预设结论。
2. **主代理审查报告**。逐条核：越界的、理由写错的、把有意保留的代码当罪证的，驳回；reshape 类标记（第 3 类）保持可执行，不恢复那些注释。保留项要拿得出「这件事我们改不了」的证据才成立；含糊的删除项不恢复，含糊或被推翻的保留项删除。`IMPORTANT` / `do not remove` 类在判定前先追踪其符号、查提交记录确认说法今天是否还成立。报告整体不可用时，点名失败原因重派一次；第二次仍不可用则报为未结并停下。
3. **处理被接受的发现**。琐碎的直接修：删死路径、去掉多余参数、用真实 API。修复需要定形状时，先用 architect 技能对被接受集合及周边代码出一次草图，停在草图，确认后再实现。
4. **实现最小根因修复**，范围就是审计范围；命名的绕行逐个移除。根因在范围外时落范围内最小修复，其余报未结。
5. **约束类注释**按第 4 类走：提出编码方案等批准（无人值守时需调用方预先批准），批准后编码并删注释；否则删注释、约束报未结、范围外工作给个草图。
6. **清理后防回潮**：项目支持时加一条只许减少的 lint 规则（ratchet，如注释行数/抑制数上限只降不升），让下一轮审计的量只减不增。
7. **报告**：删除数（按类）、恢复的注释、重派次数、architect 草图（如有）、已做修复、编码提议与已编码项、未强制的约束、其他未结项。结论一句、证据（diff / 命令输出）、未覆盖范围。

## Mini rules (Paseo / local agent apps)

- Sub-agent work goes through Paseo dispatch: state provider/model/thinking/role, set a watcher in the same turn, seat routing follows orchestration v8 (light audit on free Ember; architecture sketches on Gemini/GPT/Opus-guest seats). Coding in an isolated worktree on its own branch, never main, never auto-merge/push/deploy/delete; money/push/deploy/delete/live trading pause for the user's order.
- The worker never verifies its own work; acceptance is on the outcome produced, with evidence. Review findings count only when proven by a run; unproven critique is listed as 待证假设 and does not block or enter PASS/FAIL. Every stage of multi-stage work may terminate (not a bug / cannot repro / fix risk too high = stop and report where and why).
- Evidence delivery is the same three-part format as the Muse side: conclusion / evidence / uncovered scope, evidence files in the task workspace persistent directory (long tasks never in /tmp).
- Driving layer by project: local services via project CLI, logged-in pages via ego lite (`ego-browser`), visual judgement via cua-driver, public pages by script. Built-in agent-app browsers are for a quick look, not acceptance.
- Shift Left is the standing rule recorded once in the mini AGENTS.md; cite it, do not restate a second version.
