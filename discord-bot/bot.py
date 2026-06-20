import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import discord
from discord.ext import commands
from dotenv import load_dotenv
from datetime import datetime, timezone

load_dotenv()

# Hard stop if not running in production — prevents a local/dev instance from
# connecting to Discord alongside the production bot and causing duplicates.
if os.getenv("BOT_ENV") != "production":
    print("BOT_ENV is not 'production' — refusing to start. Set BOT_ENV=production to run.")
    raise SystemExit(0)


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, format, *args):
        pass  # silence access logs


def run_health_server():
    port = int(os.getenv("PORT", "8080"))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    server.serve_forever()


threading.Thread(target=run_health_server, daemon=True).start()

TOKEN = os.getenv("DISCORD_BOT_TOKEN")

ALLOWED_GUILD_ID = 1499443664135651562

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)


# Block all slash commands from outside the allowed guild
@bot.tree.interaction_check
async def guild_only(interaction: discord.Interaction) -> bool:
    if interaction.guild_id != ALLOWED_GUILD_ID:
        await interaction.response.send_message("this bot is private.", ephemeral=True)
        return False
    return True


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} (ID: {bot.user.id})")
    print(f"Connected to {len(bot.guilds)} server(s)")
    print("------")

    guild = discord.Object(id=ALLOWED_GUILD_ID)
    try:
        bot.tree.copy_global_to(guild=guild)
        synced = await bot.tree.sync(guild=guild)
        print(f"Synced {len(synced)} slash command(s) to guild {ALLOWED_GUILD_ID}")
    except Exception as e:
        print(f"Failed to sync commands: {e}")

    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.watching,
            name="/pawcha's customers .. 👀",
            start=datetime.now(timezone.utc),
        )
    )


@bot.event
async def on_command_error(ctx: commands.Context, error: commands.CommandError):
    if isinstance(error, commands.CommandNotFound):
        return
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"Missing argument: `{error.param.name}`.")
    elif isinstance(error, commands.BadArgument):
        await ctx.send("Invalid argument.")
    else:
        raise error


async def load_cogs():
    await bot.load_extension("cogs.general")
    await bot.load_extension("cogs.moderation")
    await bot.load_extension("cogs.queue")
    await bot.load_extension("cogs.welcome")
    await bot.load_extension("cogs.vouch")
    await bot.load_extension("cogs.sticky")
    await bot.load_extension("cogs.verify")
    await bot.load_extension("cogs.tickets")
    await bot.load_extension("cogs.autoresponder")


async def main():
    async with bot:
        await load_cogs()
        await bot.start(TOKEN)


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
