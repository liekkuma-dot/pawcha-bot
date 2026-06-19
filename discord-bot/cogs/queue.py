import asyncio
import json
import os
import discord
from discord import app_commands
from discord.ext import commands

# When running locally alongside the published production bot, let production
# own all queue logic (command, buttons, data file, auto-ban).
IS_LOCAL = os.getenv("BOT_ENV") != "production"

# ── CONFIG ────────────────────────────────────────────────────────────────────
# Paste your image URLs here
THUMBNAIL_URL = "https://cdn.discordapp.com/attachments/1512503313034383531/1514803170742767787/Untitled2363_20260608204750.png?ex=6a2cb1e3&is=6a2b6063&hm=7cce9c955ac0e3589b1a87ff3c3523484c7b2b852c451a84658294eb05b4d4c4&"
BANNER_URL    = "https://cdn.discordapp.com/attachments/1512503313034383531/1514803120956244119/Untitled12_20260609134318.png?ex=6a2cb1d7&is=6a2b6057&hm=1817904b94c4d365c41a77cd7800e345a7f1cab1b7c902e76a2a7eec77437996&"

# The channel where queue embeds are posted (set to None to post in the command channel)
QUEUE_CHANNEL_ID = None  # e.g. 1234567890

# ── DATA STORE ────────────────────────────────────────────────────────────────
DATA_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "commissions.json")


def load_data() -> dict:
    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_data(data: dict):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


# ── EMBED BUILDER ─────────────────────────────────────────────────────────────
def build_embed(
    customer: discord.Member | None,
    order_channel_display: str,
    purchased: str,
    payment: str,
    fastpass: bool,
    status: str,
) -> discord.Embed:
    color = 0xFBEEF5

    embed = discord.Embed(color=color)

    customer_display = customer.mention if customer else "*(unknown)*"

    embed.description = (
        "⠀ ⠀ ⠀ ⠀ ⠀<:credstoawh:1513945288673591296> <:credstoawh:1513945345132859464> <a:1whitesparkles:1504268129533165720>  qυeυe ੭﹕﹒\n"
        "\n"
        "⠀ ⠀   ⠀  ⠀ ︶ ⏝ ︶ <:credstonap:1513943860915605766>  ︶ ⏝ ︶\n"
        "\n"
        f"⠀ ⠀   ⠀  ⠀ ╰ *customer* : {customer_display}\n"
        f"⠀ ⠀   ⠀  ⠀ ╰ *order* : {order_channel_display}\n"
        f"⠀ ⠀   ⠀  ⠀ ╰ *items bought* : {purchased}\n"
        f"⠀ ⠀   ⠀  ⠀ ╰ *payment method* : {payment}\n"
        f"⠀ ⠀   ⠀  ⠀ ╰ *fastpass* : {'yes' if fastpass else 'no'}"
    )

    embed.set_thumbnail(url=THUMBNAIL_URL)
    embed.set_image(url=BANNER_URL)
    embed.set_footer(text=f"status: {status}")
    return embed


# ── STATUS BUTTONS VIEW ───────────────────────────────────────────────────────
class CommissionView(discord.ui.View):
    def __init__(self, status: str = "not started"):
        super().__init__(timeout=None)
        self._apply_status(status)

    def _apply_status(self, status: str):
        """Disable buttons that are no longer reachable from the current status."""
        # pending is always disabled — a new commission starts there automatically
        self.btn_not_started.disabled = True
        if status in ("processing", "finished"):
            self.btn_processing.disabled = True
        if status == "finished":
            self.btn_finished.disabled = True

    ALLOWED_USER_ID = 1464092636137783491
    ALLOWED_ROLE_ID = 1512519209849065524

    async def _update_status(
        self,
        interaction: discord.Interaction,
        new_status: str,
        button: discord.ui.Button,
    ):
        import re

        # ── Defer first — must happen within 3 s of the button click. ──────────
        # If the other bot instance already deferred, InteractionResponded is
        # raised here and we bail out immediately, preventing a double-response.
        try:
            await interaction.response.defer(ephemeral=True)
        except discord.InteractionResponded:
            return

        # ── Permission check ────────────────────────────────────────────────────
        is_allowed_user = interaction.user.id == self.ALLOWED_USER_ID
        is_allowed_role = any(r.id == self.ALLOWED_ROLE_ID for r in interaction.user.roles)
        if not (is_allowed_user or is_allowed_role):
            await interaction.followup.send(
                "sorry, only owners can update the status of this order.",
                ephemeral=True,
            )
            return

        # ── Read all commission data from the embed (no shared file needed). ───
        # This works regardless of which bot instance created the commission or
        # which file it was saved to.
        embeds = interaction.message.embeds
        if not embeds:
            await interaction.followup.send("couldn't find the commission embed.", ephemeral=True)
            return

        desc = embeds[0].description or ""
        footer_text = (embeds[0].footer.text or "") if embeds[0].footer else ""

        # Current status lives in the footer: "status: not started"
        current_status = footer_text.removeprefix("status: ").strip()

        if current_status == new_status:
            await interaction.followup.send(
                f"Status is already **{new_status}**.", ephemeral=True
            )
            return

        # Parse fields out of the embed description
        def _field(label: str) -> str:
            m = re.search(rf"\*{label}\* : (.+)", desc)
            return m.group(1).strip() if m else "*(unknown)*"

        order_channel_display = _field("order")
        purchased             = _field("items bought")
        payment               = _field("payment method")
        fastpass_str          = _field("fastpass")
        fastpass              = fastpass_str == "yes"

        # Resolve customer member from the mention in the embed
        customer: discord.Member | None = None
        m = re.search(r"customer\* : <@(\d+)>", desc)
        if m:
            customer_id = int(m.group(1))
            customer = interaction.guild.get_member(customer_id)
            if customer is None:
                try:
                    customer = await interaction.guild.fetch_member(customer_id)
                except (discord.NotFound, discord.HTTPException):
                    customer = None

        # ── Build updated embed & edit the message ──────────────────────────────
        new_embed = build_embed(
            customer=customer,
            order_channel_display=order_channel_display,
            purchased=purchased,
            payment=payment,
            fastpass=fastpass,
            status=new_status,
        )

        self._apply_status(new_status)

        try:
            await interaction.message.edit(embed=new_embed, view=self)
        except discord.HTTPException:
            pass

        await interaction.followup.send(
            f"Status updated to **{new_status}**.", ephemeral=True
        )

        # ── Also keep commissions.json in sync if this instance has the record ─
        data = load_data()
        key = str(interaction.message.id)
        if key in data:
            data[key]["status"] = new_status
            save_data(data)

        # ── DM the customer ─────────────────────────────────────────────────────
        if customer is not None:
            try:
                status_messages = {
                    "not started": "your order is pending in /pawcha! please be patient and do not rush ♡.",
                    "processing":  "your order is being worked on in /pawcha! make sure to stay in touch to get updates on your order.",
                    "finished":    "your order in /pawcha is completed! check your ticket if you haven't already to see finished product ♡.",
                }
                dm_embed = discord.Embed(
                    description=status_messages.get(new_status, ""),
                    color=0xFBEEF5,
                )
                await customer.send(embed=dm_embed)
            except (discord.Forbidden, discord.HTTPException):
                pass

    @discord.ui.button(label="pending..", style=discord.ButtonStyle.secondary, custom_id="commission:not_started")
    async def btn_not_started(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._update_status(interaction, "not started", button)

    @discord.ui.button(label="handling...", style=discord.ButtonStyle.secondary, custom_id="commission:processing")
    async def btn_processing(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._update_status(interaction, "processing", button)

    @discord.ui.button(label="completed !", style=discord.ButtonStyle.secondary, custom_id="commission:finished")
    async def btn_finished(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._update_status(interaction, "finished", button)


# ── COG ───────────────────────────────────────────────────────────────────────
class Queue(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self):
        # Both local and production register the view so whichever instance
        # has the commission record in its data file can handle the button.
        self.bot.add_view(CommissionView())
        if IS_LOCAL:
            return
        # Only production refreshes existing embeds (avoids double-edit)
        asyncio.ensure_future(self._refresh_existing_embeds())

    async def _refresh_existing_embeds(self):
        await self.bot.wait_until_ready()
        await asyncio.sleep(10)  # Wait 10s after ready before touching old messages
        data = load_data()
        for msg_id, commission in data.items():
            if commission.get("status") == "finished":
                continue
            try:
                guild = self.bot.get_guild(commission["guild_id"])
                if not guild:
                    continue
                channel = guild.get_channel(commission["channel_id"])
                if not channel:
                    continue
                msg = await channel.fetch_message(int(msg_id))
                await msg.edit(view=CommissionView(status=commission.get("status", "not started")))
                await asyncio.sleep(1)  # Avoid rate limits between edits
            except Exception:
                pass

    @app_commands.command(name="queue", description="adds a new comm to the queue")
    @app_commands.describe(
        customer="@ the customer that is ordering",
        order="input order channel",
        purchased="items bought",
        payment="payment method",
        fastpass="did customer purchase fastpass?",
    )
    async def queue(
        self,
        interaction: discord.Interaction,
        customer: discord.Member,
        order: discord.TextChannel,
        purchased: str,
        payment: str,
        fastpass: bool,
    ):
        if IS_LOCAL:
            return
        # Respond FIRST — before any logic — so Discord never times out
        await interaction.response.send_message("adding to queue...", ephemeral=True)

        # Only the bot owner can run this command
        if interaction.user.id != CommissionView.ALLOWED_USER_ID:
            await interaction.edit_original_response(
                content="sorry, only the owner can use this command."
            )
            return

        target_channel = (
            interaction.guild.get_channel(QUEUE_CHANNEL_ID)
            if QUEUE_CHANNEL_ID
            else interaction.channel
        )

        embed = build_embed(
            customer=customer,
            order_channel_display=order.mention,
            purchased=purchased,
            payment=payment,
            fastpass=fastpass,
            status="not started",
        )
        view = CommissionView(status="not started")
        msg = await target_channel.send(embed=embed, view=view)

        # Save to data store
        data = load_data()
        data[str(msg.id)] = {
            "guild_id":         interaction.guild_id,
            "channel_id":       target_channel.id,
            "customer_id":      customer.id,
            "customer_name":    str(customer),
            "order_channel_id": order.id,
            "purchased":        purchased,
            "payment":          payment,
            "fastpass":         fastpass,
            "status":           "not started",
        }
        save_data(data)

        # DM the customer — notify user if it fails
        dm_failed = False
        try:
            dm_embed = discord.Embed(
                description="your order is pending in /pawcha! please be patient and do not rush ♡.",
                color=0xFBEEF5,
            )
            await customer.send(embed=dm_embed)
            print(f"DM sent to {customer} ({customer.id})")
        except (discord.Forbidden, discord.HTTPException):
            dm_failed = True
            print(f"Could not DM {customer} ({customer.id}) — DMs closed or blocked")
        except Exception as e:
            dm_failed = True
            print(f"DM error for {customer} ({customer.id}): {e}")

        reply = f"queue entry created for {customer.mention}!"
        if dm_failed:
            reply += "\n⚠️ couldn't pm customer due to settings."
        await interaction.edit_original_response(content=reply)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        """Auto-ban anyone who leaves while they have an unfinished commission."""
        if IS_LOCAL:
            return
        data = load_data()
        for key, commission in data.items():
            if (
                commission["guild_id"] == member.guild.id
                and commission["customer_id"] == member.id
                and commission["status"] != "finished"
            ):
                try:
                    await member.guild.ban(
                        discord.Object(id=member.id),
                        reason=f"Left server before commission was finished (order: {commission['purchased']})",
                        delete_message_days=0,
                    )
                    # Log to queue channel if set
                    log_ch = (
                        member.guild.get_channel(QUEUE_CHANNEL_ID)
                        or member.guild.system_channel
                    )
                    if log_ch:
                        await log_ch.send(
                            f"🔨 **{member}** (`{member.id}`) was auto-banned for leaving "
                            f"before their commission was finished."
                        )
                except discord.Forbidden:
                    pass
                break


async def setup(bot: commands.Bot):
    await bot.add_cog(Queue(bot))
