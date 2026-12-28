"""Long-term memory: the stories already recommended. SQLite, because lookups are exact."""

import sqlite3
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path


def _open(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute(
        "CREATE TABLE IF NOT EXISTS covered (url TEXT PRIMARY KEY, title TEXT NOT NULL, day TEXT NOT NULL)"
    )
    return db


def recent_picks(path: Path, today: date, days: int) -> dict[str, str]:
    """Every link of every story from the days before today, with the story's title."""
    since = (today - timedelta(days=days)).isoformat()
    with closing(_open(path)) as db:
        rows = db.execute(
            "SELECT url, title FROM covered WHERE day > ? AND day < ? ORDER BY day",
            (since, today.isoformat()),
        )
        return dict(rows.fetchall())


def remember(path: Path, titles: dict[str, str], today: date) -> None:
    """Store {link: story title}. A second run on the same day replaces what the first one stored."""
    rows = [(url, title, today.isoformat()) for url, title in titles.items()]
    with closing(_open(path)) as db, db:
        db.execute("DELETE FROM covered WHERE day = ?", (today.isoformat(),))
        db.executemany("INSERT OR REPLACE INTO covered VALUES (?, ?, ?)", rows)
