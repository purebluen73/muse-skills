# Turnstile 本地正解 (Local Turnstile Route)

## 这是什么

一个给 Muse（或任何能读 skill 的 agent）用的方法论技能：当云端托管浏览器被 Cloudflare Turnstile 确定性判 bot（verify-then-reset 死循环）时，改走**本地有头浏览器 + 自有住宅出口**过验证。

核心内容：

- 判死信号：Turnstile 判的是浏览器会话本身，与出口 IP 成色无关，云端换住宅出口也治不了。
- 坐标点击铁律：隐藏 input 没有盒子、`scrollIntoView` 是空操作；widget 藏在 closed shadow DOM 里 locator 找不到；必须取文档坐标 → `window.scrollTo` 滚入视口 → 坐标点击。
- 慢守卫耐心：点击后等 25 秒以上、轮询 90–120 秒；"Verifying security…" 不等于失败，以服务端证据为准；守卫只认可信点击，不吃 JS `click()`。
- 浏览器选型梯队：patchright（默认）→ 原装 Playwright + blink flag（兜底主力）→ Camoufox（第二兜底，须关 geoip、手动对齐出口时区/语言）。
- 开工验出口：国家 / ASN / hosting=false 三项对上才干活。

## 怎么装

把 `local-turnstile-route/` 整个目录放进你的 custom-skills 目录即可：

```
<your-custom-skills-dir>/local-turnstile-route/
  SKILL.md
  skill.yaml
  README.md
  scripts/turnstile_smoke.py
```

## 前置条件

- 一台能跑**有头**浏览器的本地环境（Linux 可用 `xvfb-run` 提供虚拟显示）。
- 一个**你自己的**住宅/运营商出口（SOCKS5）。技能里只讲怎么用，不提供出口本身；代理地址一律用环境变量/配置注入，不要硬编码。
- Python venv 装好 `playwright`；可选 `patchright`、`camoufox`（Camoufox 本体约 2.5 GB）。

冒烟自测：

```bash
TURNSTILE_PROXY=socks5://127.0.0.1:<你的端口> \
  xvfb-run -a python3 scripts/turnstile_smoke.py patchright 1
```

## 证据等级说明

- **方法经真实站点验证**：多个注册/申请类表单在云浏览器多轮（最高 22 轮）全灭后，用本地路线通过；其中某开源托管申请表云端 7 轮全灭、本地一次通过并成功提交。
- **演示页测试只证链路**：冒烟脚本用的公开演示页是 Cloudflare 官方测试 sitekey，签发 dummy token——全过只证明"滚入视口 → 坐标点击 → 取 token"的机械链路通，分不出三家浏览器的隐身高下。真实强度请以自己的实战记录为准，不要拿演示页结果当隐身评级。
- 整页 Cloudflare 挑战墙与嵌入式 widget 不是一个难度，技能正文里有区分。
