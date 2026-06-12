import discord
from discord.ext import commands


class Moderation(commands.Cog):
    """Moderation commands (requires appropriate permissions)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command(name="kick")
    @commands.has_permissions(kick_members=True)
    async def kick(self, ctx: commands.Context, member: discord.Member, *, reason: str = "No reason provided"):
        """Kick a member. Usage: !kick @user [reason]"""
        if member == ctx.author:
            await ctx.send("You cannot kick yourself.")
            return
        if member.top_role >= ctx.author.top_role:
            await ctx.send("You cannot kick someone with an equal or higher role.")
            return
        await member.kick(reason=reason)
        await ctx.send(f"Kicked **{member}** — {reason}")

    @commands.command(name="ban")
    @commands.has_permissions(ban_members=True)
    async def ban(self, ctx: commands.Context, member: discord.Member, *, reason: str = "No reason provided"):
        """Ban a member. Usage: !ban @user [reason]"""
        if member == ctx.author:
            await ctx.send("You cannot ban yourself.")
            return
        if member.top_role >= ctx.author.top_role:
            await ctx.send("You cannot ban someone with an equal or higher role.")
            return
        await member.ban(reason=reason)
        await ctx.send(f"Banned **{member}** — {reason}")

    @commands.command(name="unban")
    @commands.has_permissions(ban_members=True)
    async def unban(self, ctx: commands.Context, *, username: str):
        """Unban a user by username. Usage: !unban Username"""
        bans = [entry async for entry in ctx.guild.bans()]
        for ban_entry in bans:
            user = ban_entry.user
            if str(user) == username or user.name == username:
                await ctx.guild.unban(user)
                await ctx.send(f"Unbanned **{user}**")
                return
        await ctx.send(f"No banned user found matching `{username}`")

    @commands.command(name="purge")
    @commands.has_permissions(manage_messages=True)
    async def purge(self, ctx: commands.Context, amount: int):
        """Delete a number of messages. Usage: !purge <amount>"""
        if amount < 1 or amount > 100:
            await ctx.send("Please specify between 1 and 100 messages.")
            return
        deleted = await ctx.channel.purge(limit=amount + 1)
        msg = await ctx.send(f"Deleted **{len(deleted) - 1}** message(s).")
        await msg.delete(delay=3)

    @commands.command(name="mute")
    @commands.has_permissions(moderate_members=True)
    async def mute(self, ctx: commands.Context, member: discord.Member, minutes: int = 10, *, reason: str = "No reason provided"):
        """Timeout a member. Usage: !mute @user [minutes] [reason]"""
        import datetime
        if member == ctx.author:
            await ctx.send("You cannot mute yourself.")
            return
        duration = datetime.timedelta(minutes=minutes)
        await member.timeout(duration, reason=reason)
        await ctx.send(f"Muted **{member}** for {minutes} minute(s) — {reason}")

    @kick.error
    @ban.error
    @unban.error
    @purge.error
    @mute.error
    async def mod_error(self, ctx: commands.Context, error: commands.CommandError):
        if isinstance(error, commands.MissingPermissions):
            await ctx.send("You don't have permission to use this command.")
        elif isinstance(error, commands.MemberNotFound):
            await ctx.send("Member not found. Make sure to mention them with @.")
        elif isinstance(error, commands.BadArgument):
            await ctx.send(f"Invalid argument. Use `!help {ctx.command}` for usage.")


async def setup(bot: commands.Bot):
    await bot.add_cog(Moderation(bot))
