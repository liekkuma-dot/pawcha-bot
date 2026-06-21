import asyncio
import os
import discord
from discord.ext import commands

FONTS_IMAGE   = os.path.join(os.path.dirname(__file__), "..", "data", "fonts.png")
DIVIDER_IMAGE = os.path.join(os.path.dirname(__file__), "..", "data", "divider.png")

ASK_ROLE_ID = 1516457635375743107

# Only the local workspace bot (no BOT_ENV set) handles autoresponses.
# Production sets BOT_ENV=production via start.sh and stays silent.
_IS_LOCAL = os.getenv("BOT_ENV") != "production"


class Autoresponder(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if not _IS_LOCAL:
            return
        if message.author.bot:
            return

        content = message.content.strip().lower()

        if content == ".fonts":
            await message.channel.send(file=discord.File(FONTS_IMAGE))

        elif content == ".divider":
            try:
                await message.delete()
            except (discord.Forbidden, discord.NotFound):
                pass
            await message.channel.send(file=discord.File(DIVIDER_IMAGE))

        elif content.startswith("!ask"):
            await message.channel.send(
                f"<:credstonap:1513943860915605766> <@&{ASK_ROLE_ID}> *someone is requesting assistance!*"
            )


async def setup(bot: commands.Bot):
    await bot.add_cog(Autoresponder(bot))
