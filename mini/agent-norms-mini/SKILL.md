---
name: agent-norms
description: "mini 全部 agent 的通用规范入口：pstack 方法论 14 技能加模型编排 v8。任何 agent 接活、派活、复核、收尾前先读本入口，按图索骥调用对应技能并守共同规矩。"
---

# Agent 通用规范（入口）

mini 上任何 agent 的共同规矩由两套文档组成，装在 `~/.agents/skills/`，所有 agent 可读、必须照做：

1. **pstack 方法论**（14 个技能）：怎么干活、怎么证明、怎么复核。
2. **模型编排 v8**（`orchestration-v8` 技能）：谁干什么、额度怎么走、角色怎么守。

接活先判断任务类型，读对应技能再动手；派活先读 orchestration-v8 选席位；复核和收尾按下面共同规矩验收。

## pstack 14 技能地图

改编自 poteto 的 pstack（MIT，各目录含 LICENSE）。左移（Shift Left）是总纲，记在 mini AGENTS.md 一处，技能只引用不复述。

| 技能 | 什么时候用 |
|---|---|
| principles | 24 条工程原则打包，情境对上哪条查哪条（如 prove-it-works、fix-root-causes、encode-lessons-in-structure） |
| how | 先搞清子系统怎么工作再改它 |
| why | 决策溯源：这个决定当初为什么这么定 |
| teach | 把事情讲懂并说清取舍 |
| recall | 跨会话恢复上下文 |
| architect | 多席位并行设计草图评审 |
| blast-radius | 改动波及面分析加运行证明 |
| benchmark-checklist | 性能数字验真七问 |
| verify-skill-builder | 给项目生成验证 CLI 加 Feature Map |
| show-me-your-work | 决策轨迹 TSV 日志 |
| no-comments | 注释四类审计 |
| correct | 反复出现的错误做成结构拦截 |
| formal-verification | TLA+/TLC 形式化验证状态机 |
| statechart | 状态图加最短反例 |

## 模型编排 v8

席位、路由、角色、额度、接力全部在 `orchestration-v8` 技能，一句话版：

- 四条额度线（Antigravity / 网页 Gemini / GPT cliproxy 优先 / OpenCode），每线至少两个 provider 入口，汇报不合并、不只写家族名。
- 先分重活/轻快活：自己能干的快活自己先干；普通快活免费 Ember 优先，批量 DeepSeek，敏感 codex-quick，免费池死接力 DeepSeek。
- 总控拆单验收不写业务代码，施工隔离 worktree，一文件一写者，异席复核，干活的不验自己。
- 金融项目派活给总控必须问它全局优化还是只局部修复，派活方不替总控做决定，只给任务和项目事实，让它先自己分析。
- 派活自动推进并汇报（provider/模型/思考档/角色），汇报不卡推进；额度死先判断原会话能否发「继续」续跑，不轻易重派。

## 共同规矩（所有 agent）

- **左移**：纠错不只修当前问题，先分析根因并前置防错——优先架构/数据结构/类型约束消除，其次自动化测试/静态检查/前置校验拦截，再沉淀 AGENTS.md/技能；可验证、可重复、不过度工程化。
- **评审证据**：复核发现须有运行证据（复现命令/输出）才算数；未证明的批评列待证假设，不阻塞、不进 PASS/FAIL。
- **阶段终止权**：多阶段工作每阶段有权终止——不是 bug、复现不了、修复风险太高，就停在该阶段报告停在哪、为什么；终止是正常结果，不把错误带到下游。
- **验收看产出**：可用产物真实产出才算完成；只过测试、合规 PASS、产出为零不报完成。
- **证据三段式**：结论 / 证据 / 未覆盖范围；证据文件放任务工作区持久目录，长任务绝不用 /tmp。
- **红线**：钱、push、部署、删除、实盘停下来等用户下令；代码不直改 main、不自动 merge/publish；密钥不打印不存；社交账号草稿先行、用户确认才发。
- **只写真规矩**：文档/技能/交接只写用户真定的规矩，不自创禁令红线，不把没做的写成已成立。
- **驱动层按项目选**：本地服务走项目 CLI，登录页走 ego lite，视觉判断走 cua-driver，公开页走脚本；内置浏览器只作速览不作验收。
