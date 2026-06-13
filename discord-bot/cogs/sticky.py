import discord
from discord.ext import commands

STICKY_CHANNEL_ID = 1504427658682044427

STICKY_TEXT = (
    "# ♡・νσυchιng <:credstoawh:1513945288673591296> <:credstoawh:1513945345132859464>\n\n"
    "<a:1whitesparkles:1504268129533165720>  <a:pinkpointingarrow:1499458586760314881>  do /vouch and use my bot !\n\n"
    "<a:1whitesparkles:1504268129533165720> <a:pinkpointingarrow:1499458586760314881>  fill out **ALL options** or ban.\n\n"
    "<a:1whitesparkles:1504268129533165720> <a:pinkpointingarrow:1499458586760314881>  if you ordered just an asset w no upload cred /pawcha to avoid getting dmca + ban"
)


class Sticky(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._sticky_message_id: int | None = None

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        # Only watch the sticky channel, ignore the bot's own messages
        if message.channel.id != STICKY_CHANNEL_ID:
            return
        if message.author.id == self.bot.user.id:
            return

        channel = message.channel

        # Delete the previous sticky if we have one
        if self._sticky_message_id:
            try:
                old = await channel.fetch_message(self._sticky_message_id)
                await old.delete()
            except (discord.NotFound, discord.Forbidden):
                pass
            self._sticky_message_id = None

        # Send the new sticky
        new_sticky = await channel.send(STICKY_TEXT)
        self._sticky_message_id = new_sticky.id


async def setup(bot: commands.Bot):
    await bot.add_cog(Sticky(bot))
