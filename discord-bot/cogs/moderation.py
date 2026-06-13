import discord
from discord import app_commands
from discord.ext import commands


ALLOWED_USER_ID = 1464092636137783491
ALLOWED_ROLE_ID = 1512519209849065524


def is_allowed(interaction: discord.Interaction) -> bool:
    if interaction.user.id == ALLOWED_USER_ID:
        return True
    if isinstance(interaction.user, discord.Member):
        return any(r.id == ALLOWED_ROLE_ID for r in interaction.user.roles)
    return False


class Moderation(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # ── /ban ─────────────────────────────────────────────────────────────────
    @app_commands.command(name="ban", description="Ban a member from the server.")
    @app_commands.describe(member="The member to ban", reason="Reason for the ban")
    async def ban(self, interaction: discord.Interaction, member: discord.Member, reason: str = "no reason provided"):
        await interaction.response.defer(ephemeral=True)

        if not is_allowed(interaction):
            await interaction.followup.send("you don't have permission to use this.", ephemeral=True)
            return
        if member.id == interaction.user.id:
            await interaction.followup.send("you can't ban yourself.", ephemeral=True)
            return

        # DM the user before banning
        try:
            dm_embed = discord.Embed(
                description=f"you have been banned from **{interaction.guild.name}**.\n**reason:** {reason}",
                color=0xFBEEF5,
            )
            await member.send(embed=dm_embed)
        except discord.Forbidden:
            pass

        await member.ban(reason=reason)
        await interaction.followup.send(f"banned **{member}** — {reason}", ephemeral=True)

    # ── /kick ─────────────────────────────────────────────────────────────────
    @app_commands.command(name="kick", description="Kick a member from the server.")
    @app_commands.describe(member="The member to kick", reason="Reason for the kick")
    async def kick(self, interaction: discord.Interaction, member: discord.Member, reason: str = "no reason provided"):
        await interaction.response.defer(ephemeral=True)

        if not is_allowed(interaction):
            await interaction.followup.send("you don't have permission to use this.", ephemeral=True)
            return
        if member.id == interaction.user.id:
            await interaction.followup.send("you can't kick yourself.", ephemeral=True)
            return

        await member.kick(reason=reason)
        await interaction.followup.send(f"kicked **{member}** — {reason}", ephemeral=True)


    # ── /unban ────────────────────────────────────────────────────────────────
    @app_commands.command(name="unban", description="Unban a user by their Discord ID.")
    @app_commands.describe(user_id="The Discord ID of the user to unban")
    async def unban(self, interaction: discord.Interaction, user_id: str):
        await interaction.response.defer(ephemeral=True)

        if not is_allowed(interaction):
            await interaction.followup.send("you don't have permission to use this.", ephemeral=True)
            return

        try:
            user = await self.bot.fetch_user(int(user_id))
        except (discord.NotFound, ValueError):
            await interaction.followup.send("couldn't find a user with that ID.", ephemeral=True)
            return

        try:
            await interaction.guild.unban(user)
            await interaction.followup.send(f"unbanned **{user}**.", ephemeral=True)
        except discord.NotFound:
            await interaction.followup.send("that user isn't banned.", ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Moderation(bot))
