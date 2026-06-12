# Discord Bot

A Python Discord bot built with discord.py.

## Setup

1. Add your `DISCORD_BOT_TOKEN` secret in Replit's Secrets tab.
2. Start the **Discord Bot** workflow.

## Prefix Commands

All prefix commands use `!` by default.

| Command | Description |
|---|---|
| `!ping` | Check bot latency |
| `!hello` | Say hello |
| `!echo <message>` | Repeat a message |
| `!userinfo [@user]` | Show user info |
| `!serverinfo` | Show server info |
| `!uptime` | Show bot uptime |

### Moderation (requires permissions)

| Command | Description |
|---|---|
| `!kick @user [reason]` | Kick a member |
| `!ban @user [reason]` | Ban a member |
| `!unban username` | Unban a member |
| `!purge <1-100>` | Delete messages |
| `!mute @user [minutes] [reason]` | Timeout a member |

## Slash Commands

| Command | Description |
|---|---|
| `/ping` | Check bot latency |
| `/hello` | Say hello |

## Adding the Bot to Your Server

In the Discord Developer Portal:
1. Go to **OAuth2 → URL Generator**
2. Scopes: `bot`, `applications.commands`
3. Bot Permissions: `Send Messages`, `Read Messages/View Channels`, `Embed Links`, `Manage Messages`, `Kick Members`, `Ban Members`, `Moderate Members`
4. Copy the generated URL and open it to invite the bot.

## Project Structure

```
discord-bot/
├── bot.py              # Entry point — bot setup and event handlers
├── cogs/
│   ├── general.py      # General commands (ping, userinfo, etc.)
│   └── moderation.py   # Moderation commands (kick, ban, purge, etc.)
└── README.md
```
