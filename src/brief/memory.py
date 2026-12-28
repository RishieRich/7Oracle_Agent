"""Long-term memory: the stories already recommended, and the faults found in first drafts.
SQLite, because lookups are exact. "Recent" always means the days before today, so a second run on the
same day starts afresh and replaces what the first one stored."""

import sqlite3
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

TABLES = """
CREATE TABLE IF NOT EXISTS covered (url TEXT PRIMARY KEY, title TEXT NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS faults (day TEXT, fault TEXT, seen INTEGER, PRIMARY KEY (day, fault));
"""


def _open(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.executescript(TABLES)
    return db


def _window(today: date, days: int) -> tuple[str, str]:
    return (today - timedelta(days=days)).isoformat(), today.isoformat()


def recent_picks(path: Path, today: date, days: int) -> dict[str, str]:
    """Every link of every recent story, with the story's title."""
    query = "SELECT url, title FROM covered WHERE day > ? AND day < ? ORDER BY day"
    with closing(_open(path)) as db:
        return dict(db.execute(query, _window(today, days)).fetchall())


def remember(path: Path, titles: dict[str, str], today: date) -> None:
    """Store {link: story title}."""
    rows = [(url, title, today.isoformat()) for url, title in titles.items()]
    with closing(_open(path)) as db, db:
        db.execute("DELETE FROM covered WHERE day = ?", (today.isoformat(),))
        db.executemany("INSERT OR REPLACE INTO covered VALUES (?, ?, ?)", rows)


def frequent_faults(path: Path, today: date, days: int, at_least: int) -> list[str]:
    """The kinds of fault seen often enough lately to be a pattern."""
    query = (
        "SELECT fault FROM faults WHERE day > ? AND day < ? "
        "GROUP BY fault HAVING SUM(seen) >= ? ORDER BY fault"
    )
    with closing(_open(path)) as db:
        return [fault for (fault,) in db.execute(query, (*_window(today, days), at_least))]


def remember_faults(path: Path, counts: dict[str, int], today: date) -> None:
    """Store {kind of fault: times seen}. Never the text of a fault: it could carry an instruction."""
    rows = [(today.isoformat(), fault, seen) for fault, seen in counts.items()]
    with closing(_open(path)) as db, db:
        db.execute("DELETE FROM faults WHERE day = ?", (today.isoformat(),))
        db.executemany("INSERT INTO faults VALUES (?, ?, ?)", rows)
