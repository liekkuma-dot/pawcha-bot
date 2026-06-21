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

# Only the instance without BOT_ENV (the local workspace bot) handles events.
# Production sets BOT_ENV=production via start.sh and stays completely silent.
_IS_LOCAL = os.getenv("BOT_ENV") != "production"


class Welcome(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._join_times: dict[int, datetime] = {}
        # In-process dedup: tracks member IDs already handled within 10 s
        self._sent_join: dict[int, datetime] = {}
        self._sent_leave: dict[int, datetime] = {}
        self._sent_boost: dict[int, datetime] = {}

    def _recent(self, store: dict[int, datetime], member_id: int, window: int = 10) -> bool:
        """Return True if this member_id was handled within *window* seconds."""
        last = store.get(member_id)
        if last is None:
            return False
        return (datetime.now(timezone.utc) - last).total_seconds() < window

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        self._join_times[member.id] = datetime.now(timezone.utc)
        if not _IS_LOCAL:
            return
        if self._recent(self._sent_join, member.id):
            return
        self._sent_join[member.id] = datetime.now(timezone.utc)

        channel = member.guild.get_channel(WELCOME_CHANNEL_ID)
        if channel is None:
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
        if not _IS_LOCAL:
            return
        if before.premium_since is None and after.premium_since is not None:
            if self._recent(self._sent_boost, after.id):
                return
            self._sent_boost[after.id] = datetime.now(timezone.utc)

            channel = after.guild.get_channel(BOOST_CHANNEL_ID)
            if channel is None:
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
        if not _IS_LOCAL:
            return
        if self._recent(self._sent_leave, member.id):
            return
        self._sent_leave[member.id] = datetime.now(timezone.utc)

        welcome_channel = member.guild.get_channel(WELCOME_CHANNEL_ID)
        if welcome_channel is not None:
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
