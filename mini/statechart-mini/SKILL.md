---
name: statechart
description: "Check a TLA+ model with TLC or a Lean 4 proof and draw it as Mermaid: state chart plus shortest counterexample paths in plain words for TLA+; plain-language lemma graph, proof tree, gaps, failing steps, and custom axioms for Lean 4. Use after formal-verification modeling, or when asked to draw a state machine or explain a proof. 状态图、最短反例、Mermaid 状态机图时用。"
---

# Statechart — 状态图与最短反例

Adapted from pstack `statechart` by poteto / Lauren Tan, MIT; see LICENSE in this folder.

把 TLA+ 系统在状态间如何移动、或 Lean 4 证明如何成立，画成 Mermaid 图并用操作者的话讲清。固定输出三件：Mermaid 状态图、最短反例路径（有违反时）、人话说明。

**工具链现状**：本技能只装文档，TLC / Lean 工具链试点时再装。试点安装计划与 formal-verification 技能一致：Java 运行时 + `tla2tools.jar` 放 `~/workspace/tools/`，ensure 脚本检查就位与固定版本/校验和、缺失时重装并冒烟验证，幂等可重跑；Lean 4 按需再装。工具链未装时，本技能先用于写规格、定标签和读已有 TLC 输出，实际运行等试点安装后。

## TLA+ 流程

在仓库外的临时目录写 TLA+ 规格与配置，用 TLC 运行（试点后命令形如 `java -jar ~/workspace/tools/tla2tools.jar -config SPEC.cfg SPEC.tla`，以 ensure 脚本确认的实际路径与版本为准）。

### 写规格

- 操作者同意的每条规则写成一条 `INVARIANT`。规则可以查界面、结果、存储值或消息。规则需要的变量就加；规则保持原样陈述，不为通过而改弱。
- `Next` 写成动作的析取，如 `YouPressPlay \/ YouPressStop`，否则 TLC 把每步都叫 `Next`，反例读不出发生了什么。
- 没有出边的状态会破 `NoDeadlock`，哪怕它是合法终态。给终态加一个 no-op 动作进 `Next`，如 `Done == phase \in {"paid", "failed"} /\ UNCHANGED vars`，并给它人话标签。
- 常量保持小，或加 `CONSTRAINT` 界定范围：TLC 会探索破规则之后的状态，无界模型可能跑不完。`VIEW` / `SYMMETRY` 会把等价状态折叠成一个代表，箭头可能指向代表而非实际到达的状态，报告里注明。

### 画图：标签用操作者的话

先定一张标签映射：每个模型状态归到一个操作者看得懂的状态名（如「付款中」「已付款」「租约持有、写入待完成」），不带变量名；每条动作归到一句操作者看到的事（如「你按下播放」「连接失败」），不带代码或 TLA+ 动作名。产生同一图转移的动作共用同一标签、共用一条箭头。步需要条件时在标签后用括号补操作者的说法，如「你按下播放［文件加载中］」；决定目标状态的取值在标签里点明结果，如「名册读取失败」。

图形状按系统选：平坦状态图；父状态分层（状态名按层级拆）；或并行区域（每个区域一个维度，如播放与音量）。

箭头控制在 20 条以内：先粗化状态标签，合并行为相同的取值，去掉操作者不需要的细节。bug 路径上的每个状态和每个标记都保留；破不同规则的状态不合并。图仍太挤时隐藏不需要的步（如全局重置、重复箭头），并遵守：每个图状态仍可从起始状态沿箭头到达；每个在模型里能走的图状态至少留一条出边；一条箭头背后的步要么全隐藏要么全不隐藏；隐藏的步在交接里列明。停留在同一状态标签内的步在图上不出现，需要操作者看见时把标签拆细。

### 读 TLC 结果

- 每条被破的规则给一条最短反例路径：从初始状态编号列到破规则的状态，每步用动作的人话标签，末尾点明破了哪条规则、规则的操作者说法是什么。TLC 默认给的反例即最短路径之一。
- 一条规则破了之后，把它从配置里暂时去掉重跑，继续找其他规则的违反，直到没有规则破；重跑给状态数上限（如 10 万个不同状态），触顶或出错时把没查完的规则列为「未检查」——它们可能成立也可能破，图上不标记。缩小模型或移走已破规则再查。
- 状态标记：其背后每个模型状态都破规则的标 `breaks`，只有部分破的标 `mayBreak`；图例列每种标记破的规则，交接里逐状态说明破哪条。
- 状态总数超过约 500 时整图不可读：只画 bug 路径，无违反时不出整图、报告状态数与每条 bug 路径；缩小模型再画整图。
- 原始 TLC 输出留档备查；图上没画出的被破规则，其反例输出单独留一份。

模型描述的是真实代码时，把每条 bug 路径按步在真实代码上重放成测试或现场复现；bug 没发生时，先当模型写错了，直到证明不是。

## Lean 4 流程

对 `.lean` 文件里一个定理出图，固定三件加一份报告：

- **引理图**（`lemmas.mmd`，`flowchart TD`，上限约 60 节点）：定理依赖关系，每条引理先给人话摘要再给短名，图例注明「箭头表示使用」。实线边只跨编译器辅助项，点线 `via def` 边跨用户定义，粗边追踪最短未证路径。
- **证明树**（`proof.mmd`，上限约 40 块，有 tactic 步时）：盒子里是人话主张、新假设、引用的引理和结果（已证 / 未证缺口 `sorry` / 失败步 / 开放目标 / 依赖未证缺口）；原始 tactic 行按需附上。
- **报告**：审计结论、最短未证路径、完整公理清单、未截断的假设与目标、每块的 tactic 脚本、引理陈述、针对该定理的 Lean 诊断。

人话标题、主张摘要、分组名、分支说明可以放一份 view 映射里，但 view 的权限有界：目标定理、带 `sorry` 或失败步的节点、自定义公理、native 计算节点、依赖未证缺口或公理的引理，view 都隐藏不了；view 改不了信任等级，状态颜色与信任标记始终来自 Lean 的事实。view 隐藏干净的辅助引理时，传递依赖边要桥接过去，公理清单保持完整，隐藏数写进图例与报告。

审计结论分三档：闭合证明（只用 `propext`、`Classical.choice`、`Quot.sound`）；审计发现（`sorry`、目标定理里的失败步、开放目标、`native_decide` / `Lean.ofReduceBool` 一类未查的 native 代码、自定义公理）；输入无效（参数错误、view 违规、定理缺失或歧义）。tactic 抽取会 elaboration 包内代码，所以 Lean 图是解释证明的，不替代独立构建与公理验证关口。

## 交接

给操作者：图本身、Mermaid 文本、重新生成文件的命令。

- TLA+：每个 bug 一行——规则、规则的操作者说法、编号的最短路径。说明模型漏了什么、隐藏了哪些步。
- Lean 4：先引理图，证明树作可选下钻。列每条未证路径与审计结论，注明 view 隐藏的辅助引理数。

图表以 `mermaid` 代码块呈现；操作者要图片或图大到文本读不了时再渲染成图。

## Mini rules (Paseo / local agent apps)

- Sub-agent work goes through Paseo dispatch: state provider/model/thinking/role, set a watcher in the same turn, seat routing follows orchestration v8 (light audit on free Ember; architecture sketches on Gemini/GPT/Opus-guest seats). Coding in an isolated worktree on its own branch, never main, never auto-merge/push/deploy/delete; money/push/deploy/delete/live trading pause for the user's order.
- The worker never verifies its own work; acceptance is on the outcome produced, with evidence. Review findings count only when proven by a run; unproven critique is listed as 待证假设 and does not block or enter PASS/FAIL. Every stage of multi-stage work may terminate (not a bug / cannot repro / fix risk too high = stop and report where and why).
- Evidence delivery is the same three-part format as the Muse side: conclusion / evidence / uncovered scope, evidence files in the task workspace persistent directory (long tasks never in /tmp).
- Driving layer by project: local services via project CLI, logged-in pages via ego lite (`ego-browser`), visual judgement via cua-driver, public pages by script. Built-in agent-app browsers are for a quick look, not acceptance.
- Shift Left is the standing rule recorded once in the mini AGENTS.md; cite it, do not restate a second version.
