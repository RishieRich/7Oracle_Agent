"""Long-term memory: what was already recommended. SQLite, because lookups are exact."""

import sqlite3
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path


def _open(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS picks (url TEXT PRIMARY KEY, day TEXT NOT NULL)")
    return db


def recent_picks(path: Path, today: date, days: int) -> set[str]:
    since = (today - timedelta(days=days)).isoformat()
    with closing(_open(path)) as db:
        return {url for (url,) in db.execute("SELECT url FROM picks WHERE day > ?", (since,))}


def remember(path: Path, urls: list[str], today: date) -> None:
    with closing(_open(path)) as db, db:
        db.executemany("INSERT OR REPLACE INTO picks VALUES (?, ?)", [(u, today.isoformat()) for u in urls])
