---
name: formal-verification
description: "Generate a project-local skill that formally verifies the code where a bug costs the most and tests reach the least, in any language, with whichever verification tool fits (TLA+/TLC model checking by default for ordering and state machines, Lean 4 or SMT verifiers when the property needs proof). Use for model-checking a race, proving an invariant, or when concurrency, retries, state machines, parsers, or unsafe code need more than tests. 形式化验证、模型检查、证明不变量时用。"
---

# Formal Verification — 给项目生成形式化验证技能

Adapted from pstack `create-formal-verification-skill` by poteto / Lauren Tan, MIT; see LICENSE in this folder.

测试只查有人想到要写的用例。形式化验证查声明范围内的一切情形：模型里每种步骤顺序、界内每个输入、或每个输入。本技能找出仓库里最值得这样查的部分，验证它的一条性质，并留下一个项目本地技能，让下一个冷启动的 agent 能对着这条性质检查改动。用户不用学验证语言也能信任并据此行动。

**工具链现状**：本技能只装文档。TLC / Lean 工具链在试点时再装，现在不预装。试点安装计划：Java 运行时 + `tla2tools.jar` 放 `~/workspace/tools/`，由一个 ensure 脚本覆盖重装——脚本检查 Java 与 jar 是否就位、版本与校验和是否与固定版本一致，缺失或不一致时按固定版本重新下载并校验，最后跑一次 TLC 版本/冒烟命令确认可用；脚本幂等，重复运行结果一致。Lean 4 在出现 TLC 够不着的性质时再评估安装。试点对象先行：熬鹰订单状态机建模 + TLC 穷举，在本地/副本上跑，不碰生产服务。

## 从代码里选目标

答案从代码库里找，只问用户观察不到的事。用户点名了区域或 bug 时从那里开始。

好目标是代码做出的一个承诺：破了会伤到用户，而测试很少够得着破它的那个情形。选仓库里最强的这种目标，不选最好验证的那个。常见候选：并发、重试、状态机、解析器、不安全代码。

## 让问题选工具

选能以最低成本回答问题的工具：模型检查器、证明助手、SMT 后端验证器，或其他。

- 事件会不会以坏顺序发生，通常适合对设计的小模型做模型检查，TLA+ / TLC 是任何语言下的默认。
- 代码本身对每个输入是否成立（如内存安全、溢出、数据结构不变量），通常适合直接跑在代码上的验证器。当前语言没有可用验证器时明说，并用生成输入测真实代码，不手写函数的模型来测。
- 性质必须在每个规模都成立、界不够时，可能需要证明（Lean 4 一类）。
- 优先仓库开发者能装能跑的工具，并告诉用户为什么选它。

## 什么算做得好

- **贴着代码**。模型或证明的每一部分都指向评审者能打开的代码；验证里当作不可分一步的，在代码里也是一步；名字用这个仓库的。
- **能失败**。从没见过它失败的检查什么都证明不了。每条性质都要在一个弄坏的变体上演示失败，如删掉一个检查、调换两步顺序。
- **发现就是发现**。当前代码破了性质时，用代码的说法报反例。把性质或模型改弱到通过、或顺手改产品代码，都不在本技能范围内（用户明确要求改产品代码时除外）。
- **范围诚实**。说清验证了什么、在什么界和假设下、漏了什么。通过覆盖的是模型或界，不是整个系统。
- **不用工具也能读**。性质和危害各用一句人话说清；反例讲成代码说法的一串短步骤。
- **重跑便宜**。一条命令、可复现的工具版本、短到下一个 agent 每次相关改动都愿意跑的时长。
- **与代码同步**。记录每条检查覆盖哪些文件和函数，以及上次确认「验证描述的是这些代码」时的提交。覆盖的代码在该提交之后变了，下一个 agent 能看出来验证需要复查。

## 生成验证技能

写一个项目本地技能，落在项目仓库内（项目既有技能目录，或 `skills/formal-verify-<area>/`），随项目走。frontmatter 写明区域和何时使用。只看这个技能，下一个 agent 要能判断：一次改动是否触及被验证的代码、怎么跑检查、怎么区分真 bug 和建模错误、意图内改动时怎么更新验证。覆盖记录和同步提交写进技能，并写明：同步提交只在确认验证描述新提交代码之后才前移。用这个仓库真实的命令、路径和名词，不留占位符。

检查是 TLA+ 模型时，在生成技能里写明用 statechart 技能读结果：它把检查器发现的每条不变量违反呈现为最短路径的人话版；检查通过时画系统在状态间如何移动的图。只按名字引用 statechart，它的命令、选项和路径随版本与机器变，不抄进生成技能或脚本。

## 交接前先证明

按生成技能的写法，以下一个 agent 的身份完整走一遍，对象是一个在真实代码里弄坏性质的临时改动：检查必须抓住它。然后撤掉临时改动，确认检查回到起点——通过，或只在将要报告的发现上失败。没跑过的验证技能只是草稿。检查漏抓或某步跑不通时，修技能或验证本身。

## 交接

告诉用户：验证了什么、用了什么工具及为什么、界是什么、检查发现了什么（人话）、怎么跑、没覆盖什么。只在发现了接近的第二个目标时才建议它。改动之后验证与代码脱节时，用同样的覆盖记录与同步提交流程把验证带回与代码一致。

## Mini rules (Paseo / local agent apps)

- Sub-agent work goes through Paseo dispatch: state provider/model/thinking/role, set a watcher in the same turn, seat routing follows orchestration v8 (light audit on free Ember; architecture sketches on Gemini/GPT/Opus-guest seats). Coding in an isolated worktree on its own branch, never main, never auto-merge/push/deploy/delete; money/push/deploy/delete/live trading pause for the user's order.
- The worker never verifies its own work; acceptance is on the outcome produced, with evidence. Review findings count only when proven by a run; unproven critique is listed as 待证假设 and does not block or enter PASS/FAIL. Every stage of multi-stage work may terminate (not a bug / cannot repro / fix risk too high = stop and report where and why).
- Evidence delivery is the same three-part format as the Muse side: conclusion / evidence / uncovered scope, evidence files in the task workspace persistent directory (long tasks never in /tmp).
- Driving layer by project: local services via project CLI, logged-in pages via ego lite (`ego-browser`), visual judgement via cua-driver, public pages by script. Built-in agent-app browsers are for a quick look, not acceptance.
- Shift Left is the standing rule recorded once in the mini AGENTS.md; cite it, do not restate a second version.
