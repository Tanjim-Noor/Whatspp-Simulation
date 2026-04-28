import sqlite3
import os
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

DB_NAME = "chat.db"

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # Create sessions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            agent TEXT NOT NULL,
            last_active TEXT NOT NULL
        )
    """)
    
    # Create messages table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            event_id TEXT UNIQUE NOT NULL,
            FOREIGN KEY (session_id) REFERENCES sessions (id)
        )
    """)
    
    conn.commit()
    conn.close()

def get_or_create_session(user_id: str, agent: str) -> int:
    conn = get_connection()
    cursor = conn.cursor()
    
    now = datetime.now(timezone.utc).isoformat()
    
    cursor.execute("SELECT id, agent FROM sessions WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    
    if row:
        session_id = row["id"]
        # Update last_active
        if row["agent"] != agent:
            # If agent changed or to keep it simple, we just update last_active and agent
            cursor.execute("UPDATE sessions SET last_active = ?, agent = ? WHERE id = ?", (now, agent, session_id))
        else:
            cursor.execute("UPDATE sessions SET last_active = ? WHERE id = ?", (now, session_id))
        conn.commit()
    else:
        cursor.execute("INSERT INTO sessions (user_id, agent, last_active) VALUES (?, ?, ?)", (user_id, agent, now))
        conn.commit()
        session_id = cursor.lastrowid
        
    conn.close()
    return session_id

def save_message(session_id: int, role: str, content: str, event_id: str) -> bool:
    """Returns True if saved, False if duplicate event_id"""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO messages (session_id, role, content, event_id) VALUES (?, ?, ?, ?)",
            (session_id, role, content, event_id)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def get_all_sessions() -> list[dict]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sessions ORDER BY last_active DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_messages_by_session(session_id: int) -> list[dict]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM messages WHERE session_id = ? ORDER BY id ASC", (session_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]
