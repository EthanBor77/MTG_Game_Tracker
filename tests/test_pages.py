"""Render each dashboard page headlessly against the seeded test DB (see conftest.py)."""
import os

import pytest
from streamlit.testing.v1 import AppTest

from conftest import ROOT

PAGES = ["pages/app_logic.py", "pages/deck_stats.py", "pages/seating_stats.py",
         "pages/player_trends.py", "pages/match_history.py", "pages/fun_stats.py",
         "pages/color_stats.py"]


def open_page(page):
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=30)
    at.run()
    at.switch_page(page)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def metrics(at):
    return {m.label: m.value for m in at.metric}


def df_with_column(at, column):
    matches = [d.value for d in at.dataframe if column in d.value.columns]
    assert len(matches) == 1, f"expected one dataframe with column {column!r}"
    return matches[0]


@pytest.mark.parametrize("page", PAGES)
def test_every_page_renders_without_errors(test_db, page):
    at = open_page(page)
    assert not at.error, [e.value for e in at.error]


def test_leaderboard_win_rates_count_draws_as_games(test_db):
    df = df_with_column(open_page("pages/app_logic.py"), "Win Rate %")
    table = {r["Player"]: (r["Games Played"], r["Total Wins"], r["Win Rate %"]) for _, r in df.iterrows()}
    assert table == {"Alice": (4, 2, 50.0), "Bob": (4, 1, 25.0), "Cara": (4, 0, 0.0)}
    assert df["Player"].tolist() == ["Alice", "Bob", "Cara"]  # sorted by win rate


def test_leaderboard_last_updated_badge(test_db):
    at = open_page("pages/app_logic.py")
    assert any("01/04/2026" in m.value for m in at.markdown)


def test_deck_stats_overview_for_player(test_db):
    at = open_page("pages/deck_stats.py")
    at.selectbox[0].select("Bob").run()
    assert metrics(at) == {"Total Games Logged": "4", "Decks Owned": "2", "Decks Played": "1"}
    df = df_with_column(at, "Deck Name")
    assert df[["Deck Name", "Games Played", "Total Wins", "Win Rate %"]].values.tolist() == [["Krenko", 4, 1, 25.0]]


def test_seating_win_rate_by_seat(test_db):
    at = open_page("pages/seating_stats.py")
    m = metrics(at)
    assert m["Total Games"] == "4"
    assert m["Avg. Game Length"] == "Turn 9.0"   # (8 + 10 + 12 + 6) / 4
    assert m["Avg. First Blood"] == "Turn 3.5"   # (3 + 4 + 5 + 2) / 4
    pivot = at.table[0].value
    assert pivot.loc[3].tolist() == [50.0, 25.0, 0.0]  # 3-player pods, seats 1-3


def test_player_trends_final_win_rate(test_db):
    at = open_page("pages/player_trends.py")
    at.selectbox[0].select("Alice").run()
    assert metrics(at) == {"Alice's Win Rate": "50.00%", "Games Played": "4"}


def test_fun_stats_records(test_db):
    at = open_page("pages/fun_stats.py")
    m = metrics(at)
    assert m["Shortest Game"] == "Turn 6"
    assert m["Longest Game"] == "Turn 12"
    assert len(at.get("plotly_chart")) == 2  # win-condition pie + game-length histogram


def test_match_history_newest_first(test_db):
    at = open_page("pages/match_history.py")
    html = " ".join(m.value for m in at.markdown)
    order = [html.index(f"Game #{n}<") for n in (4, 3, 2, 1)]
    assert order == sorted(order)


def test_color_stats_group_colors_in_wubrg_order(test_db):
    at = open_page("pages/color_stats.py")
    group = at.dataframe[0].value  # tab 1 "Color Win Rates" table (tab 2 has a per-player one)
    assert group["color"].tolist() == ["White", "Blue", "Black", "Red", "Green", "Colorless"]
    assert dict(zip(group["color"], group["Games_Played"]))["Colorless"] == 4


def test_color_stats_both_colorless_encodings_merge(test_db):
    """Cara plays 'Karn' (stored 'C') and 'Eldrazi' (stored ''): one Colorless row, not two."""
    at = open_page("pages/color_stats.py")
    at.selectbox[0].select("Cara").run()
    df = df_with_column(at, "deck_colors")
    assert df[["deck_colors", "Games_Played", "Wins"]].values.tolist() == [["Colorless", 4, 0]]
