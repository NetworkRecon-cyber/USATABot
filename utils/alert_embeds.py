"""
utils/alert_embeds.py — Discord embed builders for OPCON and BIOSEC alerts
"""

import discord
from datetime import datetime

ATA_FOOTER_OPCON  = "Advanced Technologies and Applications  •  OPCON Status System"
ATA_FOOTER_BIOSEC = "Advanced Technologies and Applications  •  BIOSEC Biological Alert System"

OPCON_DATA = {
    1: {"name": "CRITICAL",  "emoji": "🔴", "color": 0xFF0000, "desc": "Maximum readiness. Active hostile engagement. All personnel to stations immediately."},
    2: {"name": "HIGH",      "emoji": "🟠", "color": 0xFF6600, "desc": "Imminent threat confirmed. Armed response posture. Restrict all non-essential movement."},
    3: {"name": "ELEVATED",  "emoji": "🟡", "color": 0xF5A623, "desc": "Credible threat detected. Increased readiness. Restrict movement across sensitive wings."},
    4: {"name": "GUARDED",   "emoji": "🔵", "color": 0x4A90D9, "desc": "Heightened awareness. Above-normal monitoring active. Exercise caution."},
    5: {"name": "NORMAL",    "emoji": "🟢", "color": 0x4CAF50, "desc": "Routine operations. Standard security posture. All clear."},
}

BIOSEC_DATA = {
    1: {"name": "BREACH",    "emoji": "🔴", "color": 0xFF0000, "desc": "Active containment breach. Biological agent uncontrolled. Evacuate affected zones immediately."},
    2: {"name": "DETECTED",  "emoji": "🟠", "color": 0xE84C1E, "desc": "Confirmed biological agent detected. Quarantine protocols initiated. Non-cleared personnel evacuate."},
    3: {"name": "SUSPECTED", "emoji": "🟡", "color": 0xF5A623, "desc": "Suspected exposure event. Quarantine procedures active. Biotechnology wing restricted."},
    4: {"name": "ELEVATED",  "emoji": "🔵", "color": 0x4A90D9, "desc": "Elevated biological surveillance. Anomalous readings under investigation. Monitor situation."},
    5: {"name": "CLEAR",     "emoji": "🟢", "color": 0x4CAF50, "desc": "All clear. Normal biological operations. No active threats detected."},
}

def _bar(level: int, width: int = 10) -> str:
    filled = width - (level - 1) * 2
    filled = max(2, min(width, filled))
    return "█" * filled + "░" * (width - filled)

def opcon_embed(level: int, message: str, issued_by: str, old_level: int = None) -> discord.Embed:
    data = OPCON_DATA.get(level, OPCON_DATA[5])
    embed = discord.Embed(
        title=f"{data['emoji']} OPCON {level} — {data['name']}",
        description=message or data["desc"],
        color=data["color"],
    )
    embed.add_field(name="Threat Level", value=f"`{_bar(level)}` {level}/5", inline=True)
    embed.add_field(name="Status", value=f"**{'ALL CLEAR' if level == 5 else 'ACTIVE'}**", inline=True)
    if old_level and old_level != level:
        old = OPCON_DATA.get(old_level, {})
        embed.add_field(name="Previous", value=f"OPCON {old_level} — {old.get('name', '?')}", inline=True)
    embed.add_field(name="Issued By", value=issued_by, inline=True)
    embed.add_field(name="Timestamp", value=datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"), inline=True)
    embed.add_field(name="Min. Clearance", value="`1.0.0` — all personnel", inline=True)
    embed.set_footer(text=ATA_FOOTER_OPCON)
    return embed

def biosec_embed(level: int, message: str, issued_by: str, old_level: int = None) -> discord.Embed:
    data = BIOSEC_DATA.get(level, BIOSEC_DATA[5])
    embed = discord.Embed(
        title=f"{data['emoji']} BIOSEC-{level} — {data['name']}",
        description=message or data["desc"],
        color=data["color"],
    )
    embed.add_field(name="Threat Level", value=f"`{_bar(level)}` {level}/5", inline=True)
    embed.add_field(name="Status", value=f"**{'ALL CLEAR' if level == 5 else 'BIOLOGICAL ALERT'}**", inline=True)
    if old_level and old_level != level:
        old = BIOSEC_DATA.get(old_level, {})
        embed.add_field(name="Previous", value=f"BIOSEC-{old_level} — {old.get('name', '?')}", inline=True)
    embed.add_field(name="Issued By", value=issued_by, inline=True)
    embed.add_field(name="Timestamp", value=datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"), inline=True)
    embed.add_field(name="Min. Clearance", value="`3.3.6` — enhanced confidential+", inline=True)
    embed.set_footer(text=ATA_FOOTER_BIOSEC)
    return embed

def alertstatus_embed(opcon_row, biosec_row) -> discord.Embed:
    embed = discord.Embed(
        title="Advanced Technologies and Applications Alert Status — Current Standing Levels",
        color=0x1a3a6b,
    )

    if opcon_row:
        od = OPCON_DATA.get(opcon_row["level"], OPCON_DATA[5])
        opcon_val = (
            f"{od['emoji']} **OPCON {opcon_row['level']} — {od['name']}**\n"
            f"`{_bar(opcon_row['level'])}` {opcon_row['level']}/5\n"
            f"{opcon_row['message'] or od['desc']}\n"
            f"*Set by {opcon_row['issued_by']} at {opcon_row['issued_at'][:16].replace('T',' ')} UTC*"
        )
    else:
        opcon_val = "🟢 **OPCON 5 — NORMAL** *(default)*"

    if biosec_row:
        bd = BIOSEC_DATA.get(biosec_row["level"], BIOSEC_DATA[5])
        biosec_val = (
            f"{bd['emoji']} **BIOSEC-{biosec_row['level']} — {bd['name']}**\n"
            f"`{_bar(biosec_row['level'])}` {biosec_row['level']}/5\n"
            f"{biosec_row['message'] or bd['desc']}\n"
            f"*Set by {biosec_row['issued_by']} at {biosec_row['issued_at'][:16].replace('T',' ')} UTC*"
        )
    else:
        biosec_val = "🟢 **BIOSEC-5 — CLEAR** *(default)*"

    embed.add_field(name="OPCON — Operational Control", value=opcon_val, inline=False)
    embed.add_field(name="\u200b", value="\u200b", inline=False)
    embed.add_field(name="BIOSEC — Biological Alert", value=biosec_val, inline=False)
    embed.set_footer(text="Advanced Technologies and Applications  •  Integrated Alert System")
    return embed
