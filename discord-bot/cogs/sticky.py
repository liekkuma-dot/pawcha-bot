import asyncio
import datetime
import json
import os
import random
import discord
from discord.ext import commands

IS_LOCAL = os.getenv("BOT_ENV") != "production"

# All sticky channels with their text
_ALL_STICKIES: dict[int, str] = {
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

# Local dev instance never bumps stickies — production owns all sticky channels.
STICKIES: dict[int, str] = {} if IS_LOCAL else _ALL_STICKIES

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
            f"[sticky] IS_LOCAL={IS_LOCAL}  BOT_ENV={os.getenv('BOT_ENV')!r}  "
            f"active channels={list(STICKIES.keys())}"
        )

    async def _cleanup_duplicates(self):
        """Delete extra sticky messages left by previous runs in ALL channels.

        Both local and production run this on startup so that even when
        production can't be redeployed, the local instance cleans up any
        accumulated duplicates every time it (re)starts.
        """
        await self.bot.wait_until_ready()
        for channel_id, expected_text in _ALL_STICKIES.items():
            channel = self.bot.get_channel(channel_id)
            if channel is None:
                continue
            # Find all bot messages whose content matches the sticky text
            matches: list[discord.Message] = []
            async for msg in channel.history(limit=30):
                if msg.author.id == self.bot.user.id and msg.content == expected_text:
                    matches.append(msg)  # newest first
            # Keep the most recent; delete the rest
            for extra in matches[1:]:
                try:
                    await extra.delete()
                    print(f"[sticky] deleted duplicate in #{channel.name}: {extra.id}")
                except (discord.NotFound, discord.Forbidden):
                    pass
            # Record the surviving message so _bump_sticky can delete it next time
            if matches:
                self._sticky_ids[channel_id] = matches[0].id
                _save_ids(self._sticky_ids)

    @commands.Cog.listener()
    async def on_ready(self):
        asyncio.ensure_future(self._cleanup_duplicates())

    async def _bump_sticky(self, channel: discord.TextChannel):
        text = STICKIES[channel.id]

        # Delete the previously tracked sticky
        old_id = self._sticky_ids.get(channel.id)
        if old_id:
            try:
                old = await channel.fetch_message(old_id)
                await old.delete()
            except (discord.NotFound, discord.Forbidden):
                pass

        # Race-condition guard: stagger slightly then check if another instance
        # already posted a sticky in the last 3 seconds, and if so back off.
        await asyncio.sleep(random.uniform(0.2, 0.8))
        cutoff = discord.utils.utcnow() - datetime.timedelta(seconds=3)
        async for msg in channel.history(limit=5):
            if msg.author.id == self.bot.user.id and msg.created_at > cutoff:
                print(f"[sticky] skipping #{channel.name} — other instance already posted {msg.id}")
                self._sticky_ids[channel.id] = msg.id
                _save_ids(self._sticky_ids)
                return

        print(f"[sticky] posting in #{channel.name} ({channel.id})")
        new_sticky = await channel.send(text)
        self._sticky_ids[channel.id] = new_sticky.id
        _save_ids(self._sticky_ids)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.channel.id not in STICKIES:
            return
        if message.author.id == self.bot.user.id:
            return
        await self._bump_sticky(message.channel)

    @commands.Cog.listener()
    async def on_interaction(self, interaction: discord.Interaction):
        if interaction.channel_id not in STICKIES:
            return
        if interaction.type != discord.InteractionType.application_command:
            return
        # /verify sends an ephemeral reply — no need to re-post the sticky
        if hasattr(interaction, "command") and interaction.command and interaction.command.name == "verify":
            return
        await asyncio.sleep(1)
        channel = self.bot.get_channel(interaction.channel_id)
        if channel:
            await self._bump_sticky(channel)


async def setup(bot: commands.Bot):
    await bot.add_cog(Sticky(bot))
