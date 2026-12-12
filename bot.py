"""
bot.py — Advanced Technologies and Applications Clearance Registry Discord Bot

Setup:
  1. pip install discord.py
  2. Copy .env.example to .env and fill in your token
  3. python bot.py
"""

import os
import sys
import logging
import discord
from discord.ext import commands
from dotenv import load_dotenv

import db.database as db

load_dotenv()

# ── Logging ────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("ata_bot.log", encoding="utf-8"),
    ],
)
log = logging.getLogger("ata_bot")

# ── Config ─────────────────────────────────────────────────────────────────
TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = os.getenv("GUILD_ID")  # Optional: set for instant slash command sync

if not TOKEN:
    log.error("DISCORD_TOKEN not set in environment. Create a .env file.")
    sys.exit(1)


# ── Bot setup ──────────────────────────────────────────────────────────────
intents = discord.Intents.default()
intents.members = True  # Required for member lookups

bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    log.info(f"Logged in as {bot.user} ({bot.user.id})")
    db.init_db()
    log.info("Database initialized.")

    # Load cogs
    await bot.load_extension("cogs.clearance")
    log.info("Clearance cog loaded.")
    await bot.load_extension("cogs.alerts")
    log.info("Alerts cog loaded.")

    # Sync slash commands
    if GUILD_ID:
        guild = discord.Object(id=int(GUILD_ID))
        bot.tree.copy_global_to(guild=guild)
        synced = await bot.tree.sync(guild=guild)
        log.info(f"Synced {len(synced)} commands to guild {GUILD_ID} (instant).")
    else:
        synced = await bot.tree.sync()
        log.info(f"Synced {len(synced)} global commands (may take up to 1 hour to propagate).")

    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.watching,
            name="PROVIDENCE"
        )
    )


@bot.event
async def on_app_command_error(interaction: discord.Interaction, error: discord.app_commands.AppCommandError):
    log.error(f"Command error: {error}")
    msg = "An unexpected error occurred. Please try again."
    if interaction.response.is_done():
        await interaction.followup.send(msg, ephemeral=True)
    else:
        await interaction.response.send_message(msg, ephemeral=True)


if __name__ == "__main__":
    bot.run(TOKEN, log_handler=None)
