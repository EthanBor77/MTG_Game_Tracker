import sqlite3

import pytest

import data_entry


# --- format_wubrg ------------------------------------------------------------

@pytest.mark.parametrize("raw, expected", [
    ("gub", "UBG"),          # sorted into WUBRG order
    ("GUB", "UBG"),
    ("rw", "WR"),
    (" w u ", "WU"),         # spaces ignored
    ("wubrg", "WUBRG"),
    ("gwbru", "WUBRG"),
    ("c", "C"),              # colorless
    ("C", "C"),
])
def test_format_wubrg_valid(raw, expected):
    assert data_entry.format_wubrg(raw) == expected


@pytest.mark.parametrize("raw", ["", "   ", "Y", "WUY", "CW", "1"])
def test_format_wubrg_rejects_invalid(raw):
    assert data_entry.format_wubrg(raw) is None


@pytest.mark.parametrize("raw", ["WWU", "ww", "gUg", "wubrgw", "CC"])
def test_format_wubrg_rejects_duplicate_letters(raw):
    assert data_entry.format_wubrg(raw) is None


def test_format_wubrg_duplicate_error_names_the_repeated_colors(capsys):
    data_entry.format_wubrg("GWUGW")
    assert "'WG' entered more than once" in capsys.readouterr().out


def test_add_deck_reprompts_after_duplicate_colors(test_db, monkeypatch):
    # owner search, deck name, bad colors (rejected), good colors
    answers = iter(["Bob", "Goblins", "rrg", "rg"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
    data_entry.add_deck()
    with sqlite3.connect(test_db) as conn:
        assert conn.execute("SELECT deck_colors FROM decks WHERE deck_name = 'Goblins'").fetchall() == [("RG",)]


# --- log_game ------------------------------------------------------------------

def feed_input(monkeypatch, answers):
    """Make input() return these answers in order (fails if the script asks for more)."""
    it = iter(answers)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(it))


def player_answers(player, deck, won):
    return [player, deck, "y" if won else "n"]


def rows(db, sql, params=()):
    with sqlite3.connect(db) as conn:
        return conn.execute(sql, params).fetchall()


def test_log_game_inserts_game_and_participants(test_db, monkeypatch):
    feed_input(monkeypatch, [
        "2026-02-01", "3", "4", "9", "Combat",
        *player_answers("Alice", "Atraxa", False),
        *player_answers("Bob", "Krenko", True),
        *player_answers("Cara", "Karn", False),
    ])
    data_entry.log_game()

    # New game gets the next display number (4 seeded games -> #5).
    game = rows(test_db, "SELECT game_id, game_number, game_date, first_blood_turn, end_turn, win_condition "
                         "FROM games WHERE game_number = 5")
    assert len(game) == 1
    game_id, _, date, fb, end, wincon = game[0]
    assert (date, int(fb), int(end), wincon) == ("2026-02-01", 4, 9, "Combat")

    parts = rows(test_db, "SELECT p.player_name, d.deck_name, part.is_winner, part.turn_order "
                          "FROM participants part JOIN players p USING (player_id) JOIN decks d USING (deck_id) "
                          "WHERE part.game_id = ? ORDER BY part.turn_order", (game_id,))
    assert parts == [("Alice", "Atraxa", 0, 1), ("Bob", "Krenko", 1, 2), ("Cara", "Karn", 0, 3)]


def test_log_game_rejects_two_winners(test_db, monkeypatch):
    feed_input(monkeypatch, [
        "2026-02-01", "3", "4", "9", "Combat",
        *player_answers("Alice", "Atraxa", True),
        *player_answers("Bob", "Krenko", True),
        *player_answers("Cara", "Karn", False),
    ])
    data_entry.log_game()
    assert rows(test_db, "SELECT COUNT(*) FROM games")[0][0] == 4
    assert rows(test_db, "SELECT COUNT(*) FROM participants")[0][0] == 12


def test_log_game_draw_is_saved_when_confirmed(test_db, monkeypatch):
    feed_input(monkeypatch, [
        "2026-02-01", "3", "4", "9", "Draw",
        *player_answers("Alice", "Atraxa", False),
        *player_answers("Bob", "Krenko", False),
        *player_answers("Cara", "Karn", False),
        "y",  # "0 winners. Was this a draw?"
    ])
    data_entry.log_game()
    (game_id,), = rows(test_db, "SELECT game_id FROM games WHERE game_number = 5")
    assert rows(test_db, "SELECT SUM(is_winner), COUNT(*) FROM participants WHERE game_id = ?", (game_id,)) == [(0, 3)]


def test_log_game_no_winner_not_a_draw_saves_nothing(test_db, monkeypatch):
    feed_input(monkeypatch, [
        "2026-02-01", "3", "4", "9", "Oops",
        *player_answers("Alice", "Atraxa", False),
        *player_answers("Bob", "Krenko", False),
        *player_answers("Cara", "Karn", False),
        "n",
    ])
    data_entry.log_game()
    assert rows(test_db, "SELECT COUNT(*) FROM games")[0][0] == 4


def test_remove_game_deletes_game_and_its_participants(test_db, monkeypatch):
    feed_input(monkeypatch, ["2", "y"])  # internal game_id 2, confirm
    data_entry.remove_game()
    assert rows(test_db, "SELECT COUNT(*) FROM games WHERE game_id = 2")[0][0] == 0
    assert rows(test_db, "SELECT COUNT(*) FROM participants WHERE game_id = 2")[0][0] == 0
    assert rows(test_db, "SELECT COUNT(*) FROM participants")[0][0] == 9
