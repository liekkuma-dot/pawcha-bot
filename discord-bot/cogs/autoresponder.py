import os
import sys
import discord
from discord.ext import commands

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from utils import should_skip

FONTS_IMAGE   = os.path.join(os.path.dirname(__file__), "..", "data", "fonts.png")
DIVIDER_IMAGE = os.path.join(os.path.dirname(__file__), "..", "data", "divider.png")

ASK_ROLE_ID = 1516457635375743107


class Autoresponder(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot:
            return

        content = message.content.strip()

        if content.lower() == ".fonts":
            if not await should_skip(message.channel, self.bot.user.id):
                await message.channel.send(file=discord.File(FONTS_IMAGE))

        if content.lower() == ".divider":
            if not await should_skip(message.channel, self.bot.user.id):
                try:
                    await message.delete()
                except (discord.Forbidden, discord.NotFound):
                    pass
                await message.channel.send(file=discord.File(DIVIDER_IMAGE))

        if content.lower().startswith("!ask"):
            if not await should_skip(message.channel, self.bot.user.id):
                await message.channel.send(
                    f"<:credstonap:1513943860915605766> <@&{ASK_ROLE_ID}> *someone is requesting assistance!*"
                )


async def setup(bot: commands.Bot):
    await bot.add_cog(Autoresponder(bot))
