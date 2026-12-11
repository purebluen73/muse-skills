---
name: x-post-reader
description: Read and browse X/Twitter without login or an API key - read a post (including long-form X Articles), unroll threads, read replies and comments, list a user's timeline, followers and following, see trending topics, and search posts. Use when the user asks to read a tweet or post, look at someone's replies or recent posts, find posts on a topic, or browse X/Twitter, or when fetching x.com URLs returns an empty page, a login wall, or a "fetch failed" error.
---

# Read & Browse X/Twitter (mini version)

Mini version of the x-post-reader skill (escape9th/x-post-reader, MIT). Same FxEmbed backend as the Muse-side original; the MCP server part does not apply here — on the mini, use the CLI or the FxEmbed API directly.

## Install on the mini

Python 3.8+, no third-party dependencies.

```bash
git clone https://github.com/escape9th/x-post-reader.git ~/x-tools/x-post-reader
python3 ~/x-tools/x-post-reader/scripts/xpost.py tweet https://x.com/user/status/1234567890
```

If the CLI is not available, call the FxEmbed API directly with curl (see endpoints below). Never fetch x.com pages directly — they are a JavaScript shell that requires login and returns nothing to a plain HTTP client. Use the free public mirror API (FxEmbed / fxtwitter) instead. No key, no login, no proxy needed. Rate limit is ~1000 req/min.

## When to use

- The user pastes an `x.com` / `twitter.com` link and asks what it says
- Reading the **comments / replies** under a post
- Unrolling a **thread**
- Looking at a **user's recent posts** (their timeline) or **followers/following**
- Seeing what's **trending**
- **Searching** for posts or people (note: search is unreliable, see below)
- Batch-hydrating a list of URLs

Do NOT use for: posting/tweeting (read-only), or Bluesky (use api.fxbsky.app).

## Commands

```bash
python3 ~/x-tools/x-post-reader/scripts/xpost.py tweet https://x.com/user/status/1234567890
python3 ~/x-tools/x-post-reader/scripts/xpost.py thread <url-or-id>
python3 ~/x-tools/x-post-reader/scripts/xpost.py replies <url-or-id> --count 20    # the comment section
python3 ~/x-tools/x-post-reader/scripts/xpost.py timeline <handle> --count 20
python3 ~/x-tools/x-post-reader/scripts/xpost.py media <handle>
python3 ~/x-tools/x-post-reader/scripts/xpost.py followers <handle> / following <handle>
python3 ~/x-tools/x-post-reader/scripts/xpost.py user <handle>
python3 ~/x-tools/x-post-reader/scripts/xpost.py trending --count 20
python3 ~/x-tools/x-post-reader/scripts/xpost.py search "query" --count 20          # may return empty
python3 ~/x-tools/x-post-reader/scripts/xpost.py search-users "query"
python3 ~/x-tools/x-post-reader/scripts/xpost.py batch urls.txt
```

## Endpoints (all GET, base `https://api.fxtwitter.com/2`)

| Want | Endpoint |
|---|---|
| One post, full detail (incl. X Article body, media, views) | `https://api.fxtwitter.com/i/status/<id>` (v1) |
| Thread unrolled | `/2/thread/<id>` |
| Thread + **replies** | `/2/conversation/<id>` |
| User's posts (timeline) | `/2/profile/<handle>/statuses?count=N` |
| Posts with media | `/2/profile/<handle>/media` |
| Followers / following | `/2/profile/<handle>/followers` · `/following` |
| Profile | `/2/profile/<handle>` |
| Trending | `/2/trends?count=N` |
| Search posts / people | `/2/search?q=...` · `/2/search/users?q=...` |

Response shapes:
- single post: `{"status": {...}, "thread": [...]}`
- conversation: `{"status": {...}, "thread": [...], "replies": [...]}`
- lists: `{"results": [...], "cursor": {"bottom": "..."}}` — pass `cursor.bottom` to page.

## Limits you must respect

- `search` returns 404/empty for many queries — the free index is shallow. Do not treat empty as "nothing exists". For keyword search on the mini, use the muse-xkit skill instead (its Nitter leg is the only working search); this skill's search is a fallback only.
- The v2 `status` object has no `views`/`media`/`article` — use the v1 `tweet` path (the script's `tweet` subcommand) when you need those.
- Reusing one HTTP connection behind a proxy can 401; open a fresh request per call.

## Mini rules (always apply)

- Coding work uses an isolated git worktree on an independent branch, never main, never auto-merge, push, publish, or deploy.
- The worker must not verify its own work.
- Money, push, deploy, delete, and live trading pause for the user's confirmation first.
- This skill is read-only for X: never post, reply, like, repost, or follow.
