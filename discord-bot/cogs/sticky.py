import asyncio
import datetime
import json
import os
import random
import discord
from discord.ext import commands

# Channels that get a sticky bumped after every non-bot message.
# Verify channel is intentionally excluded — it's managed separately.
STICKIES: dict[int, str] = {
    1504427658682044427: (
        "# ♡・νσυchιng <:credstoawh:1513945288673591296> <:credstoawh:1513945345132859464>\n\n"
        "<a:1whitesparkles:1504268129533165720>  <a:pinkpointingarrow:1499458586760314881>  do /vouch and use my bot !\n\n"
        "<a:1whitesparkles:1504268129533165720> <a:pinkpointingarrow:1499458586760314881>  fill out **ALL options** or ban.\n\n"
        "<a:1whitesparkles:1504268129533165720> <a:pinkpointingarrow:1499458586760314881>  if you ordered just an asset w no upload cred /pawcha to avoid getting dmca + ban"
    ),
    1516174858210250835: (
        "<a:pinkpointingarrow:1499458586760314881> *you* can type *!ask* before, or after your question to ping staff!"
    ),
}

# Verify channel: post once on startup, never bump again.
_VERIFY_CHANNEL_ID   = 1515174832667623475
_VERIFY_STICKY_TEXT  = "<a:noted:1504268972470567034> use **/verify** to gain access to my portfolio!"

_IS_LOCAL = os.getenv("BOT_ACTIVE") == "1"
_BUMP_DELAY = (0.1, 0.3)

_STATE_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "sticky_state.json")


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
            f"[sticky] BOT_ACTIVE={os.getenv('BOT_ACTIVE')!r}  IS_LOCAL={_IS_LOCAL}  "
            f"bump channels={list(STICKIES.keys())}"
        )

    async def _enforce_verify_sticky(self):
        """Ensure exactly one verify sticky exists. Delete extras, post if missing."""
        await self.bot.wait_until_ready()
        channel = self.bot.get_channel(_VERIFY_CHANNEL_ID)
        if channel is None:
            print(f"[sticky] verify channel not found in cache")
            return

        matches: list[discord.Message] = []
        async for msg in channel.history(limit=40):
            if msg.author.id == self.bot.user.id and msg.content == _VERIFY_STICKY_TEXT:
                matches.append(msg)

        # Delete all but the most recent (matches[0] = newest).
        for extra in matches[1:]:
            try:
                await extra.delete()
                print(f"[sticky] deleted duplicate verify sticky: {extra.id}")
            except (discord.NotFound, discord.Forbidden):
                pass

        if matches:
            print(f"[sticky] verify sticky ok: {matches[0].id}")
        else:
            # No sticky found — post one.
            msg = await channel.send(_VERIFY_STICKY_TEXT)
            print(f"[sticky] posted missing verify sticky: {msg.id}")

    async def _cleanup_bump_stickies(self):
        """Clean up duplicate bump-channel stickies and sync state file."""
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
                # Sync state file with actual current sticky ID.
                self._sticky_ids[channel_id] = matches[0].id
                _save_ids(self._sticky_ids)
                print(f"[sticky] synced #{channel.name} → {matches[0].id}")

    @commands.Cog.listener()
    async def on_ready(self):
        if not _IS_LOCAL:
            return
        asyncio.ensure_future(self._enforce_verify_sticky())
        asyncio.ensure_future(self._cleanup_bump_stickies())

    async def _bump_sticky(self, channel: discord.TextChannel):
        text = STICKIES[channel.id]

        old_id = self._sticky_ids.get(channel.id)
        if old_id:
            try:
                old = await channel.fetch_message(old_id)
                await old.delete()
            except (discord.NotFound, discord.Forbidden):
                pass

        await asyncio.sleep(random.uniform(*_BUMP_DELAY))
        cutoff = discord.utils.utcnow() - datetime.timedelta(seconds=5)
        async for msg in channel.history(limit=5):
            if msg.author.id == self.bot.user.id and msg.created_at > cutoff:
                print(f"[sticky] skipping #{channel.name} — already posted {msg.id}")
                self._sticky_ids[channel.id] = msg.id
                _save_ids(self._sticky_ids)
                return

        print(f"[sticky] bumping #{channel.name} ({channel.id})")
        new_sticky = await channel.send(text)
        self._sticky_ids[channel.id] = new_sticky.id
        _save_ids(self._sticky_ids)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if not _IS_LOCAL:
            return
        if message.channel.id not in STICKIES:
            return
        if message.author.id == self.bot.user.id:
            return
        if message.interaction is not None:
            return
        # Drop reconnect replays.
        age = (discord.utils.utcnow() - message.created_at).total_seconds()
        if age > 30:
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
        await asyncio.sleep(0.2)
        channel = self.bot.get_channel(interaction.channel_id)
        if channel:
            await self._bump_sticky(channel)


async def setup(bot: commands.Bot):
    await bot.add_cog(Sticky(bot))
