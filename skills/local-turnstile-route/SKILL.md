# Turnstile 本地正解 (Local Turnstile Route)

云浏览器被 Cloudflare Turnstile 确定性判 bot 时，改走本地有头浏览器 + 自有住宅出口过验证的方法论。

## 认清判死信号

- 云端托管浏览器撞上 Cloudflare Turnstile 出现 verify-then-reset 循环（勾选后转圈、重置、再勾选、再重置）时，立即判死云浏览器路线，不要在里面反复磨。

- 判死与出口成色无关：Turnstile 判的是浏览器会话本身（指纹、自动化特征、会话信誉），给云浏览器换再干净的住宅出口也治不了。曾有目标站在云端累计 19 轮、22 轮全败，换本地路线后一次或数轮即过。

- 改走本地有头浏览器 + 自有住宅/运营商出口。这条路线在多个真实站点的注册/申请表单上实证过：曾有某开源托管申请表在云端 7 轮全灭，改本地路线后一次通过并成功提交。

## 搭本地路线

- 建议布局（按你自己的环境调整）：

  ```
  ~/turnstile-route/
    venv/            # 专用 Python venv：playwright / patchright / camoufox
    turnstile_smoke.py
    results.jsonl
  ```

- 用 `xvfb-run` 拉起有头浏览器（headless=False），经 Playwright 系驱动控制；无显示器环境不要退回真 headless，Turnstile 对 headless 的判定明显更严。

- 住宅出口是你自己的住宅/运营商出口（SOCKS5 地址用环境变量或配置文件填入，不要硬编码进脚本，更不要写进任何会外发的文件）。出口可以是自有家宽线路、自建的住宅网关、或志愿者节点网关类住宅出口——关键是出口 IP 本身是真实住宅/运营商地址，不是机房段。

- 隧道/网关进程经常不在：开工前先查本地 SOCKS 监听端口是否存活，没有就按你自己的部署方式重建，重建后先验出口再开工。

## 开工先验出口

- 浏览器开工前先经同一条 SOCKS 链查 ipinfo（或等效服务），确认国家、ASN、住宅属性（hosting=false）三项都对得上目标站点的预期。

- 抽到机房线、或国家不对，就换线，不要拿错的出口干活——错出口只会把账号和会话信誉一起烧掉。

- 把当轮出口 IP 与 ASN 记进任务档案，后面出问题时靠它对账。

## 点 Turnstile 控件（坐标点击铁律）

这一节是实战换来的，照做，不要自创：

- 先取 Turnstile 容器的**文档坐标**，用 `window.scrollTo` 把 widget 滚进视口，再按坐标做普通鼠标点击。

- **不要**对 `cf-turnstile-response` 隐藏 input 调 `scrollIntoView`：它没有渲染盒子，调用是空操作。实测曾有 widget 文档 y ≈ 1295、视口高只有 1000，widget 根本不在视口内，所有点击全落空，看起来就像"验证永远不过"，其实是根本没点中。

- **不要**试图用页面 JS 或 Playwright locator 定位 Turnstile 的 iframe：它藏在 closed shadow DOM 里，两条路都找不到，只能按几何坐标点。

- 经验值：把 widget 滚到视口内 y ≈ 319 一带再点，一次普通点击即可触发验证流程。

## 守慢守卫和重试纪律

- 提交/点击后至少等 25 秒再判成败：有的站点守卫就是慢。轮询窗口给足 90–120 秒，不要几秒没动静就判失败重来。

- 页面挂在 "Verifying security…" 不等于失败。曾有注册在浏览器关闭后仍在服务端建成账号——最终以验证信是否到达等服务端证据为准，不要只看页面状态下结论。

- 守卫不吃 JS 的 `el.click()`：很多守卫只认可信事件。改用 Playwright 可信点击（locator.click 或坐标真实鼠标点击），不要反复用 JS 点击撞墙。

- 人机验证一律自己解决：按"点击 → 等结果 → 失败等数秒换手法再试"的节奏持续重试，不要把主人叫来接管点击。

## 选浏览器

三档选型，均已实测（证据等级见下方说明）：

1. **patchright（默认）**——Playwright 的反检测分叉，补丁在驱动层抹掉自动化信号，与 Playwright API drop-in 兼容，新脚本默认先用它。
   - 安装：`pip install patchright` 后 `patchright install chromium`（或复用已有的 Playwright chromium 本体，它驱动的是同一本体、补丁在驱动层）。
   - 注意：patchright 官方建议不要再叠加 `--disable-blink-features=AutomationControlled`，它自己处理。
2. **原装 Playwright Chromium（兜底主力）**——加 `--disable-blink-features=AutomationControlled` 启动。隐身不如 patchright，但这条组合有最多的真实站点实战战绩，被打回时它是可靠退路。
3. **Camoufox（第二兜底）**——Firefox 内核的反检测浏览器，Chromium 系被整体盯死时，内核多样性有价值。
   - 安装：`pip install camoufox` 后 `python -m camoufox fetch` 拉本体（约 2.5 GB，注意磁盘与 TMPDIR 空间）。
   - **坑：不要开 geoip=True。** 实测它经代理向外部服务查出口 IP 时 15 秒超时、连挂且包装层会挂住。关掉 geoip，手动把 `timezone_id` 与 `locale` 设成与你的出口所在地一致（如出口在日本就设 Asia/Tokyo + ja-JP），效果等价且稳定。

对照冒烟脚本见 `scripts/turnstile_smoke.py`：三家用同一套"滚入视口 + 坐标点击"打法跑公开演示页，判定**只认 `cf-turnstile-response` token 非空**。

## 证据等级说明（不要夸大）

- 公开演示页用的是 Cloudflare 官方测试 sitekey，签发的是短 dummy token。三家在演示页全过，只能证明"滚入视口 → 坐标点击 → 取 token"的机械链路都通、没有被粗暴拒绝，**分不出隐身高下**。真实站点强度以实战战绩为准，不要把演示页全过写成"隐身已升级"。
- 本方法论的真实站点证据：多个注册/申请类表单在云浏览器多轮（最高 22 轮）全灭后，本地路线通过；某开源托管申请表云端 7 轮全灭、本地一次通过。
- 另注意：**整页挑战墙**（整站被 Cloudflare 挑战页拦住）与**嵌入式 widget** 不是一个难度。整页挑战的 widget 同样藏在 closed shadow DOM 里，页面 DOM 找不到可点坐标，只能靠渲染几何估坐标，成功率明显更低——遇到时先分清是哪一种。

## 兜底梯队

- 本地路线多轮仍不过时，先换一条住宅出口再试——换线比换手法优先。
- 打码 API（如 CapSolver 一类）是最后兜底：**付费**服务（公开报价约 0.8 美元/1000 次量级），且把站点上下文交给第三方。默认不启用；启用前须经主人点头。
- 用打码 API 时注意：返回的 token 与提交时的 IP、User-Agent 有一致性校验，解题和提交换 IP 或换 UA 是主要翻车点。
