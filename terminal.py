"""
terminal.py — Advanced Technologies and Applications Clearance Registry Terminal Interface
Boot sequence, login, and interactive CLI.
Run: python terminal.py
"""

import sys, time, os, sqlite3, json, hashlib, getpass
from datetime import datetime, timezone
from pathlib import Path

# ── ANSI ───────────────────────────────────────────────────────────────────
class C:
    RESET="\033[0m"; BOLD="\033[1m"; DIM="\033[2m"; BLINK="\033[5m"
    GREEN="\033[38;5;46m"; DGREEN="\033[38;5;34m"; LGREEN="\033[38;5;120m"
    GOLD="\033[38;5;220m"; WHITE="\033[38;5;255m"; GREY="\033[38;5;240m"
    RED="\033[38;5;196m"; YELLOW="\033[38;5;226m"; CYAN="\033[38;5;51m"
    BG_BLACK="\033[40m"

def g(t):  return f"{C.GREEN}{t}{C.RESET}"
def dg(t): return f"{C.DGREEN}{t}{C.RESET}"
def lg(t): return f"{C.LGREEN}{t}{C.RESET}"
def go(t): return f"{C.GOLD}{t}{C.RESET}"
def w(t):  return f"{C.WHITE}{t}{C.RESET}"
def gr(t): return f"{C.GREY}{t}{C.RESET}"
def r(t):  return f"{C.RED}{t}{C.RESET}"
def y(t):  return f"{C.YELLOW}{t}{C.RESET}"
def cy(t): return f"{C.CYAN}{t}{C.RESET}"

# ── Util ───────────────────────────────────────────────────────────────────
def clear(): os.system("cls" if os.name == "nt" else "clear")

def typrint(text, delay=0.018, newline=True):
    for ch in text:
        sys.stdout.write(ch); sys.stdout.flush(); time.sleep(delay)
    if newline: print()

def tpline(text, delay=0.012): typrint(text, delay=delay)

def scanline(char="─", width=72, color=C.DGREEN):
    print(f"{color}{char * width}{C.RESET}")

def progress_bar(label, steps=20, delay=0.04):
    sys.stdout.write(f"  {C.GREEN}{label:<35}{C.RESET} [")
    sys.stdout.flush()
    for _ in range(steps):
        time.sleep(delay)
        sys.stdout.write(f"{C.GREEN}█{C.RESET}")
        sys.stdout.flush()
    print(f"] {g('OK')}")

def now_iso(): return datetime.now(timezone.utc).isoformat()
def timestamp(): return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def print_header(title):
    print()
    scanline("─")
    pad = (72 - len(title)) // 2
    print(f"{C.BOLD}{C.GOLD}{' ' * pad}{title}{C.RESET}")
    scanline("─")

# ── Paths ──────────────────────────────────────────────────────────────────
DB_PATH    = Path(__file__).parent / "db" / "ata.db"
TIERS_PATH = Path(__file__).parent / "data" / "tiers.json"
CREDS_PATH  = Path(__file__).parent / "db" / "terminal_users.json"
QUEUE_PATH  = Path(__file__).parent / "db" / "alert_queue.json"
MAX_ATTEMPTS = 3

# ── Credentials ────────────────────────────────────────────────────────────
def hash_pw(pw): return hashlib.sha256(pw.encode()).hexdigest()

def load_creds():
    if not CREDS_PATH.exists(): return {}
    with open(CREDS_PATH) as f: return json.load(f)

def save_creds(creds):
    CREDS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CREDS_PATH, "w") as f: json.dump(creds, f, indent=2)

def first_run_setup():
    print()
    tpline(g("  [SETUP] No terminal operators found. Creating initial account."), delay=0.02)
    tpline(dg("  This account will have Director-level terminal access."), delay=0.015)
    print()
    while True:
        username = input(f"  {dg('Username:')} ").strip()
        if len(username) >= 3: break
        print(r("  Must be at least 3 characters."))
    while True:
        pw1 = getpass.getpass(f"  {dg('Password:')} ")
        if len(pw1) < 6: print(r("  Must be at least 6 characters.")); continue
        pw2 = getpass.getpass(f"  {dg('Confirm  :')} ")
        if pw1 != pw2: print(r("  Passwords do not match.")); continue
        break
    save_creds({username: {"password": hash_pw(pw1), "role": "DIRECTOR", "created_at": now_iso()}})
    print()
    tpline(g(f"  [OK] Operator '{username}' created."), delay=0.015)
    time.sleep(0.5)
    return username

def login_screen():
    creds = load_creds()
    if not creds:
        return first_run_setup()

    print()
    scanline("─")
    pad = (72 - 24) // 2
    tpline(f"{' ' * pad}{C.BOLD}{C.GOLD}OPERATOR AUTHENTICATION{C.RESET}", delay=0.02)
    scanline("─")
    print()

    for attempt in range(1, MAX_ATTEMPTS + 1):
        username = input(f"  {dg('Username:')} ").strip()
        password = getpass.getpass(f"  {dg('Password:')} ")
        if username in creds and creds[username]["password"] == hash_pw(password):
            role = creds[username].get("role", "OPERATOR")
            print()
            tpline(g(f"  [AUTH] Identity confirmed - {username} // {role}"), delay=0.015)
            time.sleep(0.4)
            return username
        remaining = MAX_ATTEMPTS - attempt
        print()
        if remaining > 0:
            tpline(r(f"  [DENIED] Invalid credentials. {remaining} attempt(s) remaining."), delay=0.015)
        else:
            tpline(r("  [DENIED] Maximum attempts exceeded. Terminal locked."), delay=0.015)
        print()
    return None

# ── Tiers ──────────────────────────────────────────────────────────────────
def load_tiers():
    with open(TIERS_PATH) as f: return json.load(f)

def get_tier(version):
    for t in load_tiers():
        if t["v"] == version: return t
    return None

def is_valid_echelon(v): return get_tier(v) is not None

def echelon_bar(version, width=20):
    tiers = load_tiers(); total = len(tiers)
    idx = next((i for i, t in enumerate(tiers) if t["v"] == version), 0) + 1
    filled = round((idx / total) * width)
    return f"{g('█' * filled + '░' * (width - filled))} {idx}/{total}"

def status_color(s):
    return {
        "ACTIVE": g(s), "SUSPENDED": y(s), "REVOKED": r(s)
    }.get(s, w(s))

# ── DB ─────────────────────────────────────────────────────────────────────
def get_conn():
    conn = sqlite3.connect(DB_PATH); conn.row_factory = sqlite3.Row; return conn

def db_get(discord_id):
    conn = get_conn()
    row = conn.execute("SELECT * FROM personnel WHERE discord_id=?", (str(discord_id),)).fetchone()
    conn.close(); return row

def db_list(limit=50):
    conn = get_conn()
    rows = conn.execute("SELECT * FROM personnel ORDER BY echelon DESC, username ASC LIMIT ?", (limit,)).fetchall()
    conn.close(); return rows

def db_grant(discord_id, username, echelon, actor="TERMINAL", reason=None):
    ts = now_iso(); conn = get_conn()
    existing = conn.execute("SELECT echelon FROM personnel WHERE discord_id=?", (str(discord_id),)).fetchone()
    if existing:
        old = existing["echelon"]
        conn.execute("UPDATE personnel SET echelon=?,granted_by=?,updated_at=?,status='ACTIVE',username=? WHERE discord_id=?",
                     (echelon, actor, ts, username, str(discord_id)))
        conn.execute("INSERT INTO audit_log (action,target_id,actor_id,old_echelon,new_echelon,timestamp,reason) VALUES ('GRANT',?,?,?,?,?,?)",
                     (str(discord_id), actor, old, echelon, ts, reason))
    else:
        conn.execute("INSERT INTO personnel (discord_id,username,echelon,granted_by,granted_at,updated_at,status) VALUES (?,?,?,?,?,?,'ACTIVE')",
                     (str(discord_id), username, echelon, actor, ts, ts))
        conn.execute("INSERT INTO audit_log (action,target_id,actor_id,old_echelon,new_echelon,timestamp,reason) VALUES ('ENROLL',?,?,NULL,?,?,?)",
                     (str(discord_id), actor, echelon, ts, reason))
    conn.commit(); conn.close()

def db_revoke(discord_id, actor="TERMINAL", reason=None):
    ts = now_iso(); conn = get_conn()
    old = conn.execute("SELECT echelon FROM personnel WHERE discord_id=?", (str(discord_id),)).fetchone()
    conn.execute("UPDATE personnel SET status='REVOKED',updated_at=? WHERE discord_id=?", (ts, str(discord_id)))
    conn.execute("INSERT INTO audit_log (action,target_id,actor_id,old_echelon,new_echelon,timestamp,reason) VALUES ('REVOKE',?,?,?,NULL,?,?)",
                 (str(discord_id), actor, old["echelon"] if old else None, ts, reason))
    conn.commit(); conn.close()

def db_suspend(discord_id, actor="TERMINAL", reason=None):
    ts = now_iso(); conn = get_conn()
    conn.execute("UPDATE personnel SET status='SUSPENDED',updated_at=? WHERE discord_id=?", (ts, str(discord_id)))
    conn.execute("INSERT INTO audit_log (action,target_id,actor_id,timestamp,reason) VALUES ('SUSPEND',?,?,?,?)",
                 (str(discord_id), actor, ts, reason))
    conn.commit(); conn.close()

def db_reinstate(discord_id, actor="TERMINAL"):
    ts = now_iso(); conn = get_conn()
    conn.execute("UPDATE personnel SET status='ACTIVE',updated_at=? WHERE discord_id=?", (ts, str(discord_id)))
    conn.execute("INSERT INTO audit_log (action,target_id,actor_id,timestamp) VALUES ('REINSTATE',?,?,?)",
                 (str(discord_id), actor, ts))
    conn.commit(); conn.close()

def db_audit(discord_id=None, limit=15):
    conn = get_conn()
    if discord_id:
        rows = conn.execute("SELECT * FROM audit_log WHERE target_id=? ORDER BY id DESC LIMIT ?",
                            (str(discord_id), limit)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    conn.close(); return rows

# ══════════════════════════════════════════════════════════════════════════
# BOOT SEQUENCE
# ══════════════════════════════════════════════════════════════════════════

LOGO = r"""
    ██╗   ██╗███████╗ █████╗ ████████╗ █████╗
    ██║   ██║██╔════╝██╔══██╗╚══██╔══╝██╔══██╗
    ██║   ██║███████╗███████║   ██║   ███████║
    ██║   ██║╚════██║██╔══██║   ██║   ██╔══██║
    ╚██████╔╝███████║██║  ██║   ██║   ██║  ██║
     ╚═════╝ ╚══════╝╚═╝  ╚═╝   ╚═╝   ╚═╝  ╚═╝
"""
TAGLINE  = "ADVANCED TECHNOLOGIES AND APPLICATIONS"
SUBTITLE = "PERSONNEL SECURITY CLEARANCE TERMINAL  //  PROVIDENCE ACCESS"

def boot_sequence():
    clear()
    for _ in range(3):
        sys.stdout.write(f"\r{C.DGREEN}▓▒░ INITIALIZING ░▒▓{C.RESET}")
        sys.stdout.flush(); time.sleep(0.12)
        sys.stdout.write(f"\r{' ' * 40}")
        sys.stdout.flush(); time.sleep(0.07)
    print()
    for line in LOGO.strip("\n").split("\n"):
        print(f"{C.GREEN}{line}{C.RESET}"); time.sleep(0.04)
    print()
    pad = (72 - len(TAGLINE)) // 2
    typrint(f"{' ' * pad}{C.BOLD}{C.GOLD}{TAGLINE}{C.RESET}", delay=0.03)
    time.sleep(0.1)
    pad2 = (72 - len(SUBTITLE)) // 2
    typrint(f"{' ' * pad2}{C.DIM}{C.GREEN}{SUBTITLE}{C.RESET}", delay=0.02)
    print(); scanline(); print()
    tpline(g("  [BOOT] ATA-CLRS v4.1 - Clearance Registry System"))
    time.sleep(0.2)
    tpline(gr(f"  Timestamp: {timestamp()} UTC"))
    print()
    for label, steps, delay in [
        ("CRYPTOGRAPHIC MODULE",     22, 0.02),
        ("DATABASE INTEGRITY CHECK", 18, 0.025),
        ("ECHELON REGISTRY",         20, 0.02),
        ("COMPARTMENT INDEX",        19, 0.02),
        ("AUDIT LOG SYSTEM",         21, 0.02),
        ("PERSONNEL RECORDS",        20, 0.02),
        ("SECURITY PROTOCOLS",       18, 0.02),
        ("AUTHENTICATION LAYER",     16, 0.025),
    ]:
        progress_bar(label, steps, delay)
    print(); time.sleep(0.3)
    if not DB_PATH.exists():
        tpline(r("  [WARN] Database not found. Run bot.py first to initialize."))
    else:
        tpline(g("  [OK] Database online."))
    tiers = load_tiers()
    tpline(g(f"  [OK] Echelon registry loaded - {len(tiers)} tiers indexed."))
    print()

# ══════════════════════════════════════════════════════════════════════════
# COMMANDS
# ══════════════════════════════════════════════════════════════════════════

def prompt(username):
    return input(f"{C.DGREEN}ATA-CLRS{C.RESET}{C.GREY}|{C.RESET}{C.LGREEN}{username}{C.RESET}{C.GREY}>{C.RESET}{C.GREEN}>{C.RESET} ").strip()

def cmd_help():
    print_header("COMMAND REFERENCE")
    cmds = [
        ("list",                           "List all enrolled personnel"),
        ("check <discord_id>",             "Show clearance card for a user"),
        ("grant <discord_id> <echelon>",   "Grant or upgrade clearance"),
        ("enroll <discord_id> <username>", "Enroll new user at 1.0.0"),
        ("revoke <discord_id>",            "Permanently revoke clearance"),
        ("suspend <discord_id>",           "Suspend clearance"),
        ("reinstate <discord_id>",         "Reinstate suspended clearance"),
        ("tiers",                          "List all echelon tiers"),
        ("tier <echelon>",                 "Show details for a specific echelon"),
        ("audit [discord_id]",             "View audit log"),
        ("opcon <level> [message]",          "Set OPCON level 1-5"),
        ("biosec <level> [message]",         "Set BIOSEC level 1-5"),
        ("alertstatus",                      "Show current OPCON and BIOSEC levels"),
        ("alertlog",                         "Recent alert history"),
        ("users",                            "List terminal operators"),
        ("useradd",                        "Add a new terminal operator"),
        ("passwd",                         "Change your password"),
        ("clear",                          "Clear the screen"),
        ("exit",                           "Terminate session"),
    ]
    for cmd, desc in cmds:
        print(f"  {g(f'{cmd:<38}')} {gr(desc)}")
    print()

def cmd_list():
    rows = db_list()
    print_header(f"PERSONNEL REGISTRY - {len(rows)} RECORDS")
    if not rows:
        print(f"  {gr('No personnel enrolled.')}")
    else:
        print(f"  {dg('DISCORD ID'):<28} {dg('USERNAME'):<22} {dg('ECHELON'):<10} {dg('STATUS')}")
        scanline(".", 72, C.DGREEN)
        for row in rows:
            print(f"  {w(str(row['discord_id'])[:20]):<36} {lg(row['username'][:20]):<30} {go(row['echelon']):<18} {status_color(row['status'])}")
    print()

def cmd_check(args):
    if not args: print(r("  Usage: check <discord_id>")); return
    row = db_get(args[0])
    if not row: print(r(f"  [ERR] No record found for ID: {args[0]}")); return
    tier = get_tier(row["echelon"])
    print_header(f"CLEARANCE RECORD - {row['username'].upper()}")
    fields = [
        ("Discord ID",   str(row["discord_id"])),
        ("Username",     row["username"]),
        ("Echelon",      f"{row['echelon']} - {tier['label'] if tier else 'Unknown'}"),
        ("Status",       row["status"]),
        ("Issued",       row["granted_at"][:10] if row["granted_at"] else "-"),
        ("Last Updated", row["updated_at"][:10] if row["updated_at"] else "-"),
        ("Granted By",   str(row["granted_by"]) if row["granted_by"] else "-"),
    ]
    for label, val in fields:
        val_out = status_color(val) if label == "Status" else w(val)
        print(f"  {dg(f'{label}:'):<28} {val_out}")
    if tier:
        print()
        print(f"  {dg('Clearance Level:')} {echelon_bar(row['echelon'])}")
        print()
        print(f"  {dg('Compartments:')} {'  '.join(go(c) for c in tier['compartments'])}")
        print()
        print(f"  {dg('Authorized Zones:')}")
        for z in tier["zones"]: print(f"    {g('›')} {w(z)}")
        print()
        print(f"  {dg('Review Cycle:')}  {w(tier['review'])}")
        print(f"  {dg('Polygraph:    ')}  {w(tier['poly'])}")
        print(f"  {dg('Adjudication: ')}  {w(tier['adj'])}")
    print()

def cmd_grant(args, actor):
    if len(args) < 2: print(r("  Usage: grant <discord_id> <echelon> [reason...]")); return
    discord_id, echelon = args[0], args[1]
    reason = " ".join(args[2:]) if len(args) > 2 else None
    if not is_valid_echelon(echelon):
        print(r(f"  [ERR] Invalid echelon '{echelon}'. Use 'tiers' to see valid options.")); return
    existing = db_get(discord_id)
    old_echelon = existing["echelon"] if existing else None
    username = existing["username"] if existing else f"user_{discord_id}"
    db_grant(discord_id, username, echelon, actor=actor, reason=reason)
    tier = get_tier(echelon)
    print()
    if old_echelon:
        print(f"  {g('►')} {go('CLEARANCE UPDATED')}")
        print(f"  {dg('Previous:')} {y(old_echelon)}")
    else:
        print(f"  {g('►')} {go('PERSONNEL ENROLLED')}")
    print(f"  {dg('ID:      ')} {w(discord_id)}")
    print(f"  {dg('Granted: ')} {go(echelon)} - {w(tier['label'] if tier else '')}")
    if reason: print(f"  {dg('Reason:  ')} {gr(reason)}")
    print(f"  {dg('Timestamp:')} {gr(timestamp())}")
    print()

def cmd_enroll(args, actor):
    if len(args) < 2: print(r("  Usage: enroll <discord_id> <username>")); return
    discord_id, username = args[0], args[1]
    if db_get(discord_id):
        print(y(f"  [WARN] ID {discord_id} already enrolled. Use 'grant' to update.")); return
    db_grant(discord_id, username, "1.0.0", actor=actor, reason="Terminal enrollment")
    print()
    print(f"  {g('►')} {go('ENROLLED')}: {w(username)} ({discord_id})")
    print(f"  {dg('Echelon:')} {go('1.0.0')} - {w('General Access')}")
    print(f"  {dg('Timestamp:')} {gr(timestamp())}")
    print()

def cmd_revoke(args, actor):
    if not args: print(r("  Usage: revoke <discord_id> [reason...]")); return
    discord_id = args[0]; reason = " ".join(args[1:]) if len(args) > 1 else None
    row = db_get(discord_id)
    if not row: print(r(f"  [ERR] No record found for ID: {discord_id}")); return
    confirm = input(f"  {y('Confirm revoke for')} {w(row['username'])} {y('[y/N]:')} ").strip().lower()
    if confirm != "y": print(gr("  Aborted.")); return
    db_revoke(discord_id, actor=actor, reason=reason)
    print(); print(f"  {r('►')} {r('CLEARANCE REVOKED')}: {w(row['username'])} ({discord_id})")
    if reason: print(f"  {dg('Reason:')} {gr(reason)}")
    print(f"  {dg('Timestamp:')} {gr(timestamp())}")
    print()

def cmd_suspend(args, actor):
    if not args: print(r("  Usage: suspend <discord_id> [reason...]")); return
    discord_id = args[0]; reason = " ".join(args[1:]) if len(args) > 1 else None
    row = db_get(discord_id)
    if not row: print(r(f"  [ERR] No record found for ID: {discord_id}")); return
    db_suspend(discord_id, actor=actor, reason=reason)
    print(); print(f"  {y('►')} {y('SUSPENDED')}: {w(row['username'])} ({discord_id})")
    if reason: print(f"  {dg('Reason:')} {gr(reason)}")
    print(f"  {dg('Timestamp:')} {gr(timestamp())}")
    print()

def cmd_reinstate(args, actor):
    if not args: print(r("  Usage: reinstate <discord_id>")); return
    row = db_get(args[0])
    if not row: print(r(f"  [ERR] No record found for ID: {args[0]}")); return
    db_reinstate(args[0], actor=actor)
    print(); print(f"  {g('►')} {g('REINSTATED')}: {w(row['username'])} at {go(row['echelon'])}")
    print(f"  {dg('Timestamp:')} {gr(timestamp())}")
    print()

def cmd_tiers():
    tiers = load_tiers()
    print_header(f"ECHELON REGISTRY - {len(tiers)} TIERS")
    for i, t in enumerate(tiers):
        bar_len = round((i + 1) / len(tiers) * 16)
        bar = "█" * bar_len + "░" * (16 - bar_len)
        v = t["v"]; lbl = t["label"]
        print(f"  {go(f'{v:<8}')}  {g(bar)}  {w(lbl)}")
    print()

def cmd_tier_detail(args):
    if not args: print(r("  Usage: tier <echelon>")); return
    t = get_tier(args[0])
    if not t: print(r(f"  [ERR] Unknown echelon: {args[0]}")); return
    print_header(f"ECHELON {t['v']} - {t['label'].upper()}")
    print(f"  {dg('Description:')}\n    {w(t['desc'])}\n")
    print(f"  {dg('Authorized Zones:')}")
    for z in t["zones"]: print(f"    {g('›')} {w(z)}")
    print()
    print(f"  {dg('Compartments:  ')} {'  '.join(go(c) for c in t['compartments'])}")
    print(f"  {dg('Review Cycle:  ')} {w(t['review'])}")
    print(f"  {dg('Polygraph:     ')} {w(t['poly'])}")
    print(f"  {dg('Adjudication:  ')} {w(t['adj'])}")
    print()

def cmd_audit(args):
    discord_id = args[0] if args else None
    rows = db_audit(discord_id, limit=20)
    print_header(f"AUDIT LOG - {discord_id if discord_id else 'RECENT 20'}")
    if not rows:
        print(f"  {gr('No audit entries found.')}")
    else:
        for row in rows:
            ts   = gr(row["timestamp"][:16].replace("T", " "))
            act  = {"GRANT": go("GRANT    "), "REVOKE": r("REVOKE   "),
                    "SUSPEND": y("SUSPEND  "), "REINSTATE": g("REINSTATE"),
                    "ENROLL": cy("ENROLL   ")}.get(row["action"], w(row["action"]))
            change = ""
            if row["old_echelon"] and row["new_echelon"]: change = f"{y(row['old_echelon'])} -> {go(row['new_echelon'])}"
            elif row["new_echelon"]: change = f"-> {go(row['new_echelon'])}"
            elif row["old_echelon"]: change = f"from {y(row['old_echelon'])}"
            reason = f" {gr('// ' + row['reason'])}" if row["reason"] else ""
            print(f"  {ts}  {act}  {change}{reason}")
    print()


# ── Alert DB helpers ───────────────────────────────────────────────────────

OPCON_NAMES  = {1:"CRITICAL", 2:"HIGH", 3:"ELEVATED", 4:"GUARDED", 5:"NORMAL"}
BIOSEC_NAMES = {1:"BREACH", 2:"DETECTED", 3:"SUSPECTED", 4:"ELEVATED", 5:"CLEAR"}
OPCON_COLORS  = {1:C.RED, 2:C.YELLOW, 3:C.YELLOW, 4:C.CYAN, 5:C.GREEN}
BIOSEC_COLORS = {1:C.RED, 2:C.RED, 3:C.YELLOW, 4:C.CYAN, 5:C.GREEN}

def alert_bar(level, width=10):
    filled = max(2, width - (level - 1) * 2)
    return g("█" * filled + "░" * (width - filled))

def db_set_alert(alert_type, level, message, issued_by):
    ts = now_iso(); conn = get_conn()
    conn.execute("""INSERT INTO alert_status (type,level,message,issued_by,issued_at)
        VALUES (?,?,?,?,?) ON CONFLICT(type) DO UPDATE SET
        level=excluded.level,message=excluded.message,
        issued_by=excluded.issued_by,issued_at=excluded.issued_at""",
        (alert_type, level, message, issued_by, ts))
    conn.execute("INSERT INTO alert_log (type,level,message,issued_by,timestamp) VALUES (?,?,?,?,?)",
        (alert_type, level, message, issued_by, ts))
    conn.commit(); conn.close()

def db_get_alert(alert_type=None):
    conn = get_conn()
    if alert_type:
        row = conn.execute("SELECT * FROM alert_status WHERE type=?", (alert_type,)).fetchone()
        conn.close(); return row
    rows = conn.execute("SELECT * FROM alert_status ORDER BY type").fetchall()
    conn.close(); return rows

def db_alert_log(limit=15):
    conn = get_conn()
    rows = conn.execute("SELECT * FROM alert_log ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    conn.close(); return rows

def queue_alert(alert_type, level, message, issued_by, old_level):
    """Write alert to queue file for Discord bot to pick up."""
    try:
        existing = []
        if QUEUE_PATH.exists():
            try: existing = json.loads(QUEUE_PATH.read_text())
            except: existing = []
        existing.append({
            "type": alert_type, "level": level,
            "message": message, "issued_by": issued_by,
            "old_level": old_level
        })
        QUEUE_PATH.write_text(json.dumps(existing))
    except Exception as e:
        print(f"  [WARN] Could not write to alert queue: {e}")

def cmd_opcon(args, actor):
    if not args: print(r("  Usage: opcon <level 1-5> [message...]")); return
    try: level = int(args[0])
    except ValueError: print(r("  Level must be a number 1-5.")); return
    if level not in range(1, 6): print(r("  Level must be between 1 and 5.")); return
    message = " ".join(args[1:]) if len(args) > 1 else None
    old_row = db_get_alert("OPCON")
    old_level = old_row["level"] if old_row else 5
    db_set_alert("OPCON", level, message, actor)
    queue_alert("OPCON", level, message, actor, old_level)
    color = OPCON_COLORS.get(level, C.GREEN)
    name  = OPCON_NAMES.get(level, "?")
    print()
    print(f"  {color}{C.BOLD}>>> OPCON {level} --- {name}{C.RESET}")
    print(f"  {dg('Level:    ')} {color}{alert_bar(level)} {level}/5{C.RESET}")
    if old_level != level:
        print(f"  {dg('Previous: ')} {w(f'OPCON {old_level} - {OPCON_NAMES.get(old_level, '?')}')}")
    if message: print(f"  {dg('Message:  ')} {w(message)}")
    print(f"  {dg('Issued by:')} {w(actor)}")
    print(f"  {dg('Timestamp:')} {gr(timestamp())}")
    print(f"\n  {gr('Broadcasting to Discord channels...')}")
    print()

def cmd_biosec(args, actor):
    if not args: print(r("  Usage: biosec <level 1-5> [message...]")); return
    try: level = int(args[0])
    except ValueError: print(r("  Level must be a number 1-5.")); return
    if level not in range(1, 6): print(r("  Level must be between 1 and 5.")); return
    message = " ".join(args[1:]) if len(args) > 1 else None
    old_row = db_get_alert("BIOSEC")
    old_level = old_row["level"] if old_row else 5
    db_set_alert("BIOSEC", level, message, actor)
    queue_alert("BIOSEC", level, message, actor, old_level)
    color = BIOSEC_COLORS.get(level, C.GREEN)
    name  = BIOSEC_NAMES.get(level, "?")
    print()
    print(f"  {color}{C.BOLD}>>> BIOSEC-{level} --- {name}{C.RESET}")
    print(f"  {dg('Level:    ')} {color}{alert_bar(level)} {level}/5{C.RESET}")
    if old_level != level:
        print(f"  {dg('Previous: ')} {w(f'BIOSEC-{old_level} - {BIOSEC_NAMES.get(old_level, '?')}')}")
    if message: print(f"  {dg('Message:  ')} {w(message)}")
    print(f"  {dg('Issued by:')} {w(actor)}")
    print(f"  {dg('Timestamp:')} {gr(timestamp())}")
    print(f"\n  {gr('Broadcasting to Discord channels...')}")
    print()

def cmd_alertstatus():
    opcon_row  = db_get_alert("OPCON")
    biosec_row = db_get_alert("BIOSEC")
    print_header("CURRENT ALERT STATUS")
    def render(label, row, names, colors, prefix):
        if row:
            level = row["level"]; name = names.get(level, "?")
            color = colors.get(level, C.GREEN)
            print(f"  {dg(f'{label}:')}")
            print(f"    {color}{C.BOLD}{prefix}{level} --- {name}{C.RESET}")
            print(f"    {alert_bar(level)} {level}/5")
            if row["message"]: print(f"    {w(row['message'])}")
            ts = row["issued_at"][:16].replace("T"," ")
            print(f"    {gr(f'Set by {row["issued_by"]} at {ts} UTC')}")
        else:
            name = names.get(5, "NORMAL/CLEAR")
            color = colors.get(5, C.GREEN)
            print(f"  {dg(f'{label}:')}")
            print(f"    {color}{C.BOLD}{prefix}5 --- {name}{C.RESET} {gr('(default)')}")
        print()
    render("OPCON", opcon_row, OPCON_NAMES, OPCON_COLORS, "OPCON ")
    render("BIOSEC", biosec_row, BIOSEC_NAMES, BIOSEC_COLORS, "BIOSEC-")

def cmd_alertlog():
    rows = db_alert_log(limit=15)
    print_header("ALERT LOG -- RECENT 15")
    if not rows:
        print(f"  {gr('No alerts issued.')}")
    else:
        for row in rows:
            ts    = gr(row["timestamp"][:16].replace("T", " "))
            atype = row["type"]; level = row["level"]
            name  = (OPCON_NAMES if atype == "OPCON" else BIOSEC_NAMES).get(level, "?")
            color = (OPCON_COLORS if atype == "OPCON" else BIOSEC_COLORS).get(level, C.GREEN)
            label = f"{atype}-{level}" if atype == "BIOSEC" else f"{atype} {level}"
            msg   = f" {gr('// ' + row['message'])}" if row["message"] else ""
            print(f"  {ts}  {color}{C.BOLD}{label:12}{C.RESET} {w(name):<12} {gr(row['issued_by'])}{msg}")
    print()

def cmd_users():
    creds = load_creds()
    print_header("TERMINAL OPERATORS")
    if not creds:
        print(f"  {gr('No operators found.')}")
    else:
        print(f"  {dg('USERNAME'):<24} {dg('ROLE'):<16} {dg('CREATED')}")
        scanline(".", 72, C.DGREEN)
        for uname, data in creds.items():
            role_str = go(data["role"]) if data["role"] == "DIRECTOR" else w(data["role"])
            created  = gr(data.get("created_at", "-")[:10])
            print(f"  {lg(uname):<32} {role_str:<24} {created}")
    print()

def cmd_useradd(current_user):
    creds = load_creds()
    print()
    while True:
        username = input(f"  {dg('New username:')} ").strip()
        if len(username) < 3: print(r("  Must be at least 3 characters.")); continue
        if username in creds: print(r(f"  User '{username}' already exists.")); continue
        break
    role = input(f"  {dg('Role')} {gr('[DIRECTOR/OPERATOR, default OPERATOR]:')} ").strip().upper()
    if role not in ("DIRECTOR", "OPERATOR"): role = "OPERATOR"
    while True:
        pw1 = getpass.getpass(f"  {dg('Password:')} ")
        if len(pw1) < 6: print(r("  Must be at least 6 characters.")); continue
        pw2 = getpass.getpass(f"  {dg('Confirm  :')} ")
        if pw1 != pw2: print(r("  Passwords do not match.")); continue
        break
    creds[username] = {"password": hash_pw(pw1), "role": role,
                       "created_at": now_iso(), "created_by": current_user}
    save_creds(creds)
    print(); print(f"  {g('►')} {go('USER CREATED')}: {w(username)} {gr(f'// {role}')}"); print()

def cmd_passwd(current_user):
    creds = load_creds()
    print()
    old = getpass.getpass(f"  {dg('Current password:')} ")
    if creds[current_user]["password"] != hash_pw(old):
        print(r("  [ERR] Incorrect current password.")); print(); return
    while True:
        pw1 = getpass.getpass(f"  {dg('New password:')} ")
        if len(pw1) < 6: print(r("  Must be at least 6 characters.")); continue
        pw2 = getpass.getpass(f"  {dg('Confirm  :')} ")
        if pw1 != pw2: print(r("  Passwords do not match.")); continue
        break
    creds[current_user]["password"] = hash_pw(pw1)
    save_creds(creds)
    print(); print(f"  {g('►')} {go('PASSWORD UPDATED')} for {w(current_user)}"); print()

# ══════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════

def main():
    boot_sequence()

    # Login
    username = login_screen()
    if not username:
        print(); sys.exit(1)

    # Access granted banner
    print()
    for i in range(4):
        msg = f"  ██  ACCESS GRANTED  //  {username.upper()}  ██"
        color = C.GOLD if i % 2 == 0 else C.GREEN
        sys.stdout.write(f"\r{color}{C.BOLD}{msg}{C.RESET}")
        sys.stdout.flush(); time.sleep(0.2)
    print("\n")
    scanline("═")
    print()
    tpline(g("  Type  help  for available commands."), delay=0.015)
    print()

    # Main loop
    while True:
        try:
            raw = prompt(username)
        except (KeyboardInterrupt, EOFError):
            print(); print()
            tpline(g(f"  [TERM] Session terminated. Goodbye, {username}."), delay=0.02)
            print(); sys.exit(0)

        if not raw: continue
        parts = raw.split(); cmd = parts[0].lower(); args = parts[1:]

        if cmd in ("exit", "quit", "logout"):
            print()
            tpline(g(f"  [TERM] Session terminated. Goodbye, {username}."), delay=0.02)
            print(); break
        elif cmd == "help":          cmd_help()
        elif cmd == "list":          cmd_list()
        elif cmd == "check":         cmd_check(args)
        elif cmd == "grant":         cmd_grant(args, username)
        elif cmd == "enroll":        cmd_enroll(args, username)
        elif cmd == "revoke":        cmd_revoke(args, username)
        elif cmd == "suspend":       cmd_suspend(args, username)
        elif cmd == "reinstate":     cmd_reinstate(args, username)
        elif cmd == "tiers":         cmd_tiers()
        elif cmd == "tier":          cmd_tier_detail(args)
        elif cmd == "audit":         cmd_audit(args)
        elif cmd == "opcon":         cmd_opcon(args, username)
        elif cmd == "biosec":        cmd_biosec(args, username)
        elif cmd == "alertstatus":   cmd_alertstatus()
        elif cmd == "alertlog":      cmd_alertlog()
        elif cmd == "users":         cmd_users()
        elif cmd == "useradd":       cmd_useradd(username)
        elif cmd == "passwd":        cmd_passwd(username)
        elif cmd in ("clear", "cls"): clear()
        else: print(r(f"  [ERR] Unknown command: '{cmd}'. Type 'help'."))


if __name__ == "__main__":
    main()
