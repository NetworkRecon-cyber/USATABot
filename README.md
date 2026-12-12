# Advanced Technologies and Applications Clearance Registry — Discord Bot

A Discord bot for the **Advanced Technologies and Applications** fictional security clearance system, featuring all 47 echelons from `1.0.0` to `10.0.0`.

---

## Setup

### 1. Prerequisites
- Python 3.11+
- A Discord account with a server you own/admin

### 2. Create your Discord bot
1. Go to https://discord.com/developers/applications
2. Click **New Application** → name it (e.g. `Advanced Technologies and Applications Registry`)
3. Go to **Bot** tab → click **Add Bot**
4. Under **Privileged Gateway Intents**, enable **Server Members Intent**
5. Copy your **Token** (keep it secret)
6. Go to **OAuth2 → URL Generator**:
   - Scopes: `bot`, `applications.commands`
   - Bot Permissions: `Send Messages`, `Embed Links`, `Use Slash Commands`
7. Open the generated URL and invite the bot to your server

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment
```bash
cp .env.example .env
# Edit .env and fill in DISCORD_TOKEN and GUILD_ID
```

**Finding your Guild ID:**
- In Discord: Settings → Advanced → enable Developer Mode
- Right-click your server icon → Copy Server ID

### 5. Run the bot
```bash
python bot.py
```

---

## Commands

| Command | Description | Access |
|---------|-------------|--------|
| `/clearance whoami` | Your own clearance card | All enrolled |
| `/clearance check @user` | Check another user's clearance | All enrolled |
| `/clearance tier 4.3.0` | Info on a specific echelon | All enrolled |
| `/clearance tiers` | List all 47 echelons | All enrolled |
| `/clearance enroll @user` | Register a new user at 1.0.0 | Admin |
| `/clearance grant @user 5.0.0` | Upgrade clearance | Admin |
| `/clearance revoke @user` | Permanently revoke clearance | Admin |
| `/clearance suspend @user` | Temporarily suspend | Admin |
| `/clearance reinstate @user` | Reinstate suspended user | Admin |
| `/clearance list` | Paginated personnel registry | Admin |
| `/clearance audit [@user]` | View audit log | Admin |

**Admin access** = Discord role named `Executive Director` or `ATA Administrator`, OR echelon ≥ 9.0.0.

---

## File Structure

```
ata_bot/
├── bot.py                  # Main entry point
├── requirements.txt
├── .env.example
├── cogs/
│   └── clearance.py        # All slash commands
├── db/
│   ├── database.py         # SQLite helpers
│   ├── schema.sql          # Table definitions
│   └── ata.db              # Created automatically on first run
├── data/
│   └── tiers.json          # All 47 echelon definitions
└── utils/
    ├── tiers.py            # Tier lookup helpers
    └── embeds.py           # Discord embed builders
```

---

## Adding the Advanced Technologies and Applications seal image

In `utils/embeds.py`, replace the placeholder URL:
```python
ATA_ICON = "https://i.imgur.com/PLACEHOLDER.png"
```
Upload your Advanced Technologies and Applications seal PNG to imgur or any image host and paste the direct link.

---

## Hosting (free options)

- **Railway** — https://railway.app (easiest, free tier available)
- **Fly.io** — https://fly.io (more control, generous free tier)
- **Oracle Cloud Free Tier** — free VPS forever

For Railway: push this folder to a GitHub repo, connect it in Railway, add your `.env` vars in the dashboard, and deploy.
