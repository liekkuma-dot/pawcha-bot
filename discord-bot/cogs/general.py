import os
import time
import discord
from discord import app_commands
from discord.ext import commands

IS_LOCAL = os.getenv("NODE_ENV") != "production"


class General(commands.Cog):
    """General-purpose commands."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._start_time = time.time()

    @commands.command(name="ping")
    async def ping(self, ctx: commands.Context):
        if IS_LOCAL:
            return
        latency = round(self.bot.latency * 1000)
        await ctx.send(f"Pong! Latency: **{latency}ms**")

    @commands.command(name="hello")
    async def hello(self, ctx: commands.Context):
        if IS_LOCAL:
            return
        await ctx.send(f"Hello, {ctx.author.mention}!")

    @commands.command(name="echo")
    async def echo(self, ctx: commands.Context, *, message: str):
        if IS_LOCAL:
            return
        await ctx.message.delete()
        await ctx.send(message)

    @commands.command(name="userinfo")
    async def userinfo(self, ctx: commands.Context, member: discord.Member = None):
        if IS_LOCAL:
            return
        member = member or ctx.author
        embed = discord.Embed(
            title=f"User Info — {member.display_name}",
            color=member.color if member.color != discord.Color.default() else discord.Color.blurple(),
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="Username", value=str(member), inline=True)
        embed.add_field(name="ID", value=member.id, inline=True)
        embed.add_field(name="Bot", value="Yes" if member.bot else "No", inline=True)
        embed.add_field(
            name="Account Created",
            value=discord.utils.format_dt(member.created_at, style="D"),
            inline=True,
        )
        embed.add_field(
            name="Joined Server",
            value=discord.utils.format_dt(member.joined_at, style="D") if member.joined_at else "N/A",
            inline=True,
        )
        roles = [r.mention for r in reversed(member.roles) if r.name != "@everyone"]
        embed.add_field(
            name=f"Roles ({len(roles)})",
            value=", ".join(roles) if roles else "None",
            inline=False,
        )
        await ctx.send(embed=embed)

    @commands.command(name="serverinfo")
    async def serverinfo(self, ctx: commands.Context):
        if IS_LOCAL:
            return
        guild = ctx.guild
        embed = discord.Embed(
            title=guild.name,
            description=guild.description or "No description",
            color=discord.Color.blurple(),
        )
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)
        embed.add_field(name="Owner", value=guild.owner.mention if guild.owner else "Unknown", inline=True)
        embed.add_field(name="Members", value=guild.member_count, inline=True)
        embed.add_field(name="Channels", value=len(guild.channels), inline=True)
        embed.add_field(name="Roles", value=len(guild.roles), inline=True)
        embed.add_field(name="Boosts", value=guild.premium_subscription_count, inline=True)
        embed.add_field(
            name="Created",
            value=discord.utils.format_dt(guild.created_at, style="D"),
            inline=True,
        )
        await ctx.send(embed=embed)

    @commands.command(name="uptime")
    async def uptime(self, ctx: commands.Context):
        if IS_LOCAL:
            return
        elapsed = int(time.time() - self._start_time)
        hours, remainder = divmod(elapsed, 3600)
        minutes, seconds = divmod(remainder, 60)
        await ctx.send(f"Uptime: **{hours}h {minutes}m {seconds}s**")

    @app_commands.command(name="tax", description="calculate robux after the 30% gamepass tax")
    @app_commands.describe(robux="the amount of robux you want to receive")
    async def tax(self, interaction: discord.Interaction, robux: int):
        if IS_LOCAL:
            return
        charge = round(robux / 0.7)
        after_tax = round(charge * 0.7)
        embed = discord.Embed(
            description=(
                f"to receive **{robux:,} R$** you need to charge **{charge:,} R$**\n"
                f"-# roblox takes 30% gamepass tax — you'll get back {after_tax:,} R$"
            ),
            color=0xFBEEF5,
        )
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(General(bot))
