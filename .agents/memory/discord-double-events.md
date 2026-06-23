---
name: Discord double event root causes
description: Why pawcha bot sends everything twice and how it's fixed
---

Two separate root causes for double messages:

**1. Reconnect replays (primary cause)**
Two bots share the same token → they constantly kick each other off the gateway → local reconnects → Discord replays recent events → same event fires twice.
Fix: timestamp guard on every handler. Drop events older than 30s — they're replays.
- `on_member_join`: check `member.joined_at` age
- `on_message`: check `message.created_at` age
- `on_member_update` (boost): check `after.premium_since` age

**2. Production bot also firing (secondary cause)**
Production runs `python discord-bot/bot.py` directly (NOT via start.sh), so BOT_ENV is never set. All IS_LOCAL guards based on BOT_ENV were ineffective.
Fix: flipped to opt-in model. `IS_LOCAL = os.getenv("BOT_ACTIVE") == "1"`. Local workflow runs `BOT_ACTIVE=1 python discord-bot/bot.py`. Production runs bare → IS_LOCAL=False → silent.
The 3s delay + history check in welcome.py handles any residual cross-process cases.

**Why `_pending_*` sets don't fix replays**
Sets are cleared after each successful send (via `finally: discard`). Replay events arrive seconds-to-minutes AFTER the set was cleared, so they're not blocked.

**Production code sync**
Production (Reserved VM) does NOT auto-sync workspace code. It runs from a deployment snapshot. Can't redeploy due to phone verification. This is why the production-silencing approach requires the age-based replay guard as a backstop.
