"""Everything that reads or writes the SQLite database.

No other file runs SQL, the rest of the app calls these functions.
"""

import sqlite3
from contextlib import contextmanager
from datetime import datetime

from config import DB_FILE, MAX_ACTIVITIES


@contextmanager
def get_connection():
    """Open the database, commit if everything worked, and always close it."""
    conn = sqlite3.connect(DB_FILE)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def create_database():
    """Create the tables if they don't exist yet."""
    with get_connection() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS user (
            steam_id TEXT PRIMARY KEY,
            salt TEXT NOT NULL,
            hashed_api_key TEXT NOT NULL
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS games (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            steam_id TEXT NOT NULL,
            game_name TEXT NOT NULL,
            playtime_in_minutes INTEGER DEFAULT 0,
            last_played INTEGER DEFAULT 0,
            FOREIGN KEY(steam_id) REFERENCES user(steam_id)
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            steam_id TEXT NOT NULL,
            activity TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(steam_id) REFERENCES user(steam_id)
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS achievements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            steam_id TEXT NOT NULL,
            game_name TEXT NOT NULL,
            achievement_name TEXT NOT NULL,
            achievement_description TEXT NOT NULL,
            FOREIGN KEY(steam_id) REFERENCES user(steam_id)
        )""")


# ---------- Users ----------

def get_user_credentials(steam_id):
    """Return (salt, hashed_api_key) for a user, or None if they're new."""
    with get_connection() as conn:
        return conn.execute(
            "SELECT salt, hashed_api_key FROM user WHERE steam_id = ?", (steam_id,)
        ).fetchone()


def save_user_credentials(steam_id, salt, hashed_api_key):
    """Add a new user, or update the stored key of an existing one."""
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO user (steam_id, salt, hashed_api_key) VALUES (?, ?, ?)
               ON CONFLICT(steam_id) DO UPDATE
               SET salt = excluded.salt, hashed_api_key = excluded.hashed_api_key""",
            (steam_id, salt, hashed_api_key),
        )


# ---------- Activity feed ----------

def add_activity(steam_id, activity):
    """Record an activity, keeping only the newest MAX_ACTIVITIES per user."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO activities (steam_id, activity, timestamp) VALUES (?, ?, ?)",
            (steam_id, activity, timestamp),
        )
        conn.execute(
            """DELETE FROM activities
               WHERE steam_id = ? AND id NOT IN (
                   SELECT id FROM activities WHERE steam_id = ?
                   ORDER BY timestamp DESC, id DESC LIMIT ?
               )""",
            (steam_id, steam_id, MAX_ACTIVITIES),
        )


def get_recent_activities(steam_id, limit=MAX_ACTIVITIES):
    """Return a list of (activity, timestamp), newest first."""
    with get_connection() as conn:
        return conn.execute(
            """SELECT activity, timestamp FROM activities
               WHERE steam_id = ?
               ORDER BY timestamp DESC, id DESC LIMIT ?""",
            (steam_id, limit),
        ).fetchall()


# ---------- Custom (non-Steam) games ----------

def get_custom_games(steam_id):
    """Return the user's custom games, shaped like the game data Steam sends."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT game_name, playtime_in_minutes, last_played FROM games WHERE steam_id = ?",
            (steam_id,),
        ).fetchall()
    return [
        {"name": name, "playtime_forever": playtime or 0, "rtime_last_played": last_played}
        for name, playtime, last_played in rows
    ]


def add_custom_game(steam_id, game_name):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO games (steam_id, game_name, playtime_in_minutes) VALUES (?, ?, 0)",
            (steam_id, game_name),
        )


def remove_custom_game(steam_id, game_name):
    """Delete a custom game and its achievements."""
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM games WHERE steam_id = ? AND game_name = ?", (steam_id, game_name)
        )
        conn.execute(
            "DELETE FROM achievements WHERE steam_id = ? AND game_name = ?", (steam_id, game_name)
        )


def add_custom_playtime(steam_id, game_name, minutes, last_played):
    """Add stopwatch time to a custom game. last_played is a 'dd/mm/yyyy' string."""
    with get_connection() as conn:
        conn.execute(
            """UPDATE games
               SET playtime_in_minutes = playtime_in_minutes + ?, last_played = ?
               WHERE steam_id = ? AND game_name = ?""",
            (minutes, last_played, steam_id, game_name),
        )


# ---------- Custom achievements ----------

def add_custom_achievement(steam_id, game_name, name, description):
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO achievements
               (steam_id, game_name, achievement_name, achievement_description)
               VALUES (?, ?, ?, ?)""",
            (steam_id, game_name, name, description),
        )


def get_custom_achievements(steam_id, game_name):
    """Return a list of (name, description) for one custom game."""
    with get_connection() as conn:
        return conn.execute(
            """SELECT achievement_name, achievement_description FROM achievements
               WHERE steam_id = ? AND game_name = ?""",
            (steam_id, game_name),
        ).fetchall()


def count_custom_achievements(steam_id):
    with get_connection() as conn:
        return conn.execute(
            "SELECT COUNT(*) FROM achievements WHERE steam_id = ?", (steam_id,)
        ).fetchone()[0]
