"""Shared helpers for the dashboard pages and CLI scripts."""
import sqlite3
from pathlib import Path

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


def win_rate(wins, games, decimals=2):
    """Win percentage (0-100) for pandas Series of wins and games, rounded."""
    return (wins / games * 100).round(decimals)
