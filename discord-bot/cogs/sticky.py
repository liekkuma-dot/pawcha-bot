import asyncio
import datetime
import json
import os
import random
import discord
from discord.ext import commands

# All sticky channels with their text
STICKIES: dict[int, str] = {
    1504427658682044427: (
        "# ♡・νσυchιng <:credstoawh:1513945288673591296> <:credstoawh:1513945345132859464>\n\n"
        "<a:1whitesparkles:1504268129533165720>  <a:pinkpointingarrow:1499458586760314881>  do /vouch and use my bot !\n\n"
        "<a:1whitesparkles:1504268129533165720> <a:pinkpointingarrow:1499458586760314881>  fill out **ALL options** or ban.\n\n"
        "<a:1whitesparkles:1504268129533165720> <a:pinkpointingarrow:1499458586760314881>  if you ordered just an asset w no upload cred /pawcha to avoid getting dmca + ban"
    ),
    1515174832667623475: (
        "<a:noted:1504268972470567034> use **/verify** to gain access to my portfolio!"
    ),
    1516174858210250835: (
        "<a:pinkpointingarrow:1499458586760314881> *you* can type *!ask* before, or after your question to ping staff!"
    ),
}

# Local bot acts faster so it always beats production's 1 s delay,
# making production's dedup check see the already-posted sticky and skip.
# Only the local workspace bot handles stickies.
# Production sets BOT_ENV=production via start.sh and stays silent.
_IS_LOCAL = os.getenv("BOT_ENV") != "production"
_BUMP_DELAY = (0.1, 0.3)

_STATE_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "sticky_state.json")

# Verify channel — never re-post sticky after slash commands here;
# the /verify response itself is the point of the sticky.
_VERIFY_CHANNEL_ID = 1515174832667623475


def _load_ids() -> dict[int, int]:
    try:
        with open(_STATE_FILE) as f:
            return {int(k): int(v) for k, v in json.load(f).items()}
    except (FileNotFoundError, json.JSONDecodeError, ValueError):
        return {}


def _save_ids(ids: dict[int, int]) -> None:
    with open(_STATE_FILE, "w") as f:
        json.dump({str(k): v for k, v in ids.items()}, f)


class Sticky(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._sticky_ids: dict[int, int] = _load_ids()
        print(
            f"[sticky] IS_LOCAL={_IS_LOCAL}  BOT_ENV={os.getenv('BOT_ENV')!r}  "
            f"active channels={list(STICKIES.keys())}"
        )

    async def _cleanup_duplicates(self):
        """Delete extra sticky messages left by previous runs."""
        await self.bot.wait_until_ready()
        for channel_id, expected_text in STICKIES.items():
            channel = self.bot.get_channel(channel_id)
            if channel is None:
                continue
            matches: list[discord.Message] = []
            async for msg in channel.history(limit=30):
                if msg.author.id == self.bot.user.id and msg.content == expected_text:
                    matches.append(msg)
            for extra in matches[1:]:
                try:
                    await extra.delete()
                    print(f"[sticky] deleted duplicate in #{channel.name}: {extra.id}")
                except (discord.NotFound, discord.Forbidden):
                    pass
            if matches:
                self._sticky_ids[channel_id] = matches[0].id
                _save_ids(self._sticky_ids)

    @commands.Cog.listener()
    async def on_ready(self):
        asyncio.ensure_future(self._cleanup_duplicates())

    async def _bump_sticky(self, channel: discord.TextChannel):
        text = STICKIES[channel.id]

        old_id = self._sticky_ids.get(channel.id)
        if old_id:
            try:
                old = await channel.fetch_message(old_id)
                await old.delete()
            except (discord.NotFound, discord.Forbidden):
                pass

        # Staggered check — faster instance posts; slower one sees it and skips.
        await asyncio.sleep(random.uniform(*_BUMP_DELAY))
        cutoff = discord.utils.utcnow() - datetime.timedelta(seconds=5)
        async for msg in channel.history(limit=5):
            if msg.author.id == self.bot.user.id and msg.created_at > cutoff:
                print(f"[sticky] skipping #{channel.name} — already posted {msg.id}")
                self._sticky_ids[channel.id] = msg.id
                _save_ids(self._sticky_ids)
                return

        print(f"[sticky] posting in #{channel.name} ({channel.id})")
        new_sticky = await channel.send(text)
        self._sticky_ids[channel.id] = new_sticky.id
        _save_ids(self._sticky_ids)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if not _IS_LOCAL:
            return
        if message.channel.id not in STICKIES:
            return
        # Never bump the verify channel sticky — it's managed on startup only.
        if message.channel.id == _VERIFY_CHANNEL_ID:
            return
        if message.author.id == self.bot.user.id:
            return
        # Skip interaction responses (e.g. /verify confirmation message).
        if message.interaction is not None:
            return
        await self._bump_sticky(message.channel)

    @commands.Cog.listener()
    async def on_interaction(self, interaction: discord.Interaction):
        if not _IS_LOCAL:
            return
        if interaction.channel_id not in STICKIES:
            return
        if interaction.type != discord.InteractionType.application_command:
            return
        # Never bump the verify channel sticky after a slash command.
        if interaction.channel_id == _VERIFY_CHANNEL_ID:
            return
        cmd_name = (interaction.data or {}).get("name", "")
        if cmd_name == "verify":
            return
        await asyncio.sleep(0.2)
        channel = self.bot.get_channel(interaction.channel_id)
        if channel:
            await self._bump_sticky(channel)


async def setup(bot: commands.Bot):
    await bot.add_cog(Sticky(bot))
