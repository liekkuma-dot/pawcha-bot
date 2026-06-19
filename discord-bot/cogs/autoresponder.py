import os
import discord
from discord.ext import commands

FONTS_IMAGE   = os.path.join(os.path.dirname(__file__), "..", "data", "fonts.png")
DIVIDER_IMAGE = os.path.join(os.path.dirname(__file__), "..", "data", "divider.png")

ASK_ROLE_ID = 1516457635375743107

# When running alongside the published production bot (which handles .fonts),
# only handle commands that were added after the last publish.
# BOT_ENV=production is exported by start.sh on the production VM; local dev has no BOT_ENV.
IS_LOCAL = os.getenv("BOT_ENV") != "production"


class Autoresponder(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot:
            return

        content = message.content.strip()

        # .fonts — production already handles this; only respond when running alone
        if content.lower() == ".fonts" and not IS_LOCAL:
            await message.channel.send(file=discord.File(FONTS_IMAGE))

        # .divider — added after publish, only local handles it
        if content.lower() == ".divider" and IS_LOCAL:
            try:
                await message.delete()
            except (discord.Forbidden, discord.NotFound):
                pass
            await message.channel.send(file=discord.File(DIVIDER_IMAGE))

        # !ask — added after publish, only local handles it
        if content.lower().startswith("!ask") and IS_LOCAL:
            await message.channel.send(
                f"<:credstonap:1513943860915605766> <@&{ASK_ROLE_ID}> *someone is requesting assistance!*"
            )


async def setup(bot: commands.Bot):
    await bot.add_cog(Autoresponder(bot))
