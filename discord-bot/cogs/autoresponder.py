import asyncio
import datetime
import os
import random
import discord
from discord.ext import commands

FONTS_IMAGE   = os.path.join(os.path.dirname(__file__), "..", "data", "fonts.png")
DIVIDER_IMAGE = os.path.join(os.path.dirname(__file__), "..", "data", "divider.png")

ASK_ROLE_ID = 1516457635375743107


class Autoresponder(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def _already_responded(self, channel: discord.TextChannel, window_secs: int = 4) -> bool:
        """True if this bot sent a message (or attachment) in the last *window_secs* seconds."""
        cutoff = discord.utils.utcnow() - datetime.timedelta(seconds=window_secs)
        async for msg in channel.history(limit=5):
            if msg.created_at < cutoff:
                break
            if msg.author.id == self.bot.user.id:
                return True
        return False

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot:
            return

        content = message.content.strip().lower()

        if content == ".fonts":
            await asyncio.sleep(random.uniform(0.2, 0.9))
            if not await self._already_responded(message.channel):
                await message.channel.send(file=discord.File(FONTS_IMAGE))

        elif content == ".divider":
            await asyncio.sleep(random.uniform(0.2, 0.9))
            if not await self._already_responded(message.channel):
                try:
                    await message.delete()
                except (discord.Forbidden, discord.NotFound):
                    pass
                await message.channel.send(file=discord.File(DIVIDER_IMAGE))

        elif content.startswith("!ask"):
            await asyncio.sleep(random.uniform(0.2, 0.9))
            if not await self._already_responded(message.channel):
                await message.channel.send(
                    f"<:credstonap:1513943860915605766> <@&{ASK_ROLE_ID}> *someone is requesting assistance!*"
                )


async def setup(bot: commands.Bot):
    await bot.add_cog(Autoresponder(bot))
