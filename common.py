"""Shared helpers for the dashboard pages and CLI scripts."""
import logging
import os
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd
import streamlit as st
from streamlit import runtime

# The CLI scripts import this module but never use the cache; without this, importing it
# outside `streamlit run` logs a "No runtime found" warning above their menus.
if not runtime.exists():
    logging.getLogger("streamlit.runtime.caching.cache_data_api").setLevel(logging.ERROR)

# Absolute path next to this file, so scripts work from any working directory.
DB_NAME = str(Path(__file__).resolve().parent / "mtg_stats.db")

# --- MTG colors -------------------------------------------------------------
# Single-letter codes in canonical WUBRG order.
WUBRG = "WUBRG"
COLOR_NAMES = {"W": "White", "U": "Blue", "B": "Black", "R": "Red", "G": "Green"}
# Display names in canonical order, used to sort charts and tables.
WUBRG_ORDER = ["White", "Blue", "Black", "Red", "Green", "Colorless"]
# Chart colors for each display name.
COLOR_HEX = {
    "White": "#F7F2D8",
    "Blue": "#1D79C3",
    "Black": "#2F2F31",
    "Red": "#D33E36",
    "Green": "#3E8D5D",
    "Colorless": "#9FA4A9",
}


def get_connection():
    """Returns a standard sqlite3 connection to the stats database."""
    return sqlite3.connect(DB_NAME)


@st.cache_data(show_spinner=False)
def _cached_query(sql, params, db_path, db_mtime):
    # db_path and db_mtime are only part of the cache key: any write to the DB
    # (e.g. logging a game with data_entry.py) changes the mtime, so the next call re-queries.
    with closing(sqlite3.connect(db_path)) as conn:
        return pd.read_sql(sql, conn, params=params)


def query_df(sql, params=()):
    """Run a read-only query and return a DataFrame, cached until the DB file changes.
    Dashboard pages should use this instead of opening their own connection."""
    return _cached_query(sql, tuple(params), DB_NAME, os.path.getmtime(DB_NAME))


def win_rate(wins, games, decimals=2):
    """Win percentage (0-100) for pandas Series of wins and games, rounded."""
    return (wins / games * 100).round(decimals)
