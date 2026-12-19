---
name: camoufox
description: "引擎级反检测 Firefox（上游已改名 Camoucat），C++ 层指纹伪装，Playwright API 驱动。mini 上 ego 真浏览器为主，本技能只作批量/重复脚本抓取的备选，省 computer-use 的 token。"
---

# camoufox（Camoucat）：引擎级反检测 Firefox

- 上游：https://github.com/daijro/camoufox（跳转 daijro/camoucat，MPL-2.0，LICENSE 在本目录）。动手前现取上游 README，不要抄本文件细节。
- mini 定位：ego lite 是真实浏览器加真实登录态，过盾和登录场景都以 ego 为主；camoufox 只在重复性、批量、结构化抓取时用，脚本确定性执行，几乎不烧 token。
- 安装：`pip install -U "camoufox[geoip]"` 后 `camoufox fetch`，本体约 2.5 GB；下载前确认磁盘，TMPDIR 指向大空间目录。
- 实测记录（2026-12-19，Muse 云电脑）：直连 CreepJS 0% headless；配自有住宅 SOCKS5 出口过 ping0.cc Turnstile，风控值 10%。坑：环境代理 MITM 证书需 `ignore_https_errors=True`；`geoip=False` 并手动对齐 locale/timezone 到出口地区，geoip 自动查询经代理会超时。
- 红线：不批量注册、不刷量、不撞库；代理凭证只走环境变量/私有配置，不打印；下载本体和过盾实测需用户授权。
