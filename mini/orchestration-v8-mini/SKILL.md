---
name: orchestration-v8
description: "Paseo 模型编排 v8 通用规范：任务路由决策表、四线加 Dot 补充通道、20 个 profile 席位表、角色纪律、额度接力与 gemini-web/GeminiDock/Dot 专项规则。任何 agent 派活、接活、复核前先读本规范。共同规矩与 pstack 见 agent-norms；personal agent 双帽子细则见 personal-agent-norms。"
---

# 模型编排 v8（通用规范）

现行版本 `2026-12-31`，装在 `~/.agents/skills/orchestration-v8/`。共同红线、pstack 14 技能、Review 收口契约、左移总纲与状态边界见 **`agent-norms`**；personal agent 双帽子细则见 **`personal-agent-norms`**。本文只管**模型编排、席位路由、额度接力与通道硬规则**，每条规则只述一次；额度以派活前实时核查为准。

## 零、闭环与角色分界

1. **用户**：下需求；只在**钱、push、部署、删除、实盘**五条红线上拍板。
2. **personal agent（如 Muse）**：分流快活/重活；重活戴「派活联络员」帽只做**派、盯、传、报**，独立小活戴「单点直办工兵」帽直办并守升级止损线（细则见 `personal-agent-norms`）。
3. **总控**：用 pstack 定范围、拆单、派 builder/reviewer、答他们的选择题、验收；不写业务代码。
4. **builder / reviewer**：施工与异席复核，干活的不验自己。

**闭环**：用户下需求 → personal agent 分类（快活自办或派快活席；重活只给任务、项目事实与「先读规范」派总控，金融项目须问总控全局优化还是局部修复）→ 总控分析拆单并派工 → builder 施工、reviewer 异席复核 → 总控验收 → personal agent 原样报结果。

**选择题**：builder/reviewer 的选择题由派他们的总控直接用 `respond_to_permission` 回答；总控无上级，按规范自决并记录；派活提示词**严禁预答**；仅五条红线回用户。

## 一、任务 → 通道 / 席位路由决策表（派活先看此表）

自己能干的快活自己先干；需要派活时按任务性质直接命中首选席位，不再把所有复核和长分析堆到 Antigravity 或 GPT 线。

| 任务类型 | 首选席位 / 通道 | 备选 / 接力 | 硬边界 |
|---|---|---|---|
| **统筹拆单 / 综合验收（总控）** | `gemini-carbon-chief-high`（Antigravity Carbon） | `codex-chief-max`（最难逻辑/状态机） | 总控不写业务代码；优先 Gemini 总控，GPT 顶替须明示并在恢复后归位；金融项目须让总控自定全局/局部 |
| **核心写码 / 含密钥或高敏任务** | `cliproxy-sggreen`（Sol/Astra）优先 → 本机 `codex-builder-max` | `go-glm-builder`（耗量主力，无图） | Sol 思考档按难度定不盲开 max；含密钥/私密数据严禁进网页 Gemini 或 Dot |
| **脱敏只读复核 / 异席审查 / 长文档与文案** | **`gemini-web-neon-review`**（串行 1 路）与 **`gemini-dock-neon`**（可并行 1–2 路）**默认优先** | `gemini-hydrogen-review` / `gemini-neon-xhigh` / `go-glm-flash-review` | 网页池独立于 Antigravity，不再默认全压 `gemini-4-hydrogen`；禁放密钥与私人凭据 |
| **脱敏多视角深调研 / 需 2–6 子代理并行长分析** | **`dot-track-a`**（`gpt-6.2-astra-max` 内部子代理） | `gemini-web-neon-review` + `gemini-dock-neon` | 走 `pack → run/ingest` 文件级串行交接；严禁要求触碰本地 Codex/Work；禁密钥 |
| **低敏轻快活 / 轻量并行核查** | `go-free-ember`（免费默认）或 **`gemini-dock-helium`**（并行不耗免费池） | `go-deepseek-batch`（批量防抽干免费池） | `gemini-dock` 锁屏不可用；免费池死切 DeepSeek，Go 恢复由 `go-ember` 顶上 |
| **敏感快活** | `codex-quick`（登录死走 `cliproxy-sggreen`） | — | 派前核登录 |
| **前端草图 / 复杂二意见 / 多模态只读审** | `antigravity-opus-guest`（只出意见） / `go-free-nemotron-vl` | `gemini-neon-xhigh` | 不写代码不常驻 |

## 二、四条额度线 + Dot 补充通道

汇报与表格里不许合并不同 provider 或只写模型家族。

| 线 / 通道 | 入口 | 额度池 | 定位 |
|---|---|---|---|
| **Gemini 线** | `better-paseo-antigravity` + 原生 `antigravity` | 同一 Antigravity 池 | Carbon 总控、Neon 前端文档、Hydrogen 复核替补、Opus 客座 |
| **网页 Gemini 线** | `gemini-web` + `gemini-dock` | 网页版独立池（与 Antigravity 独立） | **脱敏只读复核、长文档与并行核查默认首选线**（非死后备胎） |
| **GPT 线** | `cliproxy-sggreen` 优先 + 本机 `codex` 兜底 | 同模型双池 | 二总控 Astra、核心施工 Sol、敏感快活；任务内可互换 |
| **OpenCode 线** | `opencode`（Go 月池 + 免费共享池） | Go 月池 / 免费共享限额 | GLM 批量施工、DeepSeek 批处理、Ember 兜底、免费快活 |
| **Dot 补充通道** | `dot-track-a` CLI + `ego-browser` | 独立月抛号 Dot 池（非 Paseo provider） | 脱敏长研究、多视角方案推演、2–6 内部子代理并行分析 |

- `cliproxy` 与本机 `codex` 任务内可互换，先派 `cliproxy`（额度高、可并行），打满切本机 `codex` 并记录，不停下确认。
- OpenCode 6 个免费席共用一个免费限额，耗尽整排一起死；只接小活与只读核查，Ember 免费路线属平台补贴、可随时撤。
- 用户无 Claude 账号，`claude` provider 不可用；Claude 仅以 Antigravity `antigravity-opus-guest` 客座出现。

## 三、席位表（20 个 Paseo Profile + Dot 通道）

### 3.1 付费核心 11（`options: {}`，重任务不开快速模式）

| Profile | Provider / 模型 | 思考档 / 模式 | 定位与硬约束 |
|---|---|---|---|
| `gemini-carbon-chief-high` | `better-paseo-antigravity` / `gemini-4-carbon` | `high` / `full-access` | Gemini 系总控：拆单、定边界、综合验收，不写业务代码 |
| `codex-chief-max` | `codex` / `gpt-6.3-astra` | `high` / `full-access` | GPT 系二总控：最难逻辑/状态机/边界；不用 `ultra`（自动派活冲突）/`persistent` |
| `codex-builder-max` | `codex` / `gpt-6.2-sol` | `max` / `full-access` | 硬活施工主力（写码只差 Astra 约 1 分、成本约 1/4）；思考档按难度定不盲开 max |
| `codex-quick` | `codex` / `gpt-6.2-sol` | `max` / `full-access` | 敏感快活专用 |
| `gemini-neon-xhigh` | `better-paseo-antigravity` / `gemini-4-neon` | `xhigh` / `full-access` | 前端视觉、文案、文档、日常审查 |
| `gemini-hydrogen-review` | `better-paseo-antigravity` / `gemini-4-hydrogen` | `xhigh` / `full-access` | 独立复核 / 备用 Gemini worker（网页池可用时优先走网页池） |
| `antigravity-opus-guest` | `better-paseo-antigravity` / `claude-opus-5-5` | `high` / `auto` | 客座：前端草图、复杂复核，只出意见，不写代码不常驻 |
| `go-glm-builder` | `opencode` / `opencode-go/glm-5.3` | `max` / `build` | 耗量主力 builder；GLM-5.4 已退，GLM-5.3 不支持附件，带图活不派 |
| `go-deepseek-batch` | `opencode` / `opencode-go/deepseek-v4.1-flash` | `high` / `build` | 批量并行小活主力 |
| `go-glm-flash-review` | `opencode` / `opencode-go/glm-5.3-flash` | `high` / `plan` | 跨池初审（`plan` 只读），高风险仍须终审 |
| `go-ember` | `opencode` / `opencode-go/muse-ember-1.1` | `max` / `build` | Ember 付费兜底，Go 额度恢复后顶免费席 |

### 3.2 网页 Gemini 独立池 3（一等 Profile，不烧 Antigravity 额度）

| Profile | Provider / 模型 | 模式 | 定位与硬约束 |
|---|---|---|---|
| `gemini-web-neon-review` | `gemini-web` / `gemini-4-neon` | `full-access` | 脱敏只读复核、长文档、第二意见主力；**严格单标签页串行** |
| `gemini-dock-neon` | `gemini-dock` / `gemini-4-neon` | `full-access` | 并行只读审计、跨池复核、带本地工具核查；2 槽复用池，可与 `gemini-web` 并行；永不作总控 |
| `gemini-dock-helium` | `gemini-dock` / `gemini-4-helium` | `full-access` | 低敏轻量并行杂活与快速核查；2 槽复用池，永不作总控 |

> 网页端模型现状：选择器仅三档（Helium / Neon / Carbon），**Carbon 已被账号付费墙锁定（报 `model_unavailable` / HTTP 422），不可指派**。`gemini-web` 另有 `gemini-web-auto`、`gemini-4-hydrogen` / `gemini-3.6-flash` / `gemini-3.5-flash-lite`（均落 Helium）；`gemini-dock` 另有 `gemini-dock-auto`。

### 3.3 OpenCode 免费兜底 6（共用同一免费限额，均 `opencode` / `build`）

| Profile | 模型 | 思考档 | 定位 |
|---|---|---|---|
| `go-free-ember` | `opencode/muse-ember-1.1-free` | `max` | **普通快活默认席**（小改、配置、核查、轻施工） |
| `go-free-fallback` | `opencode/deepseek-v4.1-flash-free` | `max` | 快活次选（200k） |
| `go-free-savant` | `opencode/subq-savant-1.4-free` | `max` | 长任务/大文件（4M） |
| `go-free-mimo-flash` | `opencode/mimo-v2.6-flash-free` | 无推理档 | 极速小改（200k） |
| `go-free-hy4-flash` | `opencode/hy4-flash-free` | `high`（上限） | 快活（1M） |
| `go-free-nemotron-vl` | `opencode/nemotron-3.5-super-vl-free` | `xhigh`（上限） | 多模态只读复核，只给意见不改代码 |

## 四、角色纪律与权限

- **边界铁律**：总控拆单与验收、不写业务代码；施工独立 git worktree 分支、一文件一写者；复核换未参与施工的角色。
- **双总控**：最难逻辑/状态机/边界给 Astra，跨材料统筹与综合验收给 Carbon；优先 Gemini 总控，GPT 顶替须在汇报里说明，额度恢复后归位。
- **金融项目派活铁律（2026-12-23）**：涉及金融项目派总控时，必须问总控要**全局优化还是局部修复**；派活方只给任务与项目事实，严禁代做决定。
- **汇报与并行**：派活与完成报告写明实际 `provider / 模型 / 思考档 / 角色`；派活汇报是通知不卡推进；并行前核实是否共享额度窗并明示；同轮设 watcher 轮询，完成即报（watcher 不占额度）。
- **权限创建即设满**：总控与 builder/reviewer 创建时即设该 provider 最高自动模式（`codex`/`cliproxy`/`gemini-web`/`gemini-dock` 为 `full-access`，Antigravity 为 `turbo` 或满权配置，OpenCode 为 `build`），派后核对实际 mode；严禁用 `default`/`auto` 逐工具弹窗卡死闭环。红线靠规范与验收，不靠权限卡。

## 五、额度与接力

- 派活前核实时额度窗与登录态，不凭旧快照判死席位；死亡分清 5h / 周 / 月窗并报重置时间。
- 已授权任务内额度卡死，直接接力换席位/后端并记录，不等重置、不回头请示、不借接力改任务范围。
- 额度恢复先判最新会话状态：能续就在原会话发「继续」，确认救不回才新建并说明依据。
- 额度监督 cron 只报警一次、不自动换模型不自动重派；用户手动切模型记时间与前后模型后继续，静默自动切才停。
- 跨 provider 不能原地 `update_agent` 切换，须新派 agent 交接上下文（同 provider 内可换模型）。
- 重活不降级到免费模型；仅全线能干席均死时才用免费席顶有界重活，且守同等验收与异席复核。

## 六、网页 Gemini（`gemini-web` / `gemini-dock`）与 Dot（`dot-track-a`）专项硬规则

### 6.1 `gemini-web` 与 `gemini-dock`

1. **脱敏边界与模式**：按数据与动作划，不按项目名划。密钥、令牌、私人凭据严禁进网页 Gemini；脱敏材料可做只读复核、分析、拆解与文档。两条网页路由派活一律走 **`task` 模式**，不走 `chat`（`chat` 留给用户手动聊天）。
2. **直连原则与实时对齐**：`gemini-web` 默认走 **Direct DOM（`dom` 模式，直接停留在 `https://gemini.google.com/app`）**，不再使用 `/devmode` 或强制 MCP 隧道；实际插件版本、当前模式（`dom`/`mcp`）、登录态与复用池状态**不在本文写死**，派活前或排障时运行 `~/.local/bin/check-external-bridges`（或 `--json`）实测对齐。
3. **并发与运行条件**：`gemini-web` 严格单标签页串行，派前确认输入框空且无 Stop 按钮；`gemini-dock` 通过本地 OpenAI Bridge（`extends: "codex"`）接入 Paseo，有 2 槽复用池、支持本地工具调用，可与 `gemini-web` 并行，但 **macOS 锁屏不可用**（退出码 11），且永不作总控。
4. **发送前真切换核对**：发送提示词前必须先切换并回读确认模型与指派一致，**对不上报错停止且不发提示词**；验收看页面/App 回读的实际模型，不看请求名或历史记录里的 `auto`。Carbon 档报 `model_unavailable`（HTTP 422）属账号锁定，勿重试，改用 `Neon`/`Helium` 或换线。
5. **超时恢复与安全基线**：长任务放宽等待（`gemini-web` 600s 档、`gemini-dock` 240s 档）；`gemini-web` 超时后旧任务 inbox 已清理救不回，**改用新任务重试**。网关/桥接/CDP 只绑本机回环；若启用可选隧道只通沙盒端口，MCP 地址与钥匙不外传不写报告；插件升级前须审代码。
6. **排障与换号速查**：`gemini-dock` 侧边栏旧槽被挤出（退出码 13）时执行 `gemini-app-run prepare-pool`；三通道换号与连接白话步骤见《三通道换号与连接手册》。

### 6.2 Dot 轨道甲（`dot-track-a`）

1. **定位与触发**：通过 `~/.local/bin/dot-track-a` + `ego-browser` 驱动 Dot 内部 2–6 个并行子代理；适用于**脱敏长研究、多视角方案推演、大文件只读审查**，非 Paseo 原生 provider。
2. **模型策略**：常驻规则（`bootstrap-rule`）与任务包头统一优先请求 **`gpt-6.2-astra-max`**（模型 `gpt-6.2-astra`，`reasoning_effort` 设为 `max`；不支持 `max` 时回退可用最高 effort）。
3. **标准闭环**：`check-login --json`（退出码 `2` 则 `--keep` 交还用户登录，绝不读账号/cookie/token）→ `pack` 打包脱敏自包含 brief → `run`（或手动投递 + `ingest`）产出 `DOT-RESULT-<slug>.md` 与 `PASEO-HANDOFF-<slug>.md`。
4. **防账本 B 硬禁令**：严禁要求或触发 Dot 启动、连接或转派给本地 Codex / ChatGPT Work；CLI 内置敏感凭据与危险桥接门禁，严禁绕过。
5. **文件级串行交接**：交接产物固定在 `<workdir>/dot-handoff/`（独立非 `main` 分支或 worktree）；本地 Builder 接手前先停前写者、先读 `PASEO-HANDOFF` 与 `DOT-RESULT`，严禁并发写同一文件。
6. **回读诚实边界**：回复须附 `DOT_SUBAGENT_READBACK` 标记；当 Dot 运行时未回传实际生效字段（`null` / `unconfirmed`）时，CLI 标为 `degraded` / `unconfirmed`，绝不拿请求参数冒充实际生效值。

## 七、执行补充与操作事实

> 共同规矩（左移总纲、pstack 14 技能、Review 收口契约、阶段终止权、三段式证据、五条红线、状态与轨迹边界）统一见 **`agent-norms`**，本节仅列编排专属补充与操作硬事实。

- **工作区与收口**：新任务在同一 project 下开新 workspace，长任务工作区放主目录持久位置（绝不放 `/tmp`、`/private/tmp`）；项目优化明确完成时直说并提出合并/推实盘/影子记录下一步（执行仍等用户明令）；小任务与中间轮次写任务目录 `decisions.tsv`，里程碑收口走 `~/.local/bin/session-state`。
- **工具与卫生**：搜/读 X 走 `xread` 技能；完成 agent 不自动归档，清理以目录真删、侧边栏与空间实测为准；个人标识不进公开材料。
- **配置变更**：`agentProfiles` 是数组（位于 `~/.paseo/config.json` 的 `daemon.agentProfiles`）；改配置先时间戳备份、只改指定字段、校验 JSON、`paseo daemon reload` 回读确认（刷新模型目录才需重启 daemon，且不由被调 agent 自启）。
- **Provider 事实**：`provider` 创建时固定；`fast_mode` 一律不开（`options: {}`）；OpenCode 仅 `build`/`plan`；agent 卡 `[Question]` 用 `respond_to_permission` 带 `requestId`，`steer` 不解。
- **AGY 模型防错**：调用 `agy`（含内置 `invoke_subagent`、`run_workflow` 与 `CreateConversation`）**严禁传入 `"pro"` 别名**，也不得在 `CreateConversation` 中省略 `model`（省略会落默认 `"flash"`，`"pro"` 在 `TieredModelConfig` 下可能被重定向至 `helium`）；`invoke_subagent`/`run_workflow` 保持 `inherit` 或写明确模型名，`CreateConversation` 与 Paseo 配置必须显式指定具体模型 ID（如 `gemini-4-neon`、`gemini-4-neon-xhigh`）。
- **MBP 事实**：MBP 不装 `gemini-web` 插件，用另 Google 账号走 Antigravity，需网页续航回 mini 派；MBP 的 Paseo 走 relay，不改。
