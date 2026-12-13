import sqlite3
import time
from pathlib import Path

from quran_lingo.paths import DATA_DIR

DATABASE_PATH = DATA_DIR / "progress.db"
MAX_MASTERY = 100
MIN_MASTERY = 0
MAX_NAME_LENGTH = 20
LEGACY_PROFILE_NAME = "Player 1"


def validate_name(name, other_names):
    cleaned = name.strip()
    if cleaned == "":
        return "Please type a name."
    if len(cleaned) > MAX_NAME_LENGTH:
        return f"Names can be at most {MAX_NAME_LENGTH} characters."
    for other in other_names:
        if other.lower() == cleaned.lower():
            return "Someone already uses that name."
    return ""


class ProfileStore:
    def __init__(self, database_path=DATABASE_PATH):
        self.connection = sqlite3.connect(Path(database_path))
        self.migrate_legacy_mastery()
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS profiles (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, last_played REAL NOT NULL)"
        )
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS mastery (profile_id INTEGER NOT NULL, word_id INTEGER NOT NULL, score INTEGER NOT NULL, PRIMARY KEY (profile_id, word_id))"
        )
        self.import_legacy_rows()
        self.connection.commit()

    def migrate_legacy_mastery(self):
        columns = [row[1] for row in self.connection.execute("PRAGMA table_info(mastery)")]
        if len(columns) == 0 or "profile_id" in columns:
            return
        self.connection.execute("ALTER TABLE mastery RENAME TO mastery_legacy")

    def import_legacy_rows(self):
        has_legacy = self.connection.execute("SELECT name FROM sqlite_master WHERE name = 'mastery_legacy'").fetchone()
        if has_legacy is None:
            return
        rows = self.connection.execute("SELECT word_id, score FROM mastery_legacy").fetchall()
        if len(rows) > 0:
            profile_id = self.create_profile(LEGACY_PROFILE_NAME)
            for word_id, score in rows:
                self.connection.execute("INSERT INTO mastery (profile_id, word_id, score) VALUES (?, ?, ?)", (profile_id, word_id, score))
        self.connection.execute("DROP TABLE mastery_legacy")

    def list_profiles(self):
        rows = self.connection.execute("SELECT id, name, last_played FROM profiles ORDER BY id").fetchall()
        return rows

    def profile_names(self, except_id=None):
        names = []
        for profile_id, name, _ in self.list_profiles():
            if profile_id != except_id:
                names.append(name)
        return names

    def create_profile(self, name):
        cursor = self.connection.execute("INSERT INTO profiles (name, last_played) VALUES (?, ?)", (name.strip(), time.time()))
        self.connection.commit()
        return cursor.lastrowid

    def rename_profile(self, profile_id, name):
        self.connection.execute("UPDATE profiles SET name = ? WHERE id = ?", (name.strip(), profile_id))
        self.connection.commit()

    def delete_profile(self, profile_id):
        self.connection.execute("DELETE FROM mastery WHERE profile_id = ?", (profile_id,))
        self.connection.execute("DELETE FROM profiles WHERE id = ?", (profile_id,))
        self.connection.commit()

    def reset_profile(self, profile_id):
        self.connection.execute("DELETE FROM mastery WHERE profile_id = ?", (profile_id,))
        self.connection.commit()

    def scores_for(self, profile_id):
        rows = self.connection.execute("SELECT word_id, score FROM mastery WHERE profile_id = ?", (profile_id,)).fetchall()
        return dict(rows)

    def close(self):
        self.connection.close()


class Progress:
    def __init__(self, store, profile_id):
        self.store = store
        self.profile_id = profile_id

    def get_score(self, word_id):
        row = self.store.connection.execute(
            "SELECT score FROM mastery WHERE profile_id = ? AND word_id = ?", (self.profile_id, word_id)
        ).fetchone()
        if row is None:
            return MIN_MASTERY
        return row[0]

    def apply_points(self, word_id, points):
        score = self.get_score(word_id)
        score = max(MIN_MASTERY, min(MAX_MASTERY, score + points))
        connection = self.store.connection
        connection.execute(
            "INSERT INTO mastery (profile_id, word_id, score) VALUES (?, ?, ?) "
            "ON CONFLICT(profile_id, word_id) DO UPDATE SET score = excluded.score",
            (self.profile_id, word_id, score),
        )
        connection.execute("UPDATE profiles SET last_played = ? WHERE id = ?", (time.time(), self.profile_id))
        connection.commit()
        return score

    def reset(self):
        self.store.reset_profile(self.profile_id)
