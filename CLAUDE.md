# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A Streamlit dashboard plus CLI tools for tracking a Magic: The Gathering **Commander** playgroup's games. The database file `mtg_stats.db` **is committed to git**. Deployment is Streamlit Community Cloud, which serves straight from GitHub, so pushing a changed `.db` is how new games reach the live site. Most commits in the history are just `mtg_stats.db` updates.

## Commands

Run commands from this directory (the git root). The database path in `common.py` is absolute (built from the file's own location), so the scripts find `mtg_stats.db` from any folder. `db_manager.py` still resolves its `.sql` inputs and backup output relative to the current folder.

```powershell
py -3.13 -m venv venv; .\venv\Scripts\activate   # not 3.15: pinned numpy/pandas have no 3.15 wheels
pip install -r requirements.txt
streamlit run app.py          # dashboard at http://localhost:8501
python data_entry.py          # interactive CLI: add players/decks, log/remove games
python db_manager.py          # admin menu: backups, migrations, nuke
```

### Tests

```powershell
pip install -r requirements-dev.txt                    # pytest; kept out of requirements.txt so Streamlit Cloud doesn't install it
python -m pytest                                       # whole suite (~4 s)
python -m pytest tests/test_pages.py                   # one file
python -m pytest tests/test_pages.py::test_leaderboard_win_rates_count_draws_as_games   # one test
python -m pytest -k colorless                          # by name match
```

- **`tests/conftest.py`'s `test_db` fixture** builds a small seeded DB in a temp folder for each test. It copies the schema from the real DB, so new columns are picked up automatically. It also points `common.DB_NAME` at the temp DB and clears the `query_df` cache. The docstring at the top lists the seed games and their expected win rates. Tests that use this fixture never touch `mtg_stats.db`.
- **`test_pages.py`** renders each page with `streamlit.testing.v1.AppTest` (through `app.py` + `switch_page`) and checks the displayed numbers.
- **`test_data_entry.py`** drives the `input()`-based CLI functions by monkeypatching `builtins.input` with a list of answers.
- **`test_real_data.py`** runs read-only integrity checks on the **real** `mtg_stats.db` (opened with `mode=ro`). A failure here means the data has a problem (e.g. two winners in one game), not the code. Don't "fix" these tests by loosening them; report the bad rows to the user.
- To record a known bug before fixing it, use `@pytest.mark.xfail(strict=True, reason=...)`. Once the bug is fixed the test passes, strict mode reports that as a failure, and you remove the marker.
- No linter is configured. `python -m pyflakes .` (not installed by default) has been used for quick checks.
- `.streamlit/config.toml` sets `runOnSave = false` and `fileWatcherType = "none"`. After editing code, restart Streamlit or press "Rerun" in the browser.
- `requirements.txt` is UTF-8. Don't regenerate it with PowerShell's `pip freeze > requirements.txt`: in Windows PowerShell 5.1 that writes UTF-16. Use `pip freeze | Out-File -Encoding utf8 requirements.txt`, or run it from Git Bash or cmd.
- `db_manager.py` menu options 1–3 refer to `createDatabase.sql`, `input_old_data.sql` and `checkGames.sql`. None of those files are in the repo, so those options do nothing.

## Architecture

**Two separate halves that share only the SQLite file:**

1. **Writes**: `data_entry.py` (day-to-day logging) and `db_manager.py` (one-off schema migrations and maintenance) are interactive `input()`-driven menus. Never run them non-interactively. Wait for the user to run them.
2. **Reads**: `app.py` registers the pages with `st.navigation([...])`. Each file in `pages/` is a standalone script that runs SQL through **`common.query_df(sql, params)`** and renders the results. `query_df` is wrapped in `st.cache_data`. Its cache key includes the DB file's last-modified time, so a write from `data_entry.py` shows up on the next rerun without restarting Streamlit. Pages should not open their own connections.
   - **`common.py`** holds the shared pieces for the pages and both CLI scripts: `get_connection()`/`DB_NAME`, `win_rate()` and the WUBRG constants (`WUBRG`, `COLOR_NAMES`, `WUBRG_ORDER`, `COLOR_HEX`). Use these instead of re-defining them. Pages import it as `from common import ...`. That works because `streamlit run app.py` puts the app folder on `sys.path`. Tests that use `streamlit.testing.AppTest` must add the folder to `sys.path` themselves.
   - Win-rate rounding currently differs by page (kept as-is when it was moved into `common.py`): Leaderboard, Pod Analytics and Player Trends use 2 decimals; Deck Performance and Color Stats use 1.
   - `pages/app_logic.py` is the **home page** (Group Leaderboard), not a logic module.
   - A new page needs both a file in `pages/` **and** an `st.Page(...)` entry in the `st.navigation` list in `app.py`.

### Schema (`mtg_stats.db`)

```
players(player_id PK, player_name)
decks(deck_id PK, deck_name, player_id → players [owner], deck_colors TEXT)
games(game_id PK, game_date 'YYYY-MM-DD', first_blood_turn, end_turn, win_condition, game_number)
participants(participant_id PK, player_id, game_id, deck_id, is_winner 0/1, turn_order 1..N)
```

Non-obvious rules:
- **`game_id` vs `game_number`**: `game_id` is the internal autoincrement key. `game_number` is the display number shown to users, set to `MAX(game_number)+1` on insert. They differ because games were backfilled and renumbered. Removing a game uses `game_id`. The UI and anything users see should show `game_number`.
- **One winner per game at most.** A game where every `is_winner = 0` is a draw. Win rate is always `SUM(is_winner) / COUNT(participants)`.
- `turn_order` is seat position (1 goes first). Pod Analytics uses it.
- `participants.player_id` is whoever **piloted** the deck. `decks.player_id` is the **owner**. These can differ.
- **Color identity** is a string in strict **WUBRG order** (e.g. `WUB`, `URG`). Colorless is inconsistent: `data_entry.format_wubrg` stores `'C'`, but the old `backfill_deck_colors` stored `''`. Handle both. Any color chart must keep WUBRG ordering and the standard MTG color mapping.
- Foreign keys are declared but not enforced, because `PRAGMA foreign_keys` is never turned on. Deletes therefore remove `participants` rows by hand first (see `remove_game` and `remove_deck`).
- `players.player_name` has no UNIQUE constraint, despite the `IntegrityError` handling in `add_player`.

## Improvement roadmap

Agreed with the user in Dec 2026. Work through it in order, one small verified change at a time. Update the checkboxes as items land.

1. **Foundations**
   - [x] Shared helpers moved into `common.py`
   - [x] Absolute DB path
   - [x] Fixed Fun Stats histogram crash (`st.container` → `st.expander`) and the `'C'` → "Colorless" label
   - [x] `st.cache_data` for page queries (`common.query_df`)
   - [x] Re-saved `requirements.txt` as UTF-8 (it was UTF-16)
2. **Safety net**
   - [x] `pytest` suite in `tests/` (see Tests above)
   - [ ] Work on git branches instead of straight to `master` (pushing `master` redeploys the live site)
3. **Web data entry** (the user still has to decide): replace the CLI + commit-the-`.db` workflow with a password-protected Streamlit form. Streamlit Cloud's disk doesn't keep changes, so this likely means a hosted DB (Turso, Supabase, …).
4. **Features** from `future_Ideas.txt`

Known issues, not yet scheduled:
- Foreign keys are not enforced, and `player_name` is not UNIQUE
- `db_manager.py` options 1–3 refer to `.sql` files that aren't in the repo
- CLI scripts use `with sqlite3.connect(...) as conn`, which commits but never closes the connection

## Working with the data

- `mtg_stats.db` is live production data. Read it freely, e.g. `python -c "import sqlite3; ..."` (the `sqlite3` CLI is not installed). Before you write to it, make a backup with `db_manager.py` option 4 or a file copy, and get the user's approval.
- `future_Ideas.txt` is the user's feature backlog.
