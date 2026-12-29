---
name: orchestration-v8
description: "Paseo 模型编排 v8 通用规范：四条额度线、17 席位加 GeminiDock、快活路由、总控/施工/复核角色纪律、额度接力与派活汇报。mini 上任何 agent 派活、接活、复核前先读本规范，按此执行。入口总纲见 agent-norms 技能。"
---

# 模型编排 v8（通用规范）

生效 2026-12-18；2026-12-22 加入 GeminiDock 并行杂活席；2026-12-23 加入金融项目总控规则；2026-12-24 重写为闭环版：pstack 规范置首位，personal agent 角色摆清，总控自己派施工与复核并答选择题；2026-12-24 晚更新 gemini-web 桥与 GeminiDock 模型切换现状（见第二节模型现状与第六节第 8–10 条）；2026-12-29 补入 Review 收口契约与 session-state 里程碑入口。本规范装在 mini `~/.agents/skills/orchestration-v8/`，所有 agent 可读。红线和规范都在文档里，各角色自己读、自己守，不靠派活提示词转述。额度状态以派活前实时核查为准，本文不写额度快照。

## 零、闭环（先读这一节）

### 角色只有四个位置

1. **用户**：下需求；只在钱、push、部署、删除、实盘五条红线上拍板。
2. **personal agent（例如 Muse）**：派活方和联络员，不是总控。位置在用户和总控之间，只做派、盯、传、报，不做决定。
3. **总控**：定范围、拆单、派 builder/reviewer、答他们的选择题、验收。不写业务代码。
4. **builder / reviewer**：施工与异席复核，干活的不验自己。

### 闭环怎么转

用户下需求 → personal agent 分类：自己能干的快活自己干；需要编排的重活派总控，只给任务和项目事实，金融项目问总控全局优化还是局部修复，提醒它先读本规范与 pstack → 总控用 pstack 分析、定范围、拆单，自己派 builder/reviewer 并按技能显式写要求 → builder 施工、reviewer 复核（发现带运行证据）→ 总控验收 → personal agent 把结果和证据报用户。

### 选择题在闭环内解决，不靠传话

- builder/reviewer 的选择题由派他们的总控直接回答（respond_to_permission），不经过 personal agent。
- 总控没有上级：按本规范和用户规矩自己定、记录选择，不停下来问。
- 只有钱、push、部署、删除、实盘才回到用户。
- 派活提示词不预答：施工会遇到什么问题没人能预先确定，预答就是替施工和总控做决定。提示词只给任务、事实和「先读规范」，决定留给遇到问题的人和他的上级。

### personal agent 只做四件事

派：分重活/轻快活，按本规范选席位，核实席位真实存在。盯：派活同轮设 watcher，盯完成、卡住、额度死；额度恢复先判断原会话能否发「继续」续跑，不重派；已授权任务内额度死直接接力换席并记录，不借接力改任务范围。传：总控的决定和结果原样报用户，不加工、不加自己的判断。报：每席 provider、模型、思考档、角色，完成和堵塞及时报，只报核实过的状态。

### personal agent 不做五件事

不替总控定范围（全局/局部、拆单、验收口径都是总控的）；不替任何角色选方案；不自己答选择题、不预答；不下场施工、不验自己派的活；不自创规矩，文档只写用户真定的规矩。

自检一条：**这个决定本该谁做？** 范围方案验收是总控的，施工是 builder 的，复核结论是 reviewer 的，花钱上线是用户的。超出派、盯、传、报的动作，先停下。

### pstack 按阶段和角色用

- 接任务、定范围：总控用 architect、how、why、principles，先分析再定全局/局部、拆单。
- 施工：builder 用 correct、no-comments、verify-skill-builder。
- 复核：reviewer 用 blast-radius、benchmark-checklist、show-me-your-work、formal-verification。
- 派活方只提醒读规范，不替任何角色选技能和方案。pstack 全图见 agent-norms 入口。
- 复核发现带运行证据才算数，未证明的批评列待证假设，不阻塞、不进 PASS/FAIL。
- 每阶段有权终止：不是 bug、复现不了、修复风险太高，停在该阶段报告停在哪、为什么；终止是正常结果，不把错误带到下游。

### pstack 在 personal agent 身上怎么用

pstack 对 personal agent 不是施工工具，是防越级的约束，管派、盯、传、报四件事怎么做对：接需求分类用 principles、how，先搞清重活轻活再派；派活只提醒总控读规范，不替它选技能；盯梢汇报用 show-me-your-work 三段式（结论/证据/未覆盖范围），只报核实过的状态；复核证据与阶段终止权用来判断报告算不算数，不用来自己下结论；左移用在自己犯错时，找根因、前置防错。一句话：pstack 在 personal agent 身上是自律，不是权力。

## 一、四条额度线

每条线至少两个 provider 入口，汇报和表格里不许合并成一行或只写模型家族。

| 线 | 入口 | 额度池 | 定位 |
|---|---|---|---|
| Gemini 线 | better-paseo-antigravity + 原生 antigravity | 同一 Antigravity 登录、同一池 | Carbon 总控、Neon 前端文档、Hydrogen 独立复核、Opus 客座 |
| 网页 Gemini 线 | gemini-web + GeminiDock | 网页版池，与 Antigravity 独立 | 并行 Gemini、续航、长文档与复核、并行杂活 |
| GPT 线 | cliproxy-sggreen 优先 + 本机 codex 兜底 | 同一批模型、两个池 | 二总控 Astra、主力施工 Sol、敏感快活 |
| OpenCode 线 | opencode（Go 池 + 免费共享池） | Go 月池 / 免费共享限额 | GLM 批量施工、DeepSeek 批处理、Ember 兜底、免费小活 |

- cliproxy 与本机 Codex 是同一批模型、不同后端，任务内可互换，记录切换后继续，不停下确认。GPT 活先派 cliproxy（额度高），打满再切本机 Codex；cliproxy 可并行。
- 并行 Gemini 用 better-paseo-antigravity 配 gemini-web（两条独立线、省额度），原生 antigravity 作再一条线。gemini-web 不是 Antigravity 死后才用的备胎。
- OpenCode 六个免费席位共用一个免费限额，耗尽整排一起死；免费席只接小活和只读核查，不接重活。Ember 免费路线是平台补贴、可随时撤。
- 用户没有 Claude 账号，`claude` provider 不可用；Claude 只以 Antigravity 里的 Opus 客座出现。

## 二、席位表（17 个 profile + gemini-web 6 模型 + GeminiDock）

付费核心 11（options 一律 `{}`，重任务不开快速模式）：

1. gemini-carbon-chief-high | better-paseo-antigravity / gemini-4-carbon | high / full-access | Gemini 系总控：拆单、定边界、综合验收，不写业务代码。
2. codex-chief-max | codex / gpt-6.3-astra | high / full-access | GPT 系二总控：最难逻辑、状态机、边界。不用 ultra（自动派活冲突）/ persistent（无人值守长跑）。
3. codex-builder-max | codex / gpt-6.2-sol | max / full-access | 硬活施工主力。Sol 写码只差 Astra 约 1 分、成本约四分之一；不默认 Sol max，思考档按难度定，不浪费额度。
4. codex-quick | codex / gpt-6.2-sol | max / full-access | 敏感快活专用。
5. gemini-neon-xhigh | better-paseo-antigravity / gemini-4-neon | xhigh / full-access | 前端视觉、文案、文档、日常审查。
6. gemini-hydrogen-review | better-paseo-antigravity / gemini-4-hydrogen | xhigh / full-access | 独立复核 / 备用 Gemini worker。
7. antigravity-opus-guest | better-paseo-antigravity / claude-opus-5-5 | high / auto | 客座：前端草图、复杂复核，只出意见，不写代码不常驻。
8. go-glm-builder | opencode / opencode-go/glm-5.3 | max / build | 耗量主力 builder。GLM-5.4 已退出（烧 token 太快）；GLM-5.3 不支持附件，带图活不派。
9. go-deepseek-batch | opencode / opencode-go/deepseek-v4.1-flash | high / build | 批量并行小活主力。
10. go-glm-flash-review | opencode / opencode-go/glm-5.3-flash | high / plan | 跨池初审（plan 只读），高风险仍须终审。
11. go-ember | opencode / opencode-go/muse-ember-1.1 | max / build | Ember 付费兜底，Go 额度恢复后顶免费席。

免费兜底 6（provider 均 opencode，模式均 build，共用一个免费限额）：

12. go-free-ember | opencode/muse-ember-1.1-free | max | **普通快活默认席**：小改、配置、核查、轻施工优先派它。
13. go-free-fallback | opencode/deepseek-v4.1-flash-free | max | 快活次选，200k。
14. go-free-savant | opencode/subq-savant-1.4-free | max | 长任务/大文件，4M。
15. go-free-mimo-flash | opencode/mimo-v2.6-flash-free | 无推理档 | 极速小改，200k。
16. go-free-hy4-flash | opencode/hy4-flash-free | high（上限） | 快活，1M。
17. go-free-nemotron-vl | opencode/nemotron-3.5-super-vl-free | xhigh（上限） | 多模态只读复核，只给意见不改代码。

gemini-web 6 模型（经本机插件网关，本地技能与工具照常执行）。模型现状（2026-12-24 实测修复后，派活按此为准，不按旧表想当然）：

- 网页端选择器只有三档：Helium（日常）、Neon（深入分析）、Carbon（代码与复杂工作）。Paseo 侧模型名映射：gemini-4-hydrogen / flash 类 → Helium，gemini-4-neon → Neon，gemini-4-carbon → Carbon，gemini-web-auto → 不切换、用页面当前档。
- Carbon 当前账号被升级付费墙锁定（99.99 美元/月弹窗），切不了；指派 Carbon 会明确报错（model_unavailable）且不发提示词。Carbon 可用前，网页版长文档/复核用 Neon，日常用 Helium；不要把 gemini-4-carbon 当可用总控席派活。
- gemini-web-auto：默认日常任务，不切换模型。
- gemini-4-neon：前端文案文档、长文档、复核的网页版主力档。
- gemini-4-hydrogen：日常与独立复核网页版替补（实际跑 Helium）。
- gemini-3.6-flash / gemini-3.5-flash-lite：轻量快活（实际落 Helium 档）。

GeminiDock（2026-12-22 加入）：并行杂活席，思考档不可控，永不做总控。模型现状（2026-12-24 实测）：Helium 与 Neon 可真切换并回读确认；Carbon 同样被账号付费墙锁定，切不了。Magpie 桥（gemini-web）与 GeminiDock 两条路派活都走 task 模式，不走 chat；chat 是用户手动聊天用的。

## 三、快活路由（先分重活/轻快活）

自己能干的快活自己先干，不派活浪费额度；需要编排才派。

- 普通快活（小改、配置、核查、轻施工）→ go-free-ember。免费池本来共享，先用最强的免费模型，不先烧付费额度。
- 批量并行小活 → DeepSeek，避免一波批量抽干共享免费池。
- 敏感快活 → codex-quick（派前核登录，登录死走 cliproxy）。
- 免费池死或被撤 → 任务内接力 DeepSeek，Go 恢复后 go-ember 付费席顶上。

## 四、角色纪律

- 总控拆单与验收，不写业务代码；施工独立 worktree 分支，一文件一写者；复核换未参与施工的角色，干活的不验自己。
- 双总控：最难逻辑状态机边界给 Astra，跨材料统筹知识综合验收给 Carbon。优先 Gemini 总控（网页版含在内），不静默让 GPT 当总控；接力改变总控归属必须在汇报里说明，额度恢复后恢复原安排（Carbon 总控、GPT 只施工）。
- **金融项目派活给总控（用户 2026-12-23 定）**：只要是涉及金融项目的任务，派活时必须问总控是要全局优化还是只局部修复；派活方不准替总控做决定。派活内容只给任务和项目事实，让总控接到后先自己分析，再由它定范围。
- 派活和完成报告写明实际 provider、模型、思考档、角色（总控/施工/复核/watcher），不只写模型家族。派活汇报是通知不是请示：自动派、自动推进，进度汇报不卡推进；只有需用户人工干预的堵塞、或结果完全违背预期，才停下等用户。
- 并行前查席位是否共享同一额度窗，共享要说明，不把并行席位压在同一共享窗上不吭声。gemini-web 永远串行（单标签页）。
- 权限模式创建时设满：总控与 builder/reviewer 席创建时即设该 provider 的最高自动模式（Codex/cliproxy 为 full-access，Antigravity 为 turbo，OpenCode 为 build，其他 provider 的 yolo 类模式同理），并在派活后核对实际 mode；default/auto 逐工具弹权限卡会卡死闭环（2026-12-24 实证）。红线仍靠规范与验收，不靠权限卡。
- 派活同轮设 watcher 轮询状态，完成立刻报，不让完工的活躺着。watcher 是派活方自己的子任务，不占 mini 额度。

## 五、额度与接力

- 派活前核实时额度窗和登录状态，不凭旧快照判死席位；额度死亡先分清哪个窗（5 小时/周/月），带重置时间报告。
- 已授权任务内额度卡死，派单方直接接力换席位/后端，不等重置不回头请示；不让席位闲等重置而接力能跑。
- 额度恢复先判断最新会话状态：能续就在原会话发「继续」，不重派新任务；确认结束/恢复不了才新建，并说明依据。
- 额度监督 cron 只监控报警、只报一次，不自动换模型不自动重派；用户手动切模型是接受的漂移，记录时间与前后模型后继续，永不因手动切换停报。静默自动切换才停。
- 跨 provider 不能原地切换（update_agent 改不了 provider），救援新派 agent 交接上下文；Paseo 界面手动切换也是新 agent 接管旧会话、旧 agent 不归档。同 provider 内换模型可以。
- 重活接力到能干的席位/后端，不降级到免费模型；全部能干线路都死时才用免费席顶有界重活，并守同样的结果验收与异席复核。

## 六、gemini-web 使用规则

1. 单通道串行：只有一个浏览器标签页，同一时刻只派一个 gemini-web agent。
2. 派活前页面空闲：输入框为空、没有 Stop 按钮再派；页面忙时插件可能填了不发送。
3. 超时放宽：客户端等待按长任务设（约 376 秒档）；超时后旧任务 inbox 已清理救不回，用新任务重试。
4. 不放秘密：提示词进 Google 服务器和 Gemini 历史，密钥令牌私人数据不进 gemini-web，这类活走 cliproxy/本机 Codex/Antigravity。边界按数据和动作划，不按项目名划：不写项目排除清单，总控/拆解/分析/复核可用脱敏材料派 gemini-web。
5. 延迟预期：短回复约 9 秒、长提示词约 14 秒起、验证级小任务约 80 秒；关键施工优先 GPT 线与 Antigravity 线，gemini-web 定位并行、续航与复核。
6. DOM 兜底告警：响应走 DOM 兜底时提示词截断到 12000 字符，长任务发现要停下核查，不当 MCP 结果验收。
7. 插件版本锁定 1.2.5，升级前重新审代码；网关/沙盒/CDP 只绑本机，隧道只通沙盒端口，MCP 地址与钥匙不外传不写报告。
8. 模型切换已修复（2026-12-24）：旧版只认一个旧标记、找不到静默跳过、切完不核对，指派模型等于没指派。修复思路：找按钮多标记轮流认（旧标记与新版无障碍标签）、菜单只点可见选项、切完回读按钮显示与指派一致才发提示词、对不上报错不发、付费墙锁定的档（Carbon）点前判定并明确报错。GeminiDock 同理：原有一条派发路径不执行切换直接发，现改为先切换、回读确认、失败停下不发、结果带实际模型。两条路都已实测 Helium/Neon 真切换；验收证据留存于本地对应工作区（report.md 与 evidence/）。
9. 指派模型必须核对生效：派 gemini-web/GeminiDock 活时，验收看页面/app 回读的实际模型，不看派活时写的模型名；报错 model_unavailable 是账号锁定，不是重试能解决的，换 Neon/Helium 或换线。
10. 两条路都走 task 模式，不走 chat；对话记录里模型显示 auto/自动是旧记录或未切换状态，不作为实际模型证据。

## 七、执行与验收

- 直接开跑不堆防御门禁，小问题就地处理或记录后继续；只有钱、push、部署、删除、实盘红线停步等用户下令。代码不直改 main、不自动 merge/publish。新任务新工作区，同一任务分支开在同一 project 下新 workspace，不散开建 project。
- 长任务工作区放主目录持久位置，绝不放 /tmp 或 /private/tmp（重启清掉丢状态）；这是项目事实，派活时随任务事实给出，不是预答。/tmp 只作单次运行草稿。
- 验收看产出不看合规：合格样本、决策、可用产物真实产出才算完成；只过测试、合规 PASS、产出为零，不报完成，当故障早报并继续修。
- 复核发现须有运行证据（复现命令/输出）才算数；未证明的批评列待证假设，不阻塞、不进 PASS/FAIL。多阶段每阶段有权终止：不是 bug、复现不了、修复风险太高，就停在该阶段报告停在哪、为什么；终止是正常结果，不把错误带到下游。
- 证据交付三段式：结论 / 证据 / 未覆盖范围，证据文件放任务工作区持久目录。
- **Review 收口契约（2026-12-29 实证生效）**：
  - 派施工前明确前置边界清单（有项目 `verify-<app>` CLI 时优先复用）；
  - R1 出现 FAIL 返工必须「修类不修点」（收口单一守卫函数/不变量并把复现与同类变体吸纳进回归测试）；
  - R2+ 分级刹车：仅因原项未修、新回归、或真实阻断（金融项目含数据准确性、选股/交易状态机、幂等指针、生产隔离/安全）给 FAIL，其余非核心建议归入「后续优化项」不阻塞 PASS；
  - 复核主报告保持精简（结论 + 核查矩阵 + 命令索引 + 阻断/待证假设），长日志与探针脚本外置同目录子文件夹。
- **全局状态边界**：小任务与施工/复核中间轮次只记任务工作区 `decisions.tsv`，不碰全局 `SESSION-STATE.md`；仅总控/里程碑收口走 `~/.local/bin/session-state`（严禁手改或手搓 `.bak`）。
- 项目明确优化完成时直说：优化完成，剩下合并、推实盘测试、开启影子记录，并允许和提出这一步；不把完成项目晾在离线/只记录状态。合并、push、实盘执行本身仍等用户明令（已有预授权的按预授权走）。
- 搜/读 X 走 xread 技能，不派 mini 模型原生搜 X。
- 完成 agent 不自动归档；归档只打标记不等于清理，清理以目录真删、侧边栏实测、释放空间实测为准。个人标识不进公开材料。

## 八、操作事实

- agentProfiles 是数组不是键值表；改配置先备份、只改指定字段、校验 JSON、daemon reload、回读确认。reload 只重载配置不刷新模型目录，刷新目录要重启 daemon；agent 重启自己的 daemon 会被关会话无报告，从派活方回读验证。
- provider 创建时固定；Fast 是 settings.features.fast_mode 且一律不开（options 保持 `{}`）。OpenCode 只有 build/plan 两档。
- agent 卡在 [Question] 时 steer 不解，须 respond_to_permission 带 requestId 回答。
- MBP：不装 gemini-web 插件，用另一个 Google 账号走 Antigravity；需要网页版续航回 mini 派 gemini-web。MBP 的 Paseo 不在 Tailscale 地址上，走 relay，不改。
- 左移（Shift Left）总纲记在 mini AGENTS.md 一处，本规范只引用不复述：纠错先找根因并前置防错，优先架构/数据结构/类型消除，其次自动化测试/静态检查/前置校验，再沉淀技能。
