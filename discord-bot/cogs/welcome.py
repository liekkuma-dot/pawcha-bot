import asyncio
import datetime as dt
import os
import discord
from discord.ext import commands
from datetime import datetime, timezone

WELCOME_CHANNEL_ID  = 1515161264681124001
BOOST_CHANNEL_ID    = 1504262441528197200
QUICKLEAVE_LOG_ID   = 1499451370087120926
QUICKLEAVE_MINUTES  = 30

THUMBNAIL_URL = "https://cdn.discordapp.com/attachments/1512503313034383531/1514803170742767787/Untitled2363_20260608204750.png?ex=6a2cb1e3&is=6a2b6063&hm=7cce9c955ac0e3589b1a87ff3c3523484c7b2b852c451a84658294eb05b4d4c4&"
BANNER_URL    = "https://cdn.discordapp.com/attachments/1512503313034383531/1514803120956244119/Untitled12_20260609134318.png?ex=6a2cb1d7&is=6a2b6057&hm=1817904b94c4d365c41a77cd7800e345a7f1cab1b7c902e76a2a7eec77437996&"

# Production handles welcome/goodbye/boost. When running locally alongside
# production, stay silent on these events to avoid duplicates.
IS_LOCAL = os.getenv("BOT_ENV") != "production"


class Welcome(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # maps member_id -> datetime they joined (UTC)
        self._join_times: dict[int, datetime] = {}

    async def _already_sent(self, channel: discord.TextChannel, mention: str, window_secs: int = 5) -> bool:
        """Return True if this bot already sent a message mentioning *mention* in the last *window_secs* seconds."""
        cutoff = discord.utils.utcnow() - dt.timedelta(seconds=window_secs)
        async for msg in channel.history(limit=8):
            if msg.created_at < cutoff:
                break
            if msg.author.id != self.bot.user.id:
                continue
            # Check plain content and embed descriptions
            if mention in msg.content:
                return True
            for embed in msg.embeds:
                if embed.description and mention in embed.description:
                    return True
        return False

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        self._join_times[member.id] = datetime.now(timezone.utc)

        if IS_LOCAL:
            return

        channel = member.guild.get_channel(WELCOME_CHANNEL_ID)
        if channel is None:
            return

        # Small stagger then check — prevents doubles when both instances fire
        await asyncio.sleep(0.4)
        if await self._already_sent(channel, member.mention):
            return

        description = (
            f"# ⋮ welc {member.mention} <:credstoawh:1513945288673591296> <:credstoawh:1513945345132859464>\n\n"
            "let's **see** what we have **here**...\n\n"
            "<:div1credstoawh:1513983566453936300> <:div2credstoawh:1513983629850841260> "
            "<:div1credstoawh:1513983566453936300> <:div2credstoawh:1513983629850841260> "
            "<:div1credstoawh:1513983566453936300> <:div2credstoawh:1513983629850841260> "
            "<:div1credstoawh:1513983566453936300> <:div2credstoawh:1513983629850841260> "
            "<:div1credstoawh:1513983566453936300>\n\n"
            "<a:pinkpointingarrow:1499458586760314881> <#1504262104956538920>\n\n"
            "<a:pinkpointingarrow:1499458586760314881> <#1504427372336779355>\n\n"
            "<a:pinkpointingarrow:1499458586760314881> <#1504427658682044427>\n\n"
            "**verify** to see my portfolio <a:1pinkexclamationmark:1499458592070439062>\n\n"
            "-# ⋮ boost for personal role <a:1whitesparkles:1504268129533165720>"
        )

        embed = discord.Embed(description=description, color=0xFBEEF5)
        embed.set_thumbnail(url=THUMBNAIL_URL)
        embed.set_image(url=BANNER_URL)
        await channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member):
        if IS_LOCAL:
            return

        if before.premium_since is None and after.premium_since is not None:
            channel = after.guild.get_channel(BOOST_CHANNEL_ID)
            if channel is None:
                return

            await asyncio.sleep(0.4)
            if await self._already_sent(channel, after.mention):
                return

            description = (
                f"# ty for boosting {after.mention}\n"
                "<:div1credstoawh:1513983566453936300> <:div2credstoawh:1513983629850841260> "
                "<:div1credstoawh:1513983566453936300> <:div2credstoawh:1513983629850841260> "
                "<:div1credstoawh:1513983566453936300> <:div2credstoawh:1513983629850841260> "
                "<:div1credstoawh:1513983566453936300> <:div2credstoawh:1513983629850841260> "
                "<:div1credstoawh:1513983566453936300> <:div2credstoawh:1513983629850841260> "
                "<:div1credstoawh:1513983566453936300> <:div2credstoawh:1513983629850841260>\n\n"
                "<:credstoawh:1513945288673591296> <:credstoawh:1513945345132859464> - *make a ticket under support to claim ur personal role*\n\n"
                "<a:1whitesparkles:1504268129533165720> <#1504427464494022656>\n\n"
                "<:credstonap:1513943860915605766> - *if you unboost your role will be revoked*"
            )
            embed = discord.Embed(description=description, color=0xFBEEF5)
            embed.set_thumbnail(url=THUMBNAIL_URL)
            embed.set_image(url=BANNER_URL)
            await channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        join_time = self._join_times.pop(member.id, None)

        if IS_LOCAL:
            return

        welcome_channel = member.guild.get_channel(WELCOME_CHANNEL_ID)
        if welcome_channel is not None:
            await asyncio.sleep(0.4)
            if not await self._already_sent(welcome_channel, member.mention):
                await welcome_channel.send(
                    f"**goodbye** {member.mention}, we hope u enjoyed your stay !!"
                )

        if join_time is None:
            return

        elapsed = (datetime.now(timezone.utc) - join_time).total_seconds() / 60
        if elapsed > QUICKLEAVE_MINUTES:
            return

        log_channel = member.guild.get_channel(QUICKLEAVE_LOG_ID)
        if log_channel is None:
            return

        minutes_stayed = int(elapsed)
        embed = discord.Embed(
            description=(
                f"**{discord.utils.escape_markdown(str(member))}** left within **{minutes_stayed}m** of joining.\n"
                f"-# id: `{member.id}`"
            ),
            color=0xFBEEF5,
        )
        await log_channel.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Welcome(bot))
