import discord
from discord.ext import commands

# channel_id -> sticky text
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
}


class Sticky(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # channel_id -> last sticky message id
        self._sticky_ids: dict[int, int] = {}

    @commands.Cog.listener()
    async def on_ready(self):
        # Post stickies on startup so they're always present
        for channel_id, text in STICKIES.items():
            channel = self.bot.get_channel(channel_id)
            if channel is None:
                continue
            msg = await channel.send(text)
            self._sticky_ids[channel_id] = msg.id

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
        # Wait briefly so the command response appears before the sticky
        import asyncio
        await asyncio.sleep(1)
        channel = self.bot.get_channel(interaction.channel_id)
        if channel:
            await self._bump_sticky(channel)


async def setup(bot: commands.Bot):
    await bot.add_cog(Sticky(bot))
