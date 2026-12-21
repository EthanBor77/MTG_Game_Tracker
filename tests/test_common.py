import os
import sqlite3

import pandas as pd

import common


def test_win_rate_rounds_to_requested_decimals():
    wins = pd.Series([1, 2, 0])
    games = pd.Series([3, 3, 5])
    assert common.win_rate(wins, games).tolist() == [33.33, 66.67, 0.0]
    assert common.win_rate(wins, games, decimals=1).tolist() == [33.3, 66.7, 0.0]


def test_db_path_is_absolute_and_next_to_common():
    # No test_db fixture here, so DB_NAME is the real default.
    assert os.path.isabs(common.DB_NAME)
    assert os.path.dirname(common.DB_NAME) == os.path.dirname(os.path.abspath(common.__file__))
    assert os.path.basename(common.DB_NAME) == "mtg_stats.db"


def test_query_df_reads_db(test_db):
    df = common.query_df("SELECT player_name FROM players WHERE player_id = ?", (2,))
    assert df["player_name"].tolist() == ["Bob"]


def test_query_df_is_cached_until_db_changes(test_db):
    sql = "SELECT COUNT(*) AS n FROM games"
    assert common.query_df(sql)["n"][0] == 4

    # Change the data *without* touching the file's mtime: the cached answer is served.
    before = os.path.getmtime(test_db)
    with sqlite3.connect(test_db) as conn:
        conn.execute("INSERT INTO games (game_number) VALUES (99)")
    os.utime(test_db, (before, before))
    assert common.query_df(sql)["n"][0] == 4

    # Once the file's mtime moves (as it does on any real write), the query re-runs.
    os.utime(test_db, (before + 5, before + 5))
    assert common.query_df(sql)["n"][0] == 5
