import os
import discord
from discord import app_commands
from discord.ext import commands

VERIFY_CHANNEL_ID = 1515174832667623475
VERIFY_ROLE_ID    = 1504421528970854522

_IS_LOCAL = os.getenv("BOT_ENV") != "production"

VERIFY_TEXT = (
    "⠀ ⠀ ⠀ ⠀ ⠀<:credstoawh:1513945288673591296> <:credstoawh:1513945345132859464>"
    " <a:1whitesparkles:1504268129533165720>  verify ੭﹕﹒\n\n"
    "⠀ ⠀   ⠀  ⠀ ︶ ⏝ ︶ <:credstonap:1513943860915605766>  ︶ ⏝ ︶\n\n"
    "⠀ ⠀   ⠀  ⠀ ╰ *you've been verified!*"
)


class Verify(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="verify", description="Verify yourself to access the server.")
    async def verify(self, interaction: discord.Interaction):
        if not _IS_LOCAL:
            return
        if interaction.channel_id != VERIFY_CHANNEL_ID:
            await interaction.response.send_message(
                "please use this command in the verify channel.", ephemeral=True
            )
            return

        role = interaction.guild.get_role(VERIFY_ROLE_ID)
        if role is None:
            await interaction.response.send_message("verify role not found.", ephemeral=True)
            return

        member = interaction.user
        if role in member.roles:
            await interaction.response.send_message("you're already verified!", ephemeral=True)
            return

        await member.add_roles(role)
        await interaction.response.send_message(VERIFY_TEXT)


async def setup(bot: commands.Bot):
    await bot.add_cog(Verify(bot))
