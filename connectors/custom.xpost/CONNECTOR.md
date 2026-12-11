# X Post Reader

- `custom.xpost` reads public X (Twitter) posts through the free FxEmbed public mirror API. It needs no account, no API key and no login.

- Helpers live in `~/workspace/custom-connectors/custom.xpost/`. The primary helper is `bin/xpost.py` (also copied to `scripts/xpost.py` so the MCP server finds it). The MCP server is `mcp/server.py` and runs over stdio with the isolated venv at `venv/bin/python`.

## Connect

- There is nothing to connect. The endpoints are public and no credential is registered for this connector.

- The source is `https://github.com/escape9th/x-post-reader`, installed 2026-12-07 after the user confirmed in plain words to continue despite an execution risk check on the repo content. The installed copy is MIT licensed.

- Before the first change in a conversation, prove access with a harmless read.

```text
python3 ~/workspace/custom-connectors/custom.xpost/bin/xpost.py trending --count 5
```

## Credentials

- This connector uses no credential. Do not ask the user for an X login, cookie or API key for it.

- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.

## Search posts

- Search X posts by keyword. This is the only search route among the two X tools installed here. The free index is shallow and often returns empty.

```text
python3 ~/workspace/custom-connectors/custom.xpost/bin/xpost.py search "AI agent" --count 5
```

- On 2026-12-07 the search endpoint returned HTTP 503 Service Unavailable for both "AI agent" and "OpenAI", and the MCP `search` tool returned an empty result with the note "search returned no results / not indexed". Treat an empty search as "not indexed", not "nothing exists".

## Read a post

- Read one post with full text, author, engagement, media and the full long-form X Article body when present. Pass an x.com URL or a bare numeric id. This operation is read-only.

```text
python3 ~/workspace/custom-connectors/custom.xpost/bin/xpost.py tweet https://x.com/yaohui12138/status/2097151445883899913
```

- On 2026-12-07 this returned the full post by @yaohui12138, created 2026-09-08, with likes 525, reposts 89, replies 134, views 51567.

## Read replies and threads

- Read the comments and replies under a post, plus its thread.

```text
python3 ~/workspace/custom-connectors/custom.xpost/bin/xpost.py replies <url-or-id> --count 20
```

- Unroll a thread.

```text
python3 ~/workspace/custom-connectors/custom.xpost/bin/xpost.py thread <url-or-id>
```

- These two operations were not run live on 2026-12-07. Label them untested until a live run succeeds.

## Read a timeline, media and a profile

- List a user's recent posts.

```text
python3 ~/workspace/custom-connectors/custom.xpost/bin/xpost.py timeline <handle> --count 20
```

- List a user's posts that contain media, followers, following and profile with the `media`, `followers`, `following` and `user` subcommands. These operations were not run live on 2026-12-07. Label them untested until a live run succeeds.

## See trending topics

- List currently trending topics. This operation is read-only.

```text
python3 ~/workspace/custom-connectors/custom.xpost/bin/xpost.py trending --count 5
```

- On 2026-12-07 this returned Mason Rudolph, Steelers, #HereWeGo, Boswell and Will Anderson.

## Use the MCP server

- The MCP server exposes 11 tools over stdio: get_tweet, get_replies, get_thread, get_timeline, get_media, get_followers, get_following, get_user, get_trending, search and search_users. Run it with the isolated venv, because the system Python refuses `pip install mcp` under PEP 668 and the `mcp` package lives only in that venv.

```text
~/workspace/custom-connectors/custom.xpost/venv/bin/python ~/workspace/custom-connectors/custom.xpost/mcp/server.py
```

- On 2026-12-07 a stdio MCP client listed all 11 tools. The MCP `search` call returned an empty result, matching the CLI search failure. The MCP `get_trending` call failed once with an SSL WRONG_VERSION_NUMBER error while the CLI trending call worked at the same time, so prefer the CLI for trending and search and treat the MCP route as a secondary route.

- The MCP server file is unmodified from the repo. It imports `xpost` from `../scripts`, so keep `scripts/xpost.py` beside it and keep `bin/xpost.py` as the same file for direct CLI use.

## Recover from errors

- HTTP 503 on search means the free search endpoint is unavailable. Do not treat it as "nothing exists". Fall back to reading a specific post by URL.

- HTTP 404 or an empty search result means the query is not in the shallow free index. Fall back to reading a specific post by URL.

- After a failed or timed-out change, check the current state with a read before trying again, because the first request may have completed.

## Limits

- The connector is read-only. It cannot post, like, follow or send messages.

- Search is a shallow free index and often returns empty or 503. Reading a specific post by URL is the reliable route.

- Only public content is available. There is no access to direct messages or private accounts.

- The mirror API is free but rate limited at about 1000 requests per minute. Engagement counts are point-in-time snapshots.

- The `replies`, `thread`, `timeline`, `media`, `followers`, `following`, `user` and `search_users` operations were not run live on 2026-12-07 and are untested here.

## Related skills

- [Read & Browse X/Twitter](../../custom-skills/x-post-reader/SKILL.md)

- [Read X Posts and Threads](../../custom-skills/x_post_fetch/SKILL.md)

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
