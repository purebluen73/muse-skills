---
name: local-turnstile-route
description: "Turnstile 本地正解打法：云浏览器被判死时改走本地有头浏览器加自有住宅出口，坐标点击加慢守卫等待。mini 上 ego 真浏览器为主，本打法作批量脚本备选。"
---

# local-turnstile-route：Turnstile 本地正解

- 上游：https://github.com/firstmuse-ai/local-turnstile-route（MIT，LICENSE 在本目录；完整打法见仓库 skills/local-turnstile-route）。动手前现取上游。
- mini 定位：ego 是真实浏览器加真实登录态，本身就是「本地正解」，日常过盾走 ego；本打法只在批量/重复脚本抓取时用，配 camoufox 或 patchright，省 token。
- 要点：判死信号识别、坐标点击、等 25 秒加轮询 90–120 秒的慢守卫、出口三项验收（住宅属性、地区对齐、风控值）。
- 实测记录（2026-12-19，Muse 云电脑）：camoufox 加自有住宅 SOCKS5 出口按本打法过 ping0.cc Turnstile，风控值 10%；patchright/nodriver 卡 Chromium 下载策略。坑：TMPDIR 指大空间、`ignore_https_errors=True`、`geoip=False` 手动对齐 locale/timezone。
- 红线：只用自有出口，不买代理、不批量注册；凭证不打印。
