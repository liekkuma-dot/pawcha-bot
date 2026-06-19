import os
import json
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
# This prevents doubles when both instances are running simultaneously.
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
        # channel_id -> last sticky message id (persisted across restarts)
        self._sticky_ids: dict[int, int] = _load_ids()

    async def _bump_sticky(self, channel: discord.TextChannel):
        text = STICKIES[channel.id]
        old_id = self._sticky_ids.get(channel.id)
        if old_id:
            try:
                old = await channel.fetch_message(old_id)
                await old.delete()
            except (discord.NotFound, discord.Forbidden):
                pass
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
        import asyncio
        await asyncio.sleep(1)
        channel = self.bot.get_channel(interaction.channel_id)
        if channel:
            await self._bump_sticky(channel)


async def setup(bot: commands.Bot):
    await bot.add_cog(Sticky(bot))
