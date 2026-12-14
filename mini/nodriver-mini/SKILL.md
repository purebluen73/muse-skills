---
name: nodriver
description: "用 Python 驱动真实 Chromium 浏览器，不用 WebDriver、不用 Selenium：nodriver，undetected-chromedriver 的官方继任者，全异步、直接走 CDP，用于在有 Cloudflare、验证码等反机器人检查的网站上做浏览器自动化和网页采集。当用户说 nodriver，或想让 Python 脚本、本地 agent 开真实浏览器、保持登录、点过验证、抓 JS 页面时使用。不是 Muse 自带浏览器的替代品。"
---

# nodriver：不用 WebDriver 的真实浏览器自动化

## 先读上游，不要抄本文件里的细节

- 上游仓库：https://github.com/ultrafunkamsterdam/nodriver
- 文档：https://ultrafunkamsterdam.github.io/nodriver
- 版本（2026-12-12 读到）：0.50.99。
- 动手前，先从上游现取 `README.md` 和文档通读一遍。本文件是指挥口径和红线，不是上游代码的复制品。需要 API、示例、配置时，从上游现取现读，不要把上游代码原样贴进聊天、笔记或别的仓库。
- 许可证：**AGPL-3.0**，不是 MIT。想分发、商用，先把 AGPL 的要求说清楚，不要按 MIT 的自由度承诺。

## 这是什么

nodriver 是 undetected-chromedriver 的官方继任者，完整重写。不要 Selenium、不要 chromedriver 二进制，直接跟浏览器走 Chrome DevTools Protocol，全异步。这样对 WAF 的抵抗更好，性能提升也大，默认就带了一堆最佳实践配置，短脚本一两行就能跑。支持 Chromium、Chrome、Edge、Brave，也能用全部 CDP 域名、方法和事件做完整定制。

## 什么时候用，什么时候停

用：Python 脚本或本地 agent 要开真实浏览器，加载 JS 页面、保持登录、填表单、点按、滚动、截图、读页面内容，普通 HTTP 抓不到；网站弹 Cloudflare、验证码，普通抓取被拦。

停：只想让 Muse 去访问一个网站，Muse 自带浏览器是另一套，nodriver 插不进去。想要保证过 Cloudflare、验证码，没有这种保证，上游自己说结果因人而异、不给保证，IP 不好、机房 IP 照样弹验证。想批量注册账号、群发、欺诈、滥用，直接停。目标网站条款禁止自动化，先说一次，不要硬绕。

## 要什么

- Python 3.9+。
- 机器上装 Chromium 系浏览器，最好在默认位置。
- 无头机器没有显示器时，按上游说的用虚拟屏幕工具或 headless 模式。
- 运行时依赖只有上游列的那 3 个，不要再加 Selenium、chromedriver，重点就是不要它们。

## 核心能力

- 一行启动，默认最佳实践配置。每次用全新 profile，退出自动清理，除非用户明确给了已有 profile 目录。
- cookie 能存文件、能加载，不用重复登录。这就是原帖问的保存登录状态。复用已保存的登录前先问用户，绝不把 profile、cookie 文件复制进聊天、仓库、截图。
- 智能找元素：按文字、按选择器找，含 iframe 里的内容。查找会在超时内重试，所以等元素出现就是一次查找，不是固定睡几秒。按文字找时按最接近的文本长度匹配，找 accept all 返回的是真正的 cookie 按钮，不是 header 里的脚本。
- 能连到正在运行的 Chrome 调试会话，能把正在跑的 undetected_chromedriver 实例转成 nodriver 继续跑。
- 能读写 localStorage、加事件回调、打开外部调试器不断开连接、按上游文档绕过不安全连接警告。

## Cloudflare 这一块，能做什么、不能做什么

- 0.50.1 切到 flat 模式：iframe 纳入大多数操作，有方法列出可检查的 frame，查找也含 iframe，所以能搜到 verify you are human 并点那个验证框。作者提醒这波改动大，大项目要测透。
- 有专门的 Cloudflare 验证 helper，自动找验证框并点掉。只在非 expert 模式下有效，目前只支持英文，还要装额外的图像处理包。不要把它说成万能绕过。
- expert 模式会关 web security 这些，给老手用，但作者明说这样更容易被检测到。绝不默认开，用之前先把代价说清楚。
- 原帖评论里最关键的一句：Cloudflare 现在主要抓 JA4 和请求节奏。去掉 WebDriver 痕迹有帮助，但长时间后台挂着还得配住宅代理加随机延迟才撑得住。这就是 homeline 能补的那块，住宅出口加随机延迟，不是光换个驱动就万事大吉。不要承诺 nodriver 一个就能撑住长会话。

## 干活的路子

1. 先确认目标、网站、要不要登录。要登录先问用户怎么处理，绝不在聊天里问密码。
2. 在 worktree 或临时目录里写短异步脚本，不要动 main，写的时候按上游 quickstart 和 API 文档现查现写。
3. 跑起来，看第一页加载、验证弹没弹、登录留没留住、目标元素找没找到。如实汇报，包括验证还是弹了。
4. 失败了报失败的类别：没找到浏览器、profile 问题、验证还在、元素没找到、网络被拦，不要盲目重试、不要直接升 expert 模式。
5. 退出时按上游默认清理全新 profile。只有用户明确要保留已有 profile 时才保留。

## 红线

- 没有用户明确指令，绝不用已保存的登录替用户在某个网站上操作。
- 不做批量注册、撞库、抓个人数据、绕过网站限速。
- 登录会话就是秘密。不要复制、上传、分享 profile 目录、cookie 文件、localStorage 导出。
- 网站弹了要人亲自过的验证码，交回给用户。不要找办法绕过人的检查。

## 触发词

nodriver、undetected-chromedriver 继任者、不用 WebDriver 的浏览器自动化。
