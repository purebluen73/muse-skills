---
name: muse-xkit
description: Read X (Twitter) without an API key or account cookies — read posts, read comments, scrape account timelines, search X in five languages, track X trends and keyword velocity, and pull Chinese-platform hot lists via free public channels (FxEmbed, Nitter instances, optional SearXNG/RSSHub). Use when the user shares an x.com link, asks what people on X are saying about a topic, wants a post's replies, an account's recent posts, or what is trending. Muse 实测可用。
---

# muse-xkit — X 工具箱（Muse 技能包）

免费免登录读 X：不用 X API 密钥、不用账号 cookie。统一入口 `scripts/xkit.py`，八条命令各有主通道+回退链写死；每条命令末尾打印 `[xkit] channel=... elapsed=...`，汇报结果时带上实际通道。

## 安装

要求 Python 3.8+、curl，无第三方依赖。

```bash
git clone https://github.com/Jonnyhlkw/muse-xkit.git ~/workspace/custom-skills/muse-xkit
python3 ~/workspace/custom-skills/muse-xkit/scripts/xkit.py status   # 先看通道健康矩阵
```

可选通道环境变量：`XKIT_SEARXNG_URL`（本地 SearXNG，需 JSON 输出；不设则自动探测 127.0.0.1:8888，`XKIT_SEARXNG_START_CMD` 指向启动脚本可自启、`XKIT_SEARXNG_AUTOSTART=0` 关闭）、`XKIT_EXA`（Exa 语义索引腿默认开，`=0` 关闭；`XKIT_EXA_API_KEY` 填免费 Key 抬匿名限流；Muse 上不设时自动用 custom.exa-mcp OAuth surrogate（2026-12-13 已连通实测，见 ~/workspace/custom-connectors/custom.exa-mcp/CONNECTOR.md）、`XKIT_EXA_MCP_URL` 换端点）、`XKIT_DDG`（DuckDuckGo html 直连腿默认开、经 Tor，`=0` 关闭；`XKIT_DDG_TOR` 改 Tor SOCKS 地址，默认 127.0.0.1:9050）、`XKIT_STARTPAGE`（Startpage 直连腿默认开、经 Tor，`=0` 关闭；`XKIT_STARTPAGE_TOR` 改 Tor 地址）、`XKIT_KEENABLE`（Keenable 搜索腿默认开，`=0` 关闭；Muse 上用 custom.keenable 连接器 surrogate，Key 不进进程，免费 $400/月约 10 万次，见 ~/workspace/custom-connectors/custom.keenable/CONNECTOR.md）、`XKIT_TAVILY`（Tavily 免 Key 腿，`=0` 关闭；`XKIT_TAVILY_API_KEY` 可选）、`XKIT_YOU`（You.com 免 Key 腿，`=0` 关闭）、`XKIT_RSSHUB_URL`（RSSHub）、`XKIT_TOR_PROXY`（SOCKS5 重试）、`XKIT_NITTER_HOSTS`（自定义 Nitter 实例表，钉死后池子不自动刷新）、`XKIT_NITTER_REFRESH`（`=0` 关 Nitter 池自动刷新）、`XKIT_STATE`（trends/watch 状态文件，默认 ~/.xkit_state.json）、`XKIT_WEIR_CMD` / `XKIT_SYNDICATION_CMD`（自备付费/助手通道，须绝对路径非符号链接）。加固开关（2026-12-15 外部方案增量）：`XKIT_PRIVATE=1` 隐私模式（搜索只走 SearXNG/DDG/Startpage(Tor)+Exa+Keenable，跳过 Nitter/Tavily/You/FxEmbed/stats，status 同步只探这五腿）、`XKIT_SEARCH_BUDGET` 搜索总预算秒（默认 50，约 25 秒已有足够结果提前返回，慢腿标注 timeout）、`XKIT_PREFLIGHT=0` 关 search/status 前 Tor/SearXNG 预检拉起、`XKIT_CACHE=0` 关 5 分钟搜索缓存+stale 降级、`XKIT_HARDENING=0` 关全腿熔断+缓存、`XKIT_TOR_GATE=0` 关 Tor 假活握手门、`XKIT_VXTWITTER_URL`/`XKIT_FX2_URL`/`XKIT_FX1_URL`/`XKIT_XPOST=0` 读帖源覆盖（故障演练）、`XKIT_DATA_DIR` 改熔断/缓存/账本目录（默认 ~/workspace/xkit-services/run）。不设就跳过，免费通道照常。

## 八条命令与回退链

```bash
python3 scripts/xkit.py status    # 通道健康矩阵
python3 scripts/xkit.py read <url>
python3 scripts/xkit.py comments <url> [--count 20] [--pages 5]
python3 scripts/xkit.py scrape <handle> [--count 20] [--json] [--include-replies]
python3 scripts/xkit.py search "<query>" [--count 10]
python3 scripts/xkit.py trends [--region japan] [--count 20]   # X 趋势榜+排名涨跌
python3 scripts/xkit.py hot [weibo|zhihu|bilibili-hot-search|douyin|toutiao|baidu]  # 中文平台热榜
python3 scripts/xkit.py watch <关键词...> [--count 20]          # 关键词涨速跟踪
```

| 能力 | 通道链（失败落下一条） |
|---|---|
| read 读帖 | FxEmbed v2 status → FxEmbed v1 → xpost CLI 后端 → VxTwitter（api.vxtwitter.com，全文/媒体/引用帖）→ Nitter 状态页抓取（池内实例）→ 可选 syndication 助手 → 活浏览器兜底（2026-12-15 强制 FxEmbed 双失效+xpost 关闭实测降级 VxTwitter 1.2 秒出帖，长帖 598 字全文+引用、媒体图均完整；Vx 偶有 Cloudflare 403，失败自动落 Nitter） |
| comments 读评论 | FxEmbed /2/conversation（cursor 分页，可全量翻）→ 活浏览器兜底 |
| scrape 扒时间线 | FxEmbed statuses?with_replies=1（分页，默认过滤回他人的回复）→ 可选 RSSHub /twitter/user → 报错说清 |
| search 搜索 | 八腿并行合并（v2.4 中文专项：SearXNG 中文变体查询+DDG kl=cn-zh 变体+FxEmbed v1 互动回填+中文热度排序）：Nitter 公开实例（真 X 搜索，池子自刷新+健康探针+查询分解+分页）∥ 本地 SearXNG site:x.com（语言自动检测）∥ DuckDuckGo html 直连 site:x.com（经 Tor，status+article 双收）∥ Startpage 直连 site:x.com（经 Tor，Anubis PoW 本地解，独有索引）∥ Tavily 免 Key 搜索 API（keyless 头，中文召回最强）∥ You.com 免 Key MCP 搜索（/mcp/free，新鲜度最好）∥ Exa 托管 MCP 语义索引腿（经 Nitter 镜像 status 页召回；Muse 上已用免费账号 OAuth 认证，不再匿名限流）∥ Keenable 搜索 API 腿（site:x.com 通用网页索引，status+article 双收，custom.keenable surrogate 认证，免费 $400/月）；按优先级桶 [Nitter 全词] > [SearXNG] > [DDG] > [Startpage] > [Tavily] > [You] > [Exa] > [Keenable] > [Nitter 部分] 合并去重，上限 3*count+10 → FxEmbed /2/search → 可选 Grok x_search → 可选 Weir → 网页搜索 site:x.com 兜底 |
| trends 趋势榜 | FxEmbed /2/trends 全球榜 → trends24.in 地区页（带发帖量）→ getdaytrends.com 备腿（失败/条数不足时落，量为 K 级约数）；每次运行快照入状态文件，输出 ▲/▼/NEW 与掉榜名单 |
| hot 热榜 | newsnow 公开接口（微博/知乎/B站热搜/抖音/头条/百度） |
| watch 涨速 | 复用免费搜索链测帖子量+互动量，与滚动基线（历史中位数）算倍数判 new/RISING/steady/falling；挂定时任务即持续跟踪 |

跑任何 X 任务前可先 `status` 看通道矩阵。`status` 会把矩阵自动写入同目录 `CHANNEL-STATUS.md`（带时间戳），通道健康以该文件为准，不要靠本文手写快照。改完 xkit 必跑冒烟测试：`python3 scripts/smoke_test.py`（读帖/评论/搜索/趋势各一次真实请求，全过才交付）。

## 路由规则（按输入判断，不许猜）

1. 用户贴 x.com 链接 → `read`；要评论区 → `comments`；要作者近况 → `scrape`。
2. 用户问「X 上大家怎么说」→ `search`（免费优先链；输出标明实际通道与所耗池）；脚本全弱时如实报，并用网页搜索 site:x.com 补，结果标注来源。
3. 找帖再深挖：`search` 出帖子链接后用 `read`/`comments` 读全文与评论区。
4. 用户问「现在什么火 / X 趋势 / 热点」→ `trends`；中文平台热榜 → `hot`；「盯这个词热不热 / 在升温吗」→ `watch`（连续跑才有涨速，状态在 ~/.xkit_state.json）。

## 通道事实（2026-12-11 实测，2026-12-15 加固复测）

- 外部方案增量加固（2026-12-15 晚，9 份外部方案筛选落地）：① Tor 假活握手门——四条 Tor 腿发请求前做 SOCKS5 握手（2 秒上限、按地址 20 秒缓存），端口只 accept 不响应时跳腿标注 `tor-down`（模拟假活实测合并搜索 6.4 秒返回、四腿全标注）。② 命令入口预检——search/status 前探 Tor 9050 握手+SearXNG healthz，死了调 start 脚本拉起（flock 防双启动、守护进程关闭锁 fd、有界等待，拉不起降级标注）；杀 SearXNG 实测 search 自动恢复并标注 `preflight:searxng-recovered`。③ 全腿熔断——DDG/Startpage/Tavily/You/Exa 硬失败连 3 次冷却 5→15→60 分钟递增、空结果连 3 次冷却 5 分钟，状态原子持久化、合并标注 `cooldown`、成功清零、到期放行试探（status 探针绕过熔断测真实健康）。④ 搜索总预算 50 秒+约 25 秒够量提前返回。⑤ 搜索 5 分钟短缓存（标注 cached 年龄、保留缺席腿标注）+全腿失败 stale 降级（标注 STALE 年龄）；中文搜索缓存命中 0.21 秒。⑥ VxTwitter 第四读帖源+status 探针。⑦ Exa status 探针改真实 web_search_exa 小调用，401/402/403/429 如实报 DOWN 及原因，鉴权失败不重试、5xx 重试一次（曾误判帖子 ID 含 402 子串为付款问题，已修复并加回归测试）。⑧ 隐私模式 XKIT_PRIVATE=1。⑨ 安全补齐：密钥经 curl stdin 配置不进 argv、辅助命令绝对路径非符号链接校验、count/pages/query 上限钳制、Nitter 池拒 .local/.internal/.lan/IP 字面、SSRF 私网拒绝（loopback 自配服务除外）、BrokenPipe/KeyboardInterrupt 干净退出。⑩ watchdog fail-closed（探针空输出/超时/DOWN 非零退出、连续 2 次才修复、成功清零）+start 脚本 flock。⑪ 离线单元测试 scripts/test_xkit_offline.py 20 项全过。⑫ SearXNG 引擎矩阵实测后精简为 duckduckgo/mojeek/bing（内含 startpage/yahoo 引擎 4/4 查询解析错误 0 结果，精简后同结果快 3-6 倍；ecosia 引擎本版本不存在）；注意与 Startpage/DDG 直连腿区分。⑬ 健康账本 run/xkit-health-ledger.jsonl 逐腿成败/耗时（5MB 轮转保留后一半）。实测：status 12-13 OK/15（DOWN 为 FxEmbed search 503 上游+Grok 未登录，You 偶发 429），英文 bitcoin 合并 25 条/18.2 秒七腿全贡献，中文免费额度 25 条/10.2 秒，冒烟全过。
- 五层加固（2026-12-15 下午）：① Nitter 搜索失败自动重试池内其他候选（最多 8 个，健康分排序，成功/失败计数持久化在状态文件）；候选源加第三源 libredirect instances.json（clearnet 7 个）；读帖三级兜底（FxEmbed→xpost→Nitter 状态页）。② Tor 腿独立电路隔离（每腿专属 SOCKS 凭据前缀），DDG/Tavily/You 遇 403/429 换电路重试，Startpage pass-challenge 307 陷阱整腿换电路重试（实测恢复）；WebTunnel 网桥池预存累积（run/webtunnel-bridge-pool.txt，0600），bootstrap 失败按 4 个一组轮换（当前池内 2 个网桥，同一出口 IP 每次只返回同样 2 个，靠多次抓取累积）。③ watchdog 每 10 分钟轻量探活（tor/searxng/nitter/fxembed）记 logs/watchdog.log，连续两次 DOWN 自动修复（重启 Tor 换网桥组/重启 SearXNG/强制刷 Nitter 池），模拟 nitter DOWN 实测自动恢复；xkit 运行前自检 systemd unit，缺失自动重装（删 unit 实测恢复，`XKIT_NO_SELFHEAL=1` 关）。④ 搜索合并标注全部缺席腿（如 `tavily(403)`、`nitter(empty)`），非中文结果按 72 小时新鲜度分层排序。⑤ 冒烟测试 scripts/smoke_test.py + status 自动写 CHANNEL-STATUS.md。
- 2026-12-15 status 11 OK / 16（上午；下午复测 startpage 曾 pow-fail、tavily 403，均为外部抖动）：FxEmbed status/conversation/statuses、Nitter、Exa、DDG、Startpage、You、nitter-pool、getdaytrends、SearXNG 全通；DOWN 只有 FxEmbed search（503 上游）与 Tavily（Tor 出口 429/403 限流）；RSSHub/Grok/Weir 按规则跳过。合并 search "bitcoin" --count 5 出 18 条，六腿贡献。Tor 直连中继 TLS 在本环境仍卡 10%（TCP 直连开通后复测），start-tor.sh 先直连探 40 秒、失败回退 WebTunnel；systemd 三 unit + 10 分钟 watchdog timer 自愈（VM 更换后重装）。
- FxEmbed statuses 必须带 `with_replies=1`，plain 调用上游 404；且按账号抖动（2026-12-15 jack/nasa 404 空、elonmusk 200），status 探针已改多账号重试，scrape 偶有瞬时 404 已加一次重试+回退。
- FxEmbed search 上游曾 503「API limitations」，时好时坏，排在免费链第三位。
- Nitter 公开实例免登录真 X 搜索；上游 zedeus/nitter 2026-10-09 已归档（X 法务函），社区实例月月翻牌、视为临时通道。X 访客索引对多词/算子查询大量返回空（单词与中韩直通）：xkit 做查询分解（拆词查、按词覆盖打分、全词命中才算 full-match）+ 健康探针缓存（30 分钟）+ cursor 分页。实例池自动刷新（v2.2）：候选 = 内置表 ∪ status.d420.de（points/recent_pings 预筛）∪ nitter wiki Public 表，两段式真探（GET / 过 bot 标记 + 真搜出 timeline 才算可用），每 30 分钟至多一轮、连败两轮冷却 6h（可用数 <2 时不冷却并解除已有冷却，2026-12-15 改——24h 冷却曾把 24/25 候选全 bench 只剩 1 个可用；垃圾候选 status.d420.de/ssllabs/farside 等已过滤），拉取失败回退内置表；2026-12-15 实测 25 候选仅 xcopy.uk 1 个可用（其余 bot-wall/限流/已死），刷新源本身正常；`status` 的 nitter-pool 行如实报候选/可用数。实例表可用 `XKIT_NITTER_HOSTS` 钉死覆盖。
- DuckDuckGo html 直连腿（v2.2）：html.duckduckgo.com 的 site:x.com 搜索经 Tor（socks5h）直连，bot 挑战（HTTP 202）时换随机 SOCKS 隔离凭据新电路重试（≤4 次）。DDG 索引同时收 status 与 article 页，中文召回强于 Exa 镜像索引；索引口径非实时。2026-12-11 实测独有增量：免费额度 +4（含 2 篇 article）、GTA VI Game of the Year +5、無料配布 +2。需要本机 Tor（127.0.0.1:9050），没有 Tor 时该腿自动跳过、`XKIT_DDG=0` 可关。
- Startpage 直连腿（v2.3）：www.startpage.com 的 site:x.com 搜索经 Tor（socks5h）直连。Startpage 用 Anubis proof-of-work 挑战挡门（HTTP 200 挑战页）：本地解 sha256(randomData+nonce) 前导零（difficulty=4 实测 7–124ms），同 cookie jar/同电路/同 UA 过 pass-challenge；每查询独立解 PoW（cookie 复用会被再挑战）。部分 Tor 出口拿到 307→localhost 陷阱页时换电路重试 ≤3 次。结果为 x.com 直链（status+article 双收），条数不足时回放 Next 表单翻第 2 页。2026-12-11 实测独有增量（对其他六腿去重）：免费额度 +10、GTA VI Game of the Year +9、無料配布 +9（count=10，近乎全独有——该索引其余腿够不着，SearXNG 的 startpage 引擎已被反爬打死）。挑战解析失败或难度异常直接跳腿不烧 CPU。需要本机 Tor，没有 Tor 时该腿自动跳过、`XKIT_STARTPAGE=0` 可关（`XKIT_STARTPAGE_TOR` 改 Tor 地址）。
- Tavily 免 Key 腿（v2.3）：POST api.tavily.com/search 带 `X-Tavily-Access-Mode: keyless` 头免 Key 直调，include_domains=x.com 出 status+article。经 Tor 随机电路，UA 用客户端标识（浏览器 UA 经 Tor 被 WAF 判 403），403 换电路重试 ≤3 次。2026-12-11 实测独有增量：免费额度 +18 status+2 article（摘要全含查询词）、GTA VI +5、リメイク +10。`XKIT_TAVILY=0` 关，`XKIT_TAVILY_API_KEY` 可选。
- You.com 免 Key 腿（v2.3）：api.you.com/mcp/free 的 you-search 带 site:x.com 内联过滤出 status+article。经 Tor 随机电路，免费档按 IP 限流、换电路重试 ≤3 次。2026-12-11 实测独有增量：免费额度 +25、GTA VI +10、リメイク +18（当日新帖）。`XKIT_YOU=0` 关。
- getdaytrends 趋势备腿（v2.2）：trends24 失败或条数不足时落 getdaytrends.com（全球 + 约 63 个国家页，region slug 与 trends24 通用），发帖量为 K 级约数、输出带 ~ 标注；与 trends24 同刻榜单一致（2026-12-11 实测日本/全球两榜）。
- SearXNG site:x.com：引擎组 duckduckgo,mojeek,bing,yahoo 出 x.com 真帖（startpage 引擎已被其反爬打死、贡献 0，该索引由 Startpage 直连腿覆盖），索引口径非实时；查询语言自动检测（假名→ja、谚文→ko、汉字→zh、西语词表→es）是多地区开关，韩/西不带语言参数为 0。本地实例自动发现（探 127.0.0.1:8888/healthz），可自启。2026-12-11 五语实测中/英/日/韩/西全通（7–9 秒/条），旧串行链仅中文通。
- 中文专项（v2.4）：① SearXNG 中文变体——中文查询并行加发引号短语（单段纯中文词）与二元分词空格版（CJK 段≥4 字切二元组），实测独有增量 +3–9 条/查询（baidu/sogou 等中文引擎在多数出口不可用，变体查询是免 Key 的增量来源）。② DDG kl=cn-zh 区域变体与主查询并行，独有 +5–7。③ FxEmbed v1 互动回填（channel 行 `fxstats=N`）：合并后对无互动数据的帖子并行抓 api.fxtwitter.com v1 状态（Tor 优先、7 秒预算、≤30 条），回填点赞/转发/回复/浏览+日期+全文；失败留空不删帖，`XKIT_FXSTATS=0` 关。④ 中文热度排序：中文结果按「72 小时内优先、层内点赞降序」稳定排序。配对实测（同刻交错）：中文带互动数据比例 13%→83%、前五帖中位点赞多条 0→三四位数、合并条数持平、耗时 +6%。
- Keenable 腿（2026-12-24 并入）：api.keenable.ai/v1/search 带 site:x.com 查询，custom.keenable 连接器 surrogate 认证（免费 $400/月、$4/1000 次、2027-01-24 重置），status+article 双收、约 1 秒出结果；定位是通用网页搜索与一手源交叉验证腿，与 Exa 语义索引、Nitter 真 X 搜索分工，网页正文抓取走连接器 helper 的 fetch 命令。失败/限额该腿自动跳过并在 channel 行标注，熔断同其他腿。`XKIT_KEENABLE=0` 关。

### Keenable 注册与自取 Key（2026-12-24 实测）

- 注册网址：https://keenable.ai ，点 Sign up 用邮箱注册，邮箱验证码验证，全程零消费、不绑卡、不选付费套餐。免费额度 $400/月（约 10 万次搜索，$4/1000 次），控制台显示重置日期。
- 取 Key：登录后进控制台 https://app.keenable.ai/console/api-keys 创建 API Key，完整 Key 只显示一次，创建后立即复制保存，关掉弹窗就再也看不到完整 Key（只能新建）。
- Muse 上 Key 存保险库连接器 custom.keenable（api.keenable.ai，X-API-Key 头），不落文件；xkit Keenable 腿经连接器 surrogate 认证，真实 Key 不进进程。mini/普通环境把 Key 放环境变量 XKIT_KEENABLE_API_KEY。

## 使用说明：服务拉起与自愈报告（2026-12-19 定版）

xkit 本体是单文件脚本、无常驻进程；需要拉起的是它依赖的本地服务：Tor（127.0.0.1:9050）、SearXNG（127.0.0.1:8888）、RSSHub（127.0.0.1:1200，仅免登录路由，Twitter 路由禁用）。三层触发自愈：

1. **xkit 运行捎带**：交互运行时自检 systemd unit，缺失自动重装；RSSHub 的 `ensure-rsshub.sh` 存在则 detached 拉起（`XKIT_NO_SELFHEAL=1` 关闭）。
2. **10 分钟 watchdog**：轻量探活 tor/searxng/nitter/fxembed，连续两次 DOWN 自动修复（重启 Tor 换网桥组 / 重启 SearXNG / 强制刷 Nitter 池），记 watchdog.log。
3. **每小时定时检查**（运行时调度，机器更换后仍在）：探活三服务，死了用**普通启动脚本**拉起——`ensure-rsshub.sh`、`start-searxng.sh`、`start-tor.sh`。

**铁律（2026-12-16 两次失败教训）**：定时/后台任务恢复服务时**绝不运行 `xkit.py`**——无人值守执行会被执行风险安全检查拦截、根本跑不起来（当时 RSSHub 恢复了、SearXNG/Tor 没恢复，靠手动脚本救回）。恢复一律走普通启动脚本；xkit 捎带自愈只作交互触发，不能是定时任务的唯一机制。切换到脚本恢复后 43 次检查零失败（2026-12-16 至 12-18 统计：54 次检查、18 次健康、34 次修复成功、2 次失败均在切换前，成功率 94.4%）。

**报告口径：只报失败，成功静默（用户 2026-12-18 确认，永久）**。每小时检查健康或修复成功都不通知用户，只记统计日志（selfheal-stats.log）；只有修复失败才报告，写明哪个服务、失败原因、已尝试什么。不要每小时报平安，不要把修复成功当新闻。
- X guest-token 搜索已死（adaptive/GraphQL 搜索端点全 404），不作通道。
- 需 X 账号 cookie 的工具（twscrape、twikit、RSSHub keyword 路由）与免登录规矩冲突，不用。

## 边界

- 永不登录任何 X 账号、不发帖、不导出 cookie；只用公开通道，只读。
- Grok / Weir 是可选付费池通道，启用时输出标明实际通道与所耗池，不静默顶替。
- 批量扒取守速率：顺序请求、分页间隔、单通道失败一次就落下一路，不重试循环。
- 通道全灭时明确报错并给兜底建议，不编造帖子内容。

## 回滚

xkit 是单文件脚本：删掉仓库目录即完全移除。可选通道只读环境变量；trends/watch 写状态文件（默认 ~/.xkit_state.json），search/status 写加固状态到 ~/workspace/xkit-services/run（熔断 xkit-breaker.json、缓存 xkit-cache/、账本 xkit-health-ledger.jsonl，均 0600/0700，删掉即清零），status 写 CHANNEL-STATUS.md。安全细节见 README「安全说明」（含一处已明示的残余风险：Grok 通道工具黑名单覆盖不到 MCP 工具，介意不要启用 Grok 通道）。
