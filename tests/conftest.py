"""Shared fixtures.

`test_db` builds a small, fully known database for each test (same schema as the real
mtg_stats.db) and points the app at it. The real DB is only ever opened read-only.

Seed data (all 3-player pods, seats 1-3 = Alice, Bob, Cara):
  Game 1: Alice wins   (Alice: Atraxa, Bob: Krenko, Cara: Karn [C])
  Game 2: Bob wins     (Cara plays Eldrazi [''] - old-style colorless)
  Game 3: draw         (no winner)
  Game 4: Alice wins   (Cara plays Eldrazi [''])
=> Alice 4 games / 2 wins = 50%, Bob 4 / 1 = 25%, Cara 4 / 0 = 0%.
"""
import os
import sqlite3
import sys
from contextlib import closing

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)  # same as `streamlit run app.py` does, so `import common` works

import common  # noqa: E402

REAL_DB = common.DB_NAME

PLAYERS = [(1, "Alice"), (2, "Bob"), (3, "Cara")]
DECKS = [
    # deck_id, deck_name, owner, colors
    (1, "Atraxa", 1, "WUBG"),
    (2, "Krenko", 2, "R"),
    (3, "Karn", 3, "C"),
    (4, "Eldrazi", 3, ""),
    (5, "Unplayed Elves", 2, "G"),
]
GAMES = [
    # game_id, game_number, date, first_blood, end_turn, win_condition
    (1, 1, "2026-01-01", 3, 8, "Combat"),
    (2, 2, "2026-01-02", 4, 10, "Combo"),
    (3, 3, "2026-01-03", 5, 12, "Draw"),
    (4, 4, "2026-01-04", 2, 6, "Combat"),
]
PARTICIPANTS = [
    # player, game, deck, is_winner, turn_order
    (1, 1, 1, 1, 1), (2, 1, 2, 0, 2), (3, 1, 3, 0, 3),
    (1, 2, 1, 0, 1), (2, 2, 2, 1, 2), (3, 2, 4, 0, 3),
    (1, 3, 1, 0, 1), (2, 3, 2, 0, 2), (3, 3, 3, 0, 3),
    (1, 4, 1, 1, 1), (2, 4, 2, 0, 2), (3, 4, 4, 0, 3),
]


def real_db_readonly():
    """Read-only connection to the real database (cannot modify it)."""
    return sqlite3.connect(f"file:{REAL_DB}?mode=ro", uri=True)


def _real_schema():
    with closing(real_db_readonly()) as conn:
        return [sql for (sql,) in conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]


@pytest.fixture
def test_db(tmp_path, monkeypatch):
    path = str(tmp_path / "test.db")
    with closing(sqlite3.connect(path)) as conn:
        for sql in _real_schema():
            conn.execute(sql)
        conn.executemany("INSERT INTO players (player_id, player_name) VALUES (?, ?)", PLAYERS)
        conn.executemany("INSERT INTO decks (deck_id, deck_name, player_id, deck_colors) VALUES (?, ?, ?, ?)", DECKS)
        conn.executemany("INSERT INTO games (game_id, game_number, game_date, first_blood_turn, end_turn, win_condition) "
                         "VALUES (?, ?, ?, ?, ?, ?)", GAMES)
        conn.executemany("INSERT INTO participants (player_id, game_id, deck_id, is_winner, turn_order) "
                         "VALUES (?, ?, ?, ?, ?)", PARTICIPANTS)
        conn.commit()
    monkeypatch.setattr(common, "DB_NAME", path)
    monkeypatch.chdir(ROOT)
    common._cached_query.clear()
    yield path
    common._cached_query.clear()
