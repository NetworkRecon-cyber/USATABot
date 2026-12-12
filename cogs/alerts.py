"""
cogs/alerts.py — OPCON and BIOSEC alert system

Commands:
  /alert opcon <level> [message]    — set OPCON level 1-5
  /alert biosec <level> [message]   — set BIOSEC level 1-5
  /alert status                     — show current standing levels
  /alert channel add [min_clearance] [types]  — register this channel
  /alert channel remove             — unregister this channel
  /alert log                        — recent alert history
"""

import discord
from discord import app_commands
from discord.ext import commands, tasks
import json
from pathlib import Path

import db.database as db
from utils.alert_embeds import opcon_embed, biosec_embed, alertstatus_embed, OPCON_DATA, BIOSEC_DATA

ADMIN_ROLES = {"Executive Director", "ATA Administrator"}
BIOSEC_MIN_ECHELON_MAJOR = 3
QUEUE_PATH = Path(__file__).parent.parent / "db" / "alert_queue.json"


def is_admin(member: discord.Member, actor_row) -> bool:
    has_role = any(r.name in ADMIN_ROLES for r in member.roles)
    has_echelon = (
        actor_row is not None
        and actor_row["status"] == "ACTIVE"
        and int(actor_row["echelon"].split(".")[0]) >= 9
    )
    return has_role or has_echelon


def read_queue() -> list:
    try:
        if QUEUE_PATH.exists():
            data = json.loads(QUEUE_PATH.read_text())
            QUEUE_PATH.write_text("[]")  # clear after reading
            return data if isinstance(data, list) else []
    except Exception:
        pass
    return []


class AlertsCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._pending: list[dict] = []
        self.broadcast_loop.start()

    def cog_unload(self):
        self.broadcast_loop.cancel()

    # ── Background broadcast ───────────────────────────────────────────────
    @tasks.loop(seconds=3)
    async def broadcast_loop(self):
        # Pull from terminal queue file
        for item in read_queue():
            self._pending.append(item)

        if not self._pending:
            return
        while self._pending:
            item = self._pending.pop(0)
            await self._broadcast(item["type"], item["level"], item["message"],
                                  item["issued_by"], item.get("old_level"))

    @broadcast_loop.before_loop
    async def before_broadcast(self):
        await self.bot.wait_until_ready()

    async def _broadcast(self, alert_type: str, level: int, message: str,
                         issued_by: str, old_level: int = None):
        channels = db.get_alert_channels()
        for ch_row in channels:
            types = [t.strip() for t in ch_row["alert_types"].split(",")]
            if alert_type not in types:
                continue
            channel = self.bot.get_channel(int(ch_row["channel_id"]))
            if not channel:
                continue
            try:
                if alert_type == "OPCON":
                    embed = opcon_embed(level, message, issued_by, old_level)
                else:
                    embed = biosec_embed(level, message, issued_by, old_level)
                await channel.send(embed=embed)
            except Exception as e:
                print(f"[ALERTS] Failed to send to {ch_row['channel_id']}: {e}")

    def queue_alert(self, alert_type, level, message, issued_by, old_level=None):
        self._pending.append({
            "type": alert_type, "level": level, "message": message,
            "issued_by": issued_by, "old_level": old_level
        })

    # ── Slash commands ─────────────────────────────────────────────────────
    alert = app_commands.Group(name="alert", description="Advanced Technologies and Applications Integrated Alert System")
    alert_channel = app_commands.Group(name="channel", description="Manage alert channels", parent=alert)

    # /alert opcon
    @alert.command(name="opcon", description="[ADMIN] Set the Advanced Technologies and Applications OPCON level (1-5).")
    @app_commands.describe(level="OPCON level: 1=Critical 2=High 3=Elevated 4=Guarded 5=Normal", message="Optional situation report")
    async def opcon(self, interaction: discord.Interaction, level: int, message: str = None):
        actor_row = db.get_personnel(interaction.user.id)
        if not is_admin(interaction.user, actor_row):
            await interaction.response.send_message(
                embed=discord.Embed(title="⚠️ Error", description="Insufficient clearance to issue OPCON alerts.", color=0xFF3333),
                ephemeral=True
            ); return
        if level not in range(1, 6):
            await interaction.response.send_message(
                embed=discord.Embed(title="⚠️ Error", description="OPCON level must be between 1 and 5.", color=0xFF3333),
                ephemeral=True
            ); return

        old_row = db.get_alert_status("OPCON")
        old_level = old_row["level"] if old_row else 5
        db.set_alert("OPCON", level, message, interaction.user.display_name)
        self.queue_alert("OPCON", level, message, interaction.user.display_name, old_level)

        embed = opcon_embed(level, message, interaction.user.display_name, old_level)
        await interaction.response.send_message(
            content="Alert issued and broadcasting to registered channels.",
            embed=embed
        )

    # /alert biosec
    @alert.command(name="biosec", description="[ADMIN] Set the Advanced Technologies and Applications BIOSEC level (1-5).")
    @app_commands.describe(level="BIOSEC level: 1=Breach 2=Detected 3=Suspected 4=Elevated 5=Clear", message="Optional situation report")
    async def biosec(self, interaction: discord.Interaction, level: int, message: str = None):
        actor_row = db.get_personnel(interaction.user.id)
        if not is_admin(interaction.user, actor_row):
            await interaction.response.send_message(
                embed=discord.Embed(title="⚠️ Error", description="Insufficient clearance to issue BIOSEC alerts.", color=0xFF3333),
                ephemeral=True
            ); return
        if level not in range(1, 6):
            await interaction.response.send_message(
                embed=discord.Embed(title="⚠️ Error", description="BIOSEC level must be between 1 and 5.", color=0xFF3333),
                ephemeral=True
            ); return

        old_row = db.get_alert_status("BIOSEC")
        old_level = old_row["level"] if old_row else 5
        db.set_alert("BIOSEC", level, message, interaction.user.display_name)
        self.queue_alert("BIOSEC", level, message, interaction.user.display_name, old_level)

        embed = biosec_embed(level, message, interaction.user.display_name, old_level)
        await interaction.response.send_message(
            content="Alert issued and broadcasting to registered channels.",
            embed=embed
        )

    # /alert status
    @alert.command(name="status", description="Show current OPCON and BIOSEC standing levels.")
    async def status(self, interaction: discord.Interaction):
        opcon_row  = db.get_alert_status("OPCON")
        biosec_row = db.get_alert_status("BIOSEC")
        await interaction.response.send_message(embed=alertstatus_embed(opcon_row, biosec_row))

    # /alert log
    @alert.command(name="log", description="[ADMIN] View recent alert history.")
    async def log(self, interaction: discord.Interaction):
        actor_row = db.get_personnel(interaction.user.id)
        if not is_admin(interaction.user, actor_row):
            await interaction.response.send_message(
                embed=discord.Embed(title="⚠️ Error", description="Insufficient clearance.", color=0xFF3333),
                ephemeral=True
            ); return

        rows = db.get_alert_log(limit=15)
        embed = discord.Embed(title="Advanced Technologies and Applications Alert Log — Recent 15", color=0x1a3a6b)
        if not rows:
            embed.description = "*No alerts issued yet.*"
        else:
            lines = []
            for r in rows:
                ts  = r["timestamp"][:16].replace("T", " ")
                typ = r["type"]
                lvl = r["level"]
                by  = r["issued_by"]
                msg = f" — {r['message']}" if r["message"] else ""
                lines.append(f"`{ts}` **{typ}-{lvl}** by {by}{msg}")
            embed.description = "\n".join(lines)
        embed.set_footer(text="Advanced Technologies and Applications  •  Alert Log")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # /alert channel add
    @alert_channel.command(name="add", description="[ADMIN] Register this channel to receive Advanced Technologies and Applications alerts.")
    @app_commands.describe(
        min_clearance="Minimum clearance major version required (1-10, default 1)",
        types="Alert types to receive: OPCON, BIOSEC, or OPCON,BIOSEC (default all)"
    )
    async def channel_add(self, interaction: discord.Interaction,
                          min_clearance: int = 1, types: str = "OPCON,BIOSEC"):
        actor_row = db.get_personnel(interaction.user.id)
        if not is_admin(interaction.user, actor_row):
            await interaction.response.send_message(
                embed=discord.Embed(title="⚠️ Error", description="Insufficient clearance.", color=0xFF3333),
                ephemeral=True
            ); return

        valid_types = [t.strip().upper() for t in types.split(",") if t.strip().upper() in ("OPCON", "BIOSEC")]
        if not valid_types:
            await interaction.response.send_message(
                embed=discord.Embed(title="⚠️ Error", description="Types must be OPCON, BIOSEC, or OPCON,BIOSEC.", color=0xFF3333),
                ephemeral=True
            ); return

        db.add_alert_channel(
            str(interaction.channel_id),
            str(interaction.guild_id),
            min_level=max(1, min(10, min_clearance)),
            alert_types=",".join(valid_types)
        )

        embed = discord.Embed(
            title="✅ Alert Channel Registered",
            description=f"{interaction.channel.mention} will now receive **{', '.join(valid_types)}** alerts.",
            color=0x33CC66
        )
        embed.add_field(name="Min. Clearance", value=f"`{min_clearance}.x.x`", inline=True)
        embed.add_field(name="Alert Types", value=", ".join(valid_types), inline=True)
        await interaction.response.send_message(embed=embed)

    # /alert channel remove
    @alert_channel.command(name="remove", description="[ADMIN] Unregister this channel from Advanced Technologies and Applications alerts.")
    async def channel_remove(self, interaction: discord.Interaction):
        actor_row = db.get_personnel(interaction.user.id)
        if not is_admin(interaction.user, actor_row):
            await interaction.response.send_message(
                embed=discord.Embed(title="⚠️ Error", description="Insufficient clearance.", color=0xFF3333),
                ephemeral=True
            ); return

        db.remove_alert_channel(str(interaction.channel_id))
        await interaction.response.send_message(
            embed=discord.Embed(
                title="✅ Channel Removed",
                description=f"{interaction.channel.mention} will no longer receive Advanced Technologies and Applications alerts.",
                color=0x33CC66
            )
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(AlertsCog(bot))
