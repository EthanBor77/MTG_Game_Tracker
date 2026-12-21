"""Read-only sanity checks on the REAL mtg_stats.db, to catch data-entry mistakes.

These never modify the database (it is opened with mode=ro). If one fails, the data
needs fixing (or the rule is wrong): look at the failing rows in the message.
"""
import re
from contextlib import closing

import pytest

from conftest import real_db_readonly

VALID_COLORS = re.compile(r"^W?U?B?R?G?$")  # WUBRG order, each at most once ('' = old colorless)


def query(sql):
    with closing(real_db_readonly()) as conn:
        return conn.execute(sql).fetchall()


def test_at_most_one_winner_per_game():
    bad = query("""
        SELECT g.game_number, SUM(p.is_winner) FROM games g JOIN participants p USING (game_id)
        GROUP BY g.game_id HAVING SUM(p.is_winner) > 1""")
    assert bad == [], f"games with multiple winners (game_number, winners): {bad}"


def test_is_winner_is_zero_or_one():
    bad = query("SELECT participant_id, is_winner FROM participants WHERE is_winner NOT IN (0, 1) OR is_winner IS NULL")
    assert bad == []


def test_every_game_has_participants():
    bad = query("SELECT game_number FROM games WHERE game_id NOT IN (SELECT game_id FROM participants)")
    assert bad == [], f"games with no players: {bad}"


def test_game_numbers_unique_and_present():
    assert query("SELECT game_id FROM games WHERE game_number IS NULL") == []
    dupes = query("SELECT game_number, COUNT(*) FROM games GROUP BY game_number HAVING COUNT(*) > 1")
    assert dupes == [], f"duplicate game numbers: {dupes}"


def test_game_dates_are_iso_format():
    bad = [(n, d) for n, d in query("SELECT game_number, game_date FROM games")
           if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(d))]
    assert bad == [], f"games with a bad date (game_number, date): {bad}"


def test_turn_order_is_1_to_n_per_game():
    games = {}
    for number, seat in query("SELECT g.game_number, p.turn_order FROM games g JOIN participants p USING (game_id)"):
        games.setdefault(number, []).append(seat)
    bad = {n: sorted(s, key=str) for n, s in games.items() if sorted(s, key=str) != list(range(1, len(s) + 1))}
    assert bad == {}, f"games whose seats aren't exactly 1..N (game_number: seats): {bad}"


def test_player_appears_once_per_game():
    bad = query("""
        SELECT g.game_number, pl.player_name FROM participants p
        JOIN games g USING (game_id) JOIN players pl USING (player_id)
        GROUP BY p.game_id, p.player_id HAVING COUNT(*) > 1""")
    assert bad == [], f"player listed twice in a game: {bad}"


@pytest.mark.parametrize("column, table", [("player_id", "players"), ("game_id", "games"), ("deck_id", "decks")])
def test_participants_reference_existing_rows(column, table):
    bad = query(f"SELECT participant_id, {column} FROM participants WHERE {column} NOT IN (SELECT {column} FROM {table})")
    assert bad == [], f"participants pointing at a missing {table} row: {bad}"


def test_deck_colors_are_valid_wubrg():
    bad = [(name, c) for name, c in query("SELECT deck_name, deck_colors FROM decks")
           if c is None or not (c == "C" or VALID_COLORS.match(c))]
    assert bad == [], f"decks with invalid colors (name, colors): {bad}"


def test_player_names_unique():
    dupes = query("SELECT player_name, COUNT(*) FROM players GROUP BY LOWER(TRIM(player_name)) HAVING COUNT(*) > 1")
    assert dupes == [], f"duplicate player names: {dupes}"
