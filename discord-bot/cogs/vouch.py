import os
import discord
from discord import app_commands
from discord.ext import commands

IS_LOCAL = os.getenv("NODE_ENV") != "production"

THUMBNAIL_URL = "https://cdn.discordapp.com/attachments/1512503313034383531/1514803170742767787/Untitled2363_20260608204750.png?ex=6a2cb1e3&is=6a2b6063&hm=7cce9c955ac0e3589b1a87ff3c3523484c7b2b852c451a84658294eb05b4d4c4&"
BANNER_URL    = "https://cdn.discordapp.com/attachments/1512503313034383531/1514803120956244119/Untitled12_20260609134318.png?ex=6a2cb1d7&is=6a2b6057&hm=1817904b94c4d365c41a77cd7800e345a7f1cab1b7c902e76a2a7eec77437996&"

VOUCH_MIN_ROLE_ID = 1515159998043259003


def is_allowed(interaction: discord.Interaction) -> bool:
    if not isinstance(interaction.user, discord.Member):
        return False
    min_role = interaction.guild.get_role(VOUCH_MIN_ROLE_ID)
    if min_role is None:
        return False
    return interaction.user.top_role.position >= min_role.position


class Vouch(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="vouch", description="ready to vouch for your items?")
    @app_commands.describe(
        customer="@ yourself!",
        items="what did you purchase?",
        rating="rate the service out of 10",
        total_price="what was the total price of your order?",
        image="provide an image!",
    )
    @app_commands.choices(rating=[
        app_commands.Choice(name="1",  value=1),
        app_commands.Choice(name="2",  value=2),
        app_commands.Choice(name="3",  value=3),
        app_commands.Choice(name="4",  value=4),
        app_commands.Choice(name="5",  value=5),
        app_commands.Choice(name="6",  value=6),
        app_commands.Choice(name="7",  value=7),
        app_commands.Choice(name="8",  value=8),
        app_commands.Choice(name="9",  value=9),
        app_commands.Choice(name="10", value=10),
    ])
    async def vouch(
        self,
        interaction: discord.Interaction,
        customer: str,
        items: str,
        rating: int,
        total_price: str,
        image: discord.Attachment,
    ):
        if IS_LOCAL:
            return
        await interaction.response.defer(ephemeral=True)

        if not is_allowed(interaction):
            await interaction.followup.send("you don't have permission to use this.", ephemeral=True)
            return

        description = (
            "⠀ ⠀ ⠀ ⠀ ⠀<:credstoawh:1513945288673591296> <:credstoawh:1513945345132859464>"
            " <a:1whitesparkles:1504268129533165720>  vouch ੭﹕﹒\n\n"
            "⠀ ⠀   ⠀  ⠀ ︶ ⏝ ︶ <:credstonap:1513943860915605766>  ︶ ⏝ ︶\n\n"
            f"⠀ ⠀   ⠀  ⠀ ╰ *customer* : {customer}\n"
            f"⠀ ⠀   ⠀  ⠀ ╰ *items* : {items}\n"
            f"⠀ ⠀   ⠀  ⠀ ╰ *rating* : {rating}/10\n"
            f"⠀ ⠀   ⠀  ⠀ ╰ *total price* : {total_price}\n"
            f"⠀ ⠀   ⠀  ⠀ ╰ *image* : [view]({image.url})"
        )

        embed = discord.Embed(description=description, color=0xFBEEF5)
        embed.set_thumbnail(url=THUMBNAIL_URL)
        embed.set_image(url=image.url)

        await interaction.channel.send(embed=embed)
        await interaction.followup.send("vouch posted !", ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Vouch(bot))
