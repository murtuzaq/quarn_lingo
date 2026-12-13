import sqlite3
from pathlib import Path

from quran_lingo.paths import DATA_DIR

DATABASE_PATH = DATA_DIR / "progress.db"
MAX_MASTERY = 100
MIN_MASTERY = 0


class Progress:
    def __init__(self, database_path=DATABASE_PATH):
        self.connection = sqlite3.connect(Path(database_path))
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS mastery (word_id INTEGER PRIMARY KEY, score INTEGER NOT NULL)"
        )
        self.connection.commit()

    def get_score(self, word_id):
        row = self.connection.execute("SELECT score FROM mastery WHERE word_id = ?", (word_id,)).fetchone()
        if row is None:
            return MIN_MASTERY
        return row[0]

    def apply_points(self, word_id, points):
        score = self.get_score(word_id)
        score = max(MIN_MASTERY, min(MAX_MASTERY, score + points))
        self.connection.execute(
            "INSERT INTO mastery (word_id, score) VALUES (?, ?) "
            "ON CONFLICT(word_id) DO UPDATE SET score = excluded.score",
            (word_id, score),
        )
        self.connection.commit()
        return score

    def reset(self):
        self.connection.execute("DELETE FROM mastery")
        self.connection.commit()

    def close(self):
        self.connection.close()
