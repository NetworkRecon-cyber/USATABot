"""
cogs/clearance.py — Advanced Technologies and Applications clearance slash commands

Commands:
  /clearance whoami           — your own clearance card
  /clearance check [user]     — check another user's clearance
  /clearance tier [echelon]   — info on a specific echelon
  /clearance grant [user] [echelon] [reason]  — grant/upgrade clearance
  /clearance revoke [user] [reason]           — revoke clearance
  /clearance suspend [user] [reason]          — suspend clearance
  /clearance reinstate [user]                 — reinstate suspended user
  /clearance enroll [user]    — register a new user at 1.0.0
  /clearance list [page]      — paginated personnel registry
  /clearance audit [user]     — view audit log
  /clearance tiers            — list all echelons
"""

import discord
from discord import app_commands
from discord.ext import commands

import db.database as db
from utils.tiers import (
    is_valid_echelon, compare_echelons, all_echelons,
    get_tier, load_tiers, tier_label
)
from utils.embeds import (
    clearance_card, tier_info_embed, registry_embed,
    audit_embed, error_embed, success_embed
)

# ── Config ─────────────────────────────────────────────────────────────────
# Echelon required to use grant/revoke/admin commands
ADMIN_MIN_ECHELON = "9.0.0"

# Discord role name(s) that can use admin commands (OR logic with echelon check)
ADMIN_ROLES = {"Executive Director", "ATA Administrator"}

PAGE_SIZE = 15


def is_admin(member: discord.Member, actor_row) -> bool:
    """True if member has an admin role OR echelon >= ADMIN_MIN_ECHELON."""
    has_role = any(r.name in ADMIN_ROLES for r in member.roles)
    has_echelon = (
        actor_row is not None
        and actor_row["status"] == "ACTIVE"
        and compare_echelons(actor_row["echelon"], ADMIN_MIN_ECHELON) >= 0
    )
    return has_role or has_echelon


# ── Cog ────────────────────────────────────────────────────────────────────

class ClearanceCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    clearance = app_commands.Group(name="clearance", description="Advanced Technologies and Applications Security Clearance Registry")

    # ── /clearance whoami ──────────────────────────────────────────────────
    @clearance.command(name="whoami", description="Display your Advanced Technologies and Applications security clearance card.")
    async def whoami(self, interaction: discord.Interaction):
        row = db.get_personnel(interaction.user.id)
        if not row:
            await interaction.response.send_message(
                embed=error_embed("You are not enrolled in the Advanced Technologies and Applications clearance registry. Ask an administrator to enroll you."),
                ephemeral=True,
            )
            return
        await interaction.response.send_message(embed=clearance_card(row), ephemeral=True)

    # ── /clearance check ──────────────────────────────────────────────────
    @clearance.command(name="check", description="Check another user's Advanced Technologies and Applications clearance.")
    @app_commands.describe(user="The user to check")
    async def check(self, interaction: discord.Interaction, user: discord.Member):
        actor_row = db.get_personnel(interaction.user.id)
        if not actor_row or actor_row["status"] != "ACTIVE":
            await interaction.response.send_message(
                embed=error_embed("You must be an active Advanced Technologies and Applications personnel member to query the registry."),
                ephemeral=True,
            )
            return
        row = db.get_personnel(user.id)
        if not row:
            await interaction.response.send_message(
                embed=error_embed(f"{user.display_name} is not enrolled in the Advanced Technologies and Applications clearance registry."),
                ephemeral=True,
            )
            return
        await interaction.response.send_message(embed=clearance_card(row))

    # ── /clearance tier ───────────────────────────────────────────────────
    @clearance.command(name="tier", description="Get information about a specific Advanced Technologies and Applications echelon tier.")
    @app_commands.describe(echelon="Echelon version string, e.g. 4.3.0")
    async def tier(self, interaction: discord.Interaction, echelon: str):
        if not is_valid_echelon(echelon):
            choices = ", ".join(f"`{v}`" for v in all_echelons()[:8]) + " ..."
            await interaction.response.send_message(
                embed=error_embed(f"Unknown echelon `{echelon}`. Valid echelons start with: {choices}"),
                ephemeral=True,
            )
            return
        await interaction.response.send_message(embed=tier_info_embed(echelon))

    # ── /clearance tiers ──────────────────────────────────────────────────
    @clearance.command(name="tiers", description="List all Advanced Technologies and Applications echelon tiers.")
    async def tiers(self, interaction: discord.Interaction):
        tiers = load_tiers()
        lines = [f"`{t['v']}` — {t['label']}" for t in tiers]
        # Split into chunks of 25
        chunks = [lines[i:i+25] for i in range(0, len(lines), 25)]
        embeds = []
        for i, chunk in enumerate(chunks):
            e = discord.Embed(
                title=f"Advanced Technologies and Applications Echelon Registry — All Tiers (Page {i+1}/{len(chunks)})",
                description="\n".join(chunk),
                color=0x1a3a6b,
            )
            e.set_footer(text=f"{len(tiers)} total echelons  •  Advanced Technologies and Applications")
            embeds.append(e)
        await interaction.response.send_message(embeds=embeds[:5])  # Discord max 5 embeds

    # ── /clearance enroll ─────────────────────────────────────────────────
    @clearance.command(name="enroll", description="[ADMIN] Enroll a user in the Advanced Technologies and Applications registry at echelon 1.0.0.")
    @app_commands.describe(user="The user to enroll")
    async def enroll(self, interaction: discord.Interaction, user: discord.Member):
        actor_row = db.get_personnel(interaction.user.id)
        if not is_admin(interaction.user, actor_row):
            await interaction.response.send_message(
                embed=error_embed("Insufficient clearance to enroll personnel."), ephemeral=True
            )
            return
        existing = db.get_personnel(user.id)
        if existing:
            await interaction.response.send_message(
                embed=error_embed(f"{user.display_name} is already enrolled at echelon `{existing['echelon']}`."),
                ephemeral=True,
            )
            return
        row = db.enroll_personnel(user.id, user.display_name, interaction.user.id)
        await interaction.response.send_message(
            embed=success_embed(f"{user.mention} enrolled in the Advanced Technologies and Applications registry at echelon `1.0.0 — General Access`."),
        )

    # ── /clearance grant ──────────────────────────────────────────────────
    @clearance.command(name="grant", description="[ADMIN] Grant or upgrade a user's Advanced Technologies and Applications clearance echelon.")
    @app_commands.describe(
        user="The user to update",
        echelon="Target echelon, e.g. 4.3.0",
        reason="Optional reason for the record"
    )
    async def grant(self, interaction: discord.Interaction, user: discord.Member, echelon: str, reason: str = None):
        actor_row = db.get_personnel(interaction.user.id)
        if not is_admin(interaction.user, actor_row):
            await interaction.response.send_message(
                embed=error_embed("Insufficient clearance to grant echelons."), ephemeral=True
            )
            return
        if not is_valid_echelon(echelon):
            await interaction.response.send_message(
                embed=error_embed(f"Unknown echelon `{echelon}`. Use `/clearance tiers` to see valid options."),
                ephemeral=True,
            )
            return
        target = db.get_personnel(user.id)
        if not target:
            await interaction.response.send_message(
                embed=error_embed(f"{user.display_name} is not enrolled. Use `/clearance enroll` first."),
                ephemeral=True,
            )
            return

        # Prevent granting higher than actor's own echelon (unless bot owner override)
        if actor_row and compare_echelons(echelon, actor_row["echelon"]) > 0:
            await interaction.response.send_message(
                embed=error_embed(f"You cannot grant an echelon (`{echelon}`) higher than your own (`{actor_row['echelon']}`)."),
                ephemeral=True,
            )
            return

        old = target["echelon"]
        db.set_echelon(user.id, echelon, interaction.user.id, reason)
        updated = db.get_personnel(user.id)
        direction = "upgraded" if compare_echelons(echelon, old) > 0 else "adjusted"
        msg = f"{user.mention} clearance {direction}: `{old}` → `{echelon}` ({tier_label(echelon)})"
        if reason:
            msg += f"\n*Reason: {reason}*"
        await interaction.response.send_message(
            embed=success_embed(msg),
        )

    # ── /clearance revoke ─────────────────────────────────────────────────
    @clearance.command(name="revoke", description="[ADMIN] Permanently revoke a user's Advanced Technologies and Applications clearance.")
    @app_commands.describe(user="The user to revoke", reason="Reason for revocation")
    async def revoke(self, interaction: discord.Interaction, user: discord.Member, reason: str = None):
        actor_row = db.get_personnel(interaction.user.id)
        if not is_admin(interaction.user, actor_row):
            await interaction.response.send_message(
                embed=error_embed("Insufficient clearance to revoke echelons."), ephemeral=True
            )
            return
        target = db.get_personnel(user.id)
        if not target:
            await interaction.response.send_message(
                embed=error_embed(f"{user.display_name} is not enrolled."), ephemeral=True
            )
            return
        db.revoke_clearance(user.id, interaction.user.id, reason)
        msg = f"{user.mention} clearance has been **revoked** (was `{target['echelon']}`)."
        if reason:
            msg += f"\n*Reason: {reason}*"
        await interaction.response.send_message(embed=success_embed(msg))

    # ── /clearance suspend ────────────────────────────────────────────────
    @clearance.command(name="suspend", description="[ADMIN] Temporarily suspend a user's Advanced Technologies and Applications clearance.")
    @app_commands.describe(user="The user to suspend", reason="Reason for suspension")
    async def suspend(self, interaction: discord.Interaction, user: discord.Member, reason: str = None):
        actor_row = db.get_personnel(interaction.user.id)
        if not is_admin(interaction.user, actor_row):
            await interaction.response.send_message(
                embed=error_embed("Insufficient clearance to suspend personnel."), ephemeral=True
            )
            return
        target = db.get_personnel(user.id)
        if not target:
            await interaction.response.send_message(
                embed=error_embed(f"{user.display_name} is not enrolled."), ephemeral=True
            )
            return
        db.set_status(user.id, "SUSPENDED", interaction.user.id, reason)
        msg = f"{user.mention} clearance has been **suspended**."
        if reason:
            msg += f"\n*Reason: {reason}*"
        await interaction.response.send_message(embed=success_embed(msg))

    # ── /clearance reinstate ──────────────────────────────────────────────
    @clearance.command(name="reinstate", description="[ADMIN] Reinstate a suspended user's Advanced Technologies and Applications clearance.")
    @app_commands.describe(user="The user to reinstate")
    async def reinstate(self, interaction: discord.Interaction, user: discord.Member):
        actor_row = db.get_personnel(interaction.user.id)
        if not is_admin(interaction.user, actor_row):
            await interaction.response.send_message(
                embed=error_embed("Insufficient clearance to reinstate personnel."), ephemeral=True
            )
            return
        target = db.get_personnel(user.id)
        if not target:
            await interaction.response.send_message(
                embed=error_embed(f"{user.display_name} is not enrolled."), ephemeral=True
            )
            return
        db.set_status(user.id, "ACTIVE", interaction.user.id)
        await interaction.response.send_message(
            embed=success_embed(f"{user.mention} clearance has been **reinstated** at echelon `{target['echelon']}`.")
        )

    # ── /clearance list ───────────────────────────────────────────────────
    @clearance.command(name="list", description="[ADMIN] View the full Advanced Technologies and Applications personnel registry.")
    @app_commands.describe(page="Page number (default 1)")
    async def list_cmd(self, interaction: discord.Interaction, page: int = 1):
        actor_row = db.get_personnel(interaction.user.id)
        if not is_admin(interaction.user, actor_row):
            await interaction.response.send_message(
                embed=error_embed("Insufficient clearance to view the full registry."), ephemeral=True
            )
            return
        offset = (page - 1) * PAGE_SIZE
        rows = db.list_personnel(limit=PAGE_SIZE, offset=offset)

        # Count total
        import sqlite3
        conn = sqlite3.connect("db/ata.db")
        total = conn.execute("SELECT COUNT(*) FROM personnel").fetchone()[0]
        conn.close()

        import math
        total_pages = max(1, math.ceil(total / PAGE_SIZE))
        await interaction.response.send_message(
            embed=registry_embed(rows, page, total_pages), ephemeral=True
        )

    # ── /clearance audit ──────────────────────────────────────────────────
    @clearance.command(name="audit", description="[ADMIN] View audit log entries.")
    @app_commands.describe(user="Filter by specific user (optional)")
    async def audit(self, interaction: discord.Interaction, user: discord.Member = None):
        actor_row = db.get_personnel(interaction.user.id)
        if not is_admin(interaction.user, actor_row):
            await interaction.response.send_message(
                embed=error_embed("Insufficient clearance to view the audit log."), ephemeral=True
            )
            return
        rows = db.get_audit_log(target_id=user.id if user else None, limit=15)
        name = user.display_name if user else None
        await interaction.response.send_message(embed=audit_embed(rows, name), ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(ClearanceCog(bot))
