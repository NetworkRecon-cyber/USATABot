-- Advanced Technologies and Applications Clearance Registry Schema

CREATE TABLE IF NOT EXISTS alert_status (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    type        TEXT NOT NULL UNIQUE,   -- OPCON | BIOSEC
    level       INTEGER NOT NULL,       -- 1-5
    message     TEXT,
    issued_by   TEXT NOT NULL,
    issued_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS alert_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    type        TEXT NOT NULL,
    level       INTEGER NOT NULL,
    message     TEXT,
    issued_by   TEXT NOT NULL,
    timestamp   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS alert_channels (
    channel_id  TEXT PRIMARY KEY,
    guild_id    TEXT NOT NULL,
    min_level   INTEGER NOT NULL DEFAULT 1,   -- min clearance major version
    alert_types TEXT NOT NULL DEFAULT 'OPCON,BIOSEC'
);

CREATE TABLE IF NOT EXISTS personnel (
    discord_id      TEXT PRIMARY KEY,
    username        TEXT NOT NULL,
    echelon         TEXT NOT NULL DEFAULT '1.0.0',
    granted_by      TEXT,              -- discord_id of granting officer
    granted_at      TEXT NOT NULL,     -- ISO timestamp
    updated_at      TEXT NOT NULL,
    notes           TEXT,
    status          TEXT NOT NULL DEFAULT 'ACTIVE'  -- ACTIVE | SUSPENDED | REVOKED
);

CREATE TABLE IF NOT EXISTS audit_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    action          TEXT NOT NULL,     -- GRANT | REVOKE | SUSPEND | REINSTATE | ENROLL
    target_id       TEXT NOT NULL,
    actor_id        TEXT NOT NULL,
    old_echelon     TEXT,
    new_echelon     TEXT,
    timestamp       TEXT NOT NULL,
    reason          TEXT
);
