import os
import discord
from discord.ext import commands

FONTS_IMAGE = os.path.join(os.path.dirname(__file__), "..", "data", "fonts.png")


class Autoresponder(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot:
            return
        if message.content.strip().lower() == ".fonts":
            await message.channel.send(file=discord.File(FONTS_IMAGE))


async def setup(bot: commands.Bot):
    await bot.add_cog(Autoresponder(bot))
