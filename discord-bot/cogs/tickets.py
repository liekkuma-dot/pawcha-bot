import discord
from discord import app_commands
from discord.ext import commands

TICKET_PANEL_CHANNEL_ID = 1504427464494022656
TICKET_CATEGORY_ID      = 1504258287347175545

ALLOWED_USER_ID    = 1464092636137783491
TICKET_MIN_ROLE_ID = 1514067642863059025

PANEL_TEXT = "click below to open a ticket!"


def is_staff(member: discord.Member) -> bool:
    if member.id == ALLOWED_USER_ID:
        return True
    guild = member.guild
    min_role = guild.get_role(TICKET_MIN_ROLE_ID)
    if min_role is None:
        return False
    return member.top_role.position >= min_role.position


# ── TICKET TYPE SELECT ────────────────────────────────────────────────────────
class TicketTypeSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label="ugc 𝜗𝜚", value="UGC"),
            discord.SelectOption(label="support 𝜗𝜚", value="Support"),
        ]
        super().__init__(
            placeholder="choose a ticket type...",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="ticket_type_select",
        )

    async def callback(self, interaction: discord.Interaction):
        # Defer immediately so Discord doesn't time out
        await interaction.response.defer(ephemeral=True)

        ticket_type = self.values[0]
        guild = interaction.guild
        member = interaction.user
        category = guild.get_channel(TICKET_CATEGORY_ID)

        # Check if they already have an open ticket
        safe_name = member.name.lower().replace(" ", "-")
        existing = discord.utils.get(
            guild.text_channels,
            name=f"ticket-{safe_name}"
        )
        if existing:
            await interaction.followup.send(
                f"you already have an open ticket: {existing.mention}",
                ephemeral=True,
            )
            return

        # Set permissions: private to the member + any role at/above TICKET_MIN_ROLE_ID
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            member: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True),
        }
        min_role = guild.get_role(TICKET_MIN_ROLE_ID)
        if min_role:
            staff_perms = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
            for role in guild.roles:
                if role.position >= min_role.position:
                    overwrites[role] = staff_perms

        channel = await guild.create_text_channel(
            name=f"ticket-{safe_name}",
            category=category,
            overwrites=overwrites,
            topic=f"{ticket_type} ticket for {member} ({member.id})",
        )

        reason = ticket_type.lower()
        embed = discord.Embed(
            description=(
                f"<:credstonap:1513943860915605766> <a:1whitesparkles:1504268129533165720> <:credstoawh:1513945288673591296> <:credstoawh:1513945345132859464> *ticket created for : {reason}*\n\n"
                "<:div1credstoawh:1513983566453936300> <:div2credstoawh:1513983629850841260> "
                "<:div1credstoawh:1513983566453936300> <:div2credstoawh:1513983629850841260> "
                "<:div1credstoawh:1513983566453936300> <:div2credstoawh:1513983629850841260> "
                "<:div1credstoawh:1513983566453936300> <:div2credstoawh:1513983629850841260> "
                "<:div1credstoawh:1513983566453936300> <:div2credstoawh:1513983629850841260>\n\n"
                "**if ticket was opened for ugc, type .fonts to see our font list!**\n\n"
                "**if ticket was open for support, please by reasonable and provide clear proof of claims**\n\n"
                "-# you may ping the owner/staff once, after that you must be patient and wait for response"
            ),
            color=0xFBEEF5,
        )

        await channel.send(embed=embed, view=CloseTicketView())
        await interaction.followup.send(
            f"ticket created: {channel.mention}", ephemeral=True
        )


class TicketTypeView(discord.ui.View):
    def __init__(self):
        super().__init__()
        self.add_item(TicketTypeSelect())


# ── OPEN TICKET BUTTON ────────────────────────────────────────────────────────
class TicketPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="",
        emoji="🧁",
        style=discord.ButtonStyle.grey,
        custom_id="open_ticket_btn",
    )
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(
            "what type of ticket would you like to open?",
            view=TicketTypeView(),
            ephemeral=True,
        )


# ── CLOSE TICKET BUTTON ───────────────────────────────────────────────────────
class CloseTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="close ticket",
        emoji="🔒",
        style=discord.ButtonStyle.grey,
        custom_id="close_ticket_btn",
    )
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not is_staff(interaction.user):
            # Allow the ticket owner (channel name check) to close too
            safe_name = interaction.user.name.lower().replace(" ", "-")
            if interaction.channel.name != f"ticket-{safe_name}":
                await interaction.response.send_message(
                    "only staff can close tickets.", ephemeral=True
                )
                return

        await interaction.response.send_message("closing ticket...")
        await interaction.channel.delete()


# ── COG ───────────────────────────────────────────────────────────────────────
class Tickets(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        bot.add_view(TicketPanelView())
        bot.add_view(CloseTicketView())

    @app_commands.command(name="ticket-panel", description="Post the ticket panel in the ticket channel.")
    async def ticket_panel(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        if not is_staff(interaction.user):
            await interaction.followup.send("you don't have permission to use this.", ephemeral=True)
            return

        channel = interaction.guild.get_channel(TICKET_PANEL_CHANNEL_ID)
        if channel is None:
            await interaction.followup.send("ticket panel channel not found.", ephemeral=True)
            return

        embed = discord.Embed(description=PANEL_TEXT, color=0xFBEEF5)
        await channel.send(embed=embed, view=TicketPanelView())
        await interaction.followup.send("ticket panel posted!", ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Tickets(bot))
