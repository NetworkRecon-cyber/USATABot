"""
utils/embeds.py — Discord embed builders for Advanced Technologies and Applications clearance cards
"""

import discord
from datetime import datetime
from utils.tiers import get_tier, tier_label, status_emoji, echelon_index, load_tiers

ATA_ICON = "https://i.imgur.com/tMKty7ph.jpg"  # Replace with your hosted Advanced Technologies and Applications seal URL
ATA_FOOTER = "Advanced Technologies and Applications  •  Personnel Security Registry"


def clearance_card(row, requester: discord.Member | None = None) -> discord.Embed:
    """Full clearance card embed for a personnel record."""
    tier = get_tier(row["echelon"])
    status = row["status"]
    semoji = status_emoji(status)

    color = tier["color"] if tier else 0x888888
    if status == "REVOKED":
        color = 0xFF0000
    elif status == "SUSPENDED":
        color = 0xFFAA00

    label = tier["label"] if tier else "Unknown"
    is_director = row["echelon"] == "10.0.0"

    embed = discord.Embed(
        title=f"{'👑 ' if is_director else ''}Advanced Technologies and Applications Security Clearance — {row['username']}  |  {row['discord_id']}",
        color=color,
    )
    embed.set_thumbnail(url=ATA_ICON)

    embed.add_field(name="Echelon", value=f"`{row['echelon']}` — {label}", inline=False)
    embed.add_field(name="Status", value=f"{semoji} **{status}**", inline=True)

    granted_ts = row["granted_at"][:10] if row["granted_at"] else "Unknown"
    updated_ts = row["updated_at"][:10] if row["updated_at"] else "Unknown"
    embed.add_field(name="Issued", value=granted_ts, inline=True)
    embed.add_field(name="Last Updated", value=updated_ts, inline=True)

    if tier:
        comps = "  ".join(f"`{c}`" for c in tier["compartments"])
        embed.add_field(name="Compartments", value=comps or "None", inline=False)
        embed.add_field(name="Review Cycle", value=tier["review"], inline=True)
        embed.add_field(name="Polygraph", value=tier["poly"], inline=True)

    if row["notes"]:
        embed.add_field(name="Notes", value=row["notes"], inline=False)

    # Progress bar (echelon position out of total)
    total = len(load_tiers())
    idx = echelon_index(row["echelon"]) + 1
    filled = round((idx / total) * 12)
    bar = "█" * filled + "░" * (12 - filled)
    embed.add_field(name="Clearance Level", value=f"`{bar}` {idx}/{total}", inline=False)

    embed.set_footer(text=ATA_FOOTER)
    return embed


def tier_info_embed(version: str) -> discord.Embed:
    """Info card for a specific echelon tier."""
    tier = get_tier(version)
    if not tier:
        return discord.Embed(title="Unknown Echelon", description=f"No tier found for `{version}`.", color=0xFF0000)

    embed = discord.Embed(
        title=f"Echelon {tier['v']} — {tier['label']}",
        description=tier["desc"],
        color=tier["color"],
    )
    embed.set_thumbnail(url=ATA_ICON)
    embed.add_field(name="Authorized Zones", value="\n".join(f"• {z}" for z in tier["zones"]), inline=False)
    embed.add_field(name="Compartments", value="  ".join(f"`{c}`" for c in tier["compartments"]) or "None", inline=False)
    embed.add_field(name="Review Cycle", value=tier["review"], inline=True)
    embed.add_field(name="Polygraph", value=tier["poly"], inline=True)
    embed.add_field(name="Adjudication", value=tier["adj"], inline=False)
    embed.set_footer(text=f"ATA-SEC-REG-{version.replace('.', '-')}  •  {ATA_FOOTER}")
    return embed


def registry_embed(rows: list, page: int, total_pages: int) -> discord.Embed:
    """Paginated personnel registry listing."""
    embed = discord.Embed(
        title="Advanced Technologies and Applications Personnel Security Registry",
        color=0x1a3a6b,
    )
    embed.set_thumbnail(url=ATA_ICON)

    if not rows:
        embed.description = "*No personnel records found.*"
    else:
        lines = []
        for r in rows:
            semoji = status_emoji(r["status"])
            lines.append(f"{semoji} **{r['username']}** — `{r['echelon']}` {tier_label(r['echelon'])}")
        embed.description = "\n".join(lines)

    embed.set_footer(text=f"Page {page}/{total_pages}  •  {ATA_FOOTER}")
    return embed


def audit_embed(rows: list, target_name: str | None = None) -> discord.Embed:
    """Audit log embed."""
    title = f"Audit Log — {target_name}" if target_name else "Advanced Technologies and Applications Audit Log (Recent)"
    embed = discord.Embed(title=title, color=0x2c2c2c)

    if not rows:
        embed.description = "*No audit entries found.*"
    else:
        lines = []
        for r in rows:
            ts = r["timestamp"][:10]
            action = r["action"]
            if r["old_echelon"] and r["new_echelon"]:
                detail = f"`{r['old_echelon']}` → `{r['new_echelon']}`"
            elif r["new_echelon"]:
                detail = f"→ `{r['new_echelon']}`"
            elif r["old_echelon"]:
                detail = f"from `{r['old_echelon']}`"
            else:
                detail = ""
            reason = f" *(reason: {r['reason']})*" if r["reason"] else ""
            lines.append(f"`{ts}` **{action}** {detail}{reason}")
        embed.description = "\n".join(lines)

    embed.set_footer(text=ATA_FOOTER)
    return embed


def error_embed(message: str) -> discord.Embed:
    return discord.Embed(title="⚠️ Error", description=message, color=0xFF3333)


def success_embed(message: str) -> discord.Embed:
    return discord.Embed(title="✅ Success", description=message, color=0x33CC66)
