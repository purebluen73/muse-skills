---
name: patchright
description: "Playwright 隐身分支，修 CDP Runtime/Console 泄漏、启动参数泄漏和 closed shadow root。mini 上 ego 真浏览器为主，本技能只作批量/重复脚本抓取的备选。"
---

# patchright：Playwright 隐身分支

- 上游：https://github.com/Kaliiiiiiiiii-Vinyzu/patchright（Apache-2.0，LICENSE 在本目录）。动手前现取上游 README。
- mini 定位：ego 为主；已有 Playwright 存量脚本、或批量重复抓取时用 patchright 无痛替换，省 computer-use 的 token。
- 安装：`pip install patchright` 后 `patchright install chromium`（几百 MB，仅 Chromium）。
- 实测记录（2026-12-19，Muse 云电脑）：Chromium 下载被环境策略拦截、沙箱 Chromium 网络隔离，此路线在云电脑跑不通；mini 本地无此限制，但未在 mini 实测，不要当已验证经验。
- 红线：不批量注册、不刷量、不撞库；代理凭证只走环境变量/私有配置，不打印。
