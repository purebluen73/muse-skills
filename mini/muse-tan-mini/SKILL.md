---
name: muse-tan
description: Read X (Twitter) posts and threads in full — unroll a thread, read a long-form X Article body, and tell quoted posts apart from replies. Use when the user shares an x.com link and asks what it says, or wants the full text of a post or thread.
---

# Read X Posts and Threads (mini version)

## Important: what this mini version is

The original muse-tan (nyanshiba/muse-tan) is a Muse-only custom connector (`custom.x_thread`) — it cannot be installed on the mini, because Paseo agents cannot use Muse's connectors. This mini version provides the **same function** (read a post/thread in full) using the x-post-reader tool, which talks to the same FxEmbed backend. No connector install is needed on the mini; the x-post-reader skill must be installed first (see `x-post-reader` mini skill).

## Read a post or thread

Use the x-post-reader CLI (or the FxEmbed API directly with curl). Give the URL exactly as the user shared it.

```bash
# Full thread, unrolled (first choice for threads and X Articles)
python3 ~/x-tools/x-post-reader/scripts/xpost.py thread <url-or-id>

# Thread plus replies
python3 ~/x-tools/x-post-reader/scripts/xpost.py replies <url-or-id> --count 20

# Single post with full detail (incl. X Article body, media, views)
python3 ~/x-tools/x-post-reader/scripts/xpost.py tweet <url-or-id>
```

Direct API equivalents (base `https://api.fxtwitter.com`):

| Want | Endpoint |
|---|---|
| Thread unrolled | `/2/thread/<id>` |
| Thread + replies | `/2/conversation/<id>` |
| One post, full detail | `/i/status/<id>` (v1) |

## Read the result

- Keep the sections apart when you summarize. The author's own thread, quoted posts (other people's words quoted by the thread), and replies by others are different things — do not present replies as part of the author's claim.
- Present an article post's body as the article. Its heading lines and any fenced code block are part of the article — do not drop a code block when the user asked for the full text.
- If a post's substance may live in its images (screenshots of documents, settings, or chat logs), fetch the media URLs from the output and read them; say so when an image could not be read.

## Handle failures

- If the thread/conversation endpoint returns 404 or empty, report the post as unavailable through this route and offer the ego-browser fallback (the mini's ego lite browser is logged in to your X account and can open x.com directly). Name which route actually produced the text when you report back.
- Never retry in a loop and never widen one shared link into bulk collection. One shared link is one read.
- For keyword search, this skill has no search tool — use the muse-xkit mini skill instead. Search via x-post-reader returns 503/empty for many queries; treat empty as "not indexed", never as "nothing exists".

## Mini rules (always apply)

- Coding work uses an isolated git worktree on an independent branch, never main, never auto-merge, push, publish, or deploy.
- The worker must not verify its own work.
- Money, push, deploy, delete, and live trading pause for the user's confirmation first.
- This skill is read-only for X: never post, reply, like, repost, or follow.
