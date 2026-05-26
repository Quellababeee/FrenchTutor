import sqlite3, os
from config import DB_PATH

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_conn()
    c = conn.cursor()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS conversations (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            scenario_id TEXT NOT NULL,
            started_at  TEXT DEFAULT (datetime('now','localtime')),
            ended_at    TEXT
        );

        CREATE TABLE IF NOT EXISTS messages (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER REFERENCES conversations(id),
            role            TEXT CHECK(role IN ('user','assistant')),
            content_fr      TEXT,
            content_zh      TEXT,
            grammar_note    TEXT,
            created_at      TEXT DEFAULT (datetime('now','localtime'))
        );

        CREATE TABLE IF NOT EXISTS daily_stats (
            date            TEXT PRIMARY KEY,
            session_count   INTEGER DEFAULT 0,
            word_count      INTEGER DEFAULT 0,
            avg_score       REAL DEFAULT 0
        );
    """)
    conn.commit()
    conn.close()

def save_message(conv_id, role, fr_text, zh_text="", grammar_note=""):
    conn = get_conn()
    conn.execute(
        "INSERT INTO messages (conversation_id,role,content_fr,content_zh,grammar_note) VALUES (?,?,?,?,?)",
        (conv_id, role, fr_text, zh_text, grammar_note)
    )
    conn.commit()
    conn.close()

def new_conversation(scenario_id):
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO conversations (scenario_id) VALUES (?)", (scenario_id,)
    )
    conv_id = cur.lastrowid
    conn.commit()
    conn.close()
    return conv_id

def get_history(conv_id, limit=10):
    conn = get_conn()
    rows = conn.execute(
        "SELECT role,content_fr FROM messages WHERE conversation_id=? ORDER BY id DESC LIMIT ?",
        (conv_id, limit)
    ).fetchall()
    conn.close()
    return list(reversed(rows))

def get_stats():
    conn = get_conn()
    today = conn.execute(
        "SELECT * FROM daily_stats WHERE date=date('now','localtime')"
    ).fetchone()
    total = conn.execute(
        "SELECT COUNT(*) as cnt FROM conversations"
    ).fetchone()
    conn.close()
    return dict(today) if today else {}, dict(total) if total else {}

def bump_daily_sessions():
    conn = get_conn()
    conn.execute("""
        INSERT INTO daily_stats(date,session_count) VALUES(date('now','localtime'),1)
        ON CONFLICT(date) DO UPDATE SET session_count=session_count+1
    """)
    conn.commit()
    conn.close()
