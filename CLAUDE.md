# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A Streamlit dashboard plus CLI tools for tracking a Magic: The Gathering **Commander** playgroup's games. The database file `mtg_stats.db` **is committed to git**. Deployment is Streamlit Community Cloud, which serves straight from GitHub's `master` branch, so **every push to `master` redeploys the live site**, and pushing a changed `.db` is how new games reach it. Most commits in the history are just `mtg_stats.db` updates.

## Where we left off (last session: 2026-12-22)

- Roadmap steps 1 (Foundations) and 2a (pytest suite) are **done and committed** (`c026fd8`). All 58 tests pass.
- Step 2b (git branches) was **dropped by the user's choice**: everything stays on `master`. It's a for-fun project for friends with no other reviewers. Don't suggest branches again.
- Step 3 (web data entry with a hosted DB) was **skipped**. The user still wants faster data entry, which is now step 3 in its new form. **It's paused**: the user said "come back to this later." The options and the open questions are in [`DATA_ENTRY_OPTIONS.md`](DATA_ENTRY_OPTIONS.md). Don't start building until the user picks it up again.
- The user likes to take it slow: explain, then do one small step at a time.
- Because pushes to `master` go live, run `python -m pytest` before suggesting a commit message for code changes.
- The user works on two machines: this Windows one and a Linux one. `mtg_stats.db` can't be merged by git, so remind them to pull before logging games on the other machine.

## Working with the user

- Make one small, verified change at a time, and say what changed visibly versus what is only internal.
- The user handles git. When work is ready, suggest a short commit message only; don't write out add/commit/push commands. Do mention anything about a push that matters: a `.db` change, or the live redeploy.
- Ask before writing to `mtg_stats.db`, and make a backup first (see "Working with the data").

## Commands

Run commands from this directory (the git root). The database path in `common.py` is absolute (built from the file's own location), so the scripts find `mtg_stats.db` from any folder. `db_manager.py` still resolves its `.sql` inputs and backup output relative to the current folder.

```powershell
# Windows: use Python 3.13. Python 3.15 is the system default here, but the pinned numpy/pandas have no 3.15 wheels.
py -3.13 -m venv venv; .\venv\Scripts\activate         # Linux: python3 -m venv venv; source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py          # dashboard at http://localhost:8501
python data_entry.py          # interactive CLI: add players/decks, log/remove games
python db_manager.py          # admin menu: backups, migrations, nuke
```

- If PowerShell blocks `activate`, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.
- `.streamlit/config.toml` sets `runOnSave = false` and `fileWatcherType = "none"`. After editing code, restart Streamlit or press "Rerun" in the browser.
- `requirements.txt` is UTF-8. Don't regenerate it with PowerShell's `pip freeze > requirements.txt`: in Windows PowerShell 5.1 that writes UTF-16. Use `pip freeze | Out-File -Encoding utf8 requirements.txt`, or run it from Git Bash or cmd.
- On Windows, VS Code is opened on the **outer** `MTG_Game_Tracker` folder, which is not in git. Its `.vscode/settings.json` points the editor at `MTG_Game_Tracker\venv` and adds the inner folder to the import paths. If imports show "could not be resolved", the editor isn't using the venv; the code is fine.

### Tests

```powershell
pip install -r requirements-dev.txt                    # pytest; kept out of requirements.txt so Streamlit Cloud doesn't install it
python -m pytest                                       # whole suite (~4 s)
python -m pytest tests/test_pages.py                   # one file
python -m pytest tests/test_pages.py::test_leaderboard_win_rates_count_draws_as_games   # one test
python -m pytest -k colorless                          # by name match
```

- **`tests/conftest.py`'s `test_db` fixture** builds a small seeded DB in a temp folder for each test. It copies the schema from the real DB, so new columns are picked up automatically. It also points `common.DB_NAME` at the temp DB and clears the `query_df` cache. The docstring at the top lists the seed games and their expected win rates. Tests that use this fixture never touch `mtg_stats.db`.
- **`test_pages.py`** renders each page with `streamlit.testing.v1.AppTest` (through `app.py` + `switch_page`) and checks the displayed numbers. After any refactor, this file is the check that what users see hasn't changed.
- **`test_data_entry.py`** drives the `input()`-based CLI functions by monkeypatching `builtins.input` with a list of answers.
- **`test_real_data.py`** runs read-only integrity checks on the **real** `mtg_stats.db` (opened with `mode=ro`). A failure here means the data has a problem (e.g. two winners in one game), not the code. Don't "fix" these tests by loosening them; report the bad rows to the user.
- To record a known bug before fixing it, use `@pytest.mark.xfail(strict=True, reason=...)`. Once the bug is fixed the test passes, strict mode reports that as a failure, and you remove the marker.
- No linter is configured. `python -m pyflakes .` (installed in the Windows venv, not in requirements) has been used for quick checks.

### Line endings (Windows checkout)

Files are **CRLF** in the working tree (`core.autocrlf=true`). Python's `pathlib.write_text` and `sed -i` from Git Bash can silently rewrite them as LF, and then git shows every line of the file as changed. After any scripted edit, check with `git diff --stat`. Convert back by replacing `\n` with `\r\n` in the bytes.

## Architecture

**Two separate halves that share only the SQLite file:**

1. **Writes**: `data_entry.py` (day-to-day logging) and `db_manager.py` (one-off schema migrations and maintenance) are interactive `input()`-driven menus. Never run their write options yourself. Wait for the user to run them. Read-only options such as "View Recent" are fine to smoke-test by piping input (e.g. `"5`n9" | python data_entry.py`).
2. **Reads**: `app.py` registers the pages with `st.navigation([...])`. Each file in `pages/` is a standalone script that runs SQL through **`common.query_df(sql, params)`** and renders the results. `query_df` is wrapped in `st.cache_data`. Its cache key is the SQL, the params, the DB path and the DB file's last-modified time, so a write from `data_entry.py` shows up on the next rerun without restarting Streamlit. Pages should not open their own connections.
   - **`common.py`** holds the shared pieces for the pages and both CLI scripts: `get_connection()`/`DB_NAME`, `query_df()`, `win_rate()` and the WUBRG constants (`WUBRG`, `COLOR_NAMES`, `WUBRG_ORDER`, `COLOR_HEX`). Use these instead of re-defining them. It imports streamlit, including for the CLI scripts. It quiets Streamlit's "No runtime found" log when it isn't running under `streamlit run`.
   - Pages import it as `from common import ...`. That works because `streamlit run app.py` puts the app folder on `sys.path`. Tests add it themselves in `conftest.py`.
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
- **One winner per game at most.** A game where every `is_winner = 0` is a draw. Win rate is always `SUM(is_winner) / COUNT(participants)`, so draws count as games played.
- `turn_order` is seat position (1 goes first). Pod Analytics uses it.
- `participants.player_id` is whoever **piloted** the deck. `decks.player_id` is the **owner**. These can differ.
- **Color identity** is a string in strict **WUBRG order** with each letter at most once (e.g. `WUB`, `URG`). `data_entry.format_wubrg` enforces this and rejects invalid or repeated letters. Colorless is stored two ways: `'C'` (current `data_entry`) or `''` (the old `backfill_deck_colors`). Code must treat both as "Colorless"; `color_stats.py` does. Any color chart must keep WUBRG ordering and use `COLOR_HEX`.
- `game_date` must be a `'YYYY-MM-DD'` string. A bare number sorts before every text date in SQLite, which put game #63 out of order on Player Trends until it was fixed.
- Foreign keys are declared but not enforced, because `PRAGMA foreign_keys` is never turned on. Deletes therefore remove `participants` rows by hand first (see `remove_game` and `remove_deck`).

## Improvement roadmap

Agreed with the user in Dec 2026. Work through it in order. Update the checkboxes as items land.

1. **Foundations** ✅
   - [x] Shared helpers moved into `common.py`
   - [x] Absolute DB path
   - [x] Fixed Fun Stats histogram crash (`st.container` → `st.expander`) and the `'C'` → "Colorless" label
   - [x] `st.cache_data` for page queries (`common.query_df`)
   - [x] Re-saved `requirements.txt` as UTF-8 (it was UTF-16)
2. **Safety net** ✅
   - [x] `pytest` suite in `tests/` (see Tests above)
   - [-] ~~Git branches~~: dropped; the user wants everything on `master`
3. **Faster data entry** (paused; see [`DATA_ENTRY_OPTIONS.md`](DATA_ENTRY_OPTIONS.md))
   - [-] ~~Web form + hosted DB (Turso/Supabase)~~: skipped; too much setup and upkeep for the user
   - [ ] Pick an option. The favorite is a **local Streamlit app (`admin.py`)** that combines `data_entry.py` and `db_manager.py`, run only on the user's computers and never added to `app.py`'s navigation. Adding decks is the user's biggest time sink. Two open questions: Pull/Push buttons? Keep the old CLI scripts?
   - Requirements: free, easy setup, minimal upkeep, works on both computers (Windows + Linux).
4. **Features** from `future_Ideas.txt` (the user's wishlist, e.g. win rate over the last X days, deck win-rate trend over time).

Known issues, not yet scheduled:
- Foreign keys are not enforced. `players.player_name` has no UNIQUE constraint, even though `add_player` catches `IntegrityError` as if it did.
- `db_manager.py` menu options 1–3 refer to `createDatabase.sql`, `input_old_data.sql` and `checkGames.sql`, none of which are in the repo, so those options do nothing.
- CLI scripts use `with sqlite3.connect(...) as conn`, which commits but never closes the connection.

Fixed data problems, for reference: game #63's date was the integer `2026`. It was set to `2026-03-03` on 2026-12-21 after a backup.

## Working with the data

- `mtg_stats.db` is live production data. Read it freely, preferably read-only (`sqlite3.connect("file:mtg_stats.db?mode=ro", uri=True)`; the `sqlite3` CLI is not installed).
- Before any write: get the user's approval, then copy the DB into `backups/` (gitignored; e.g. `backups/mtg_stats_before_<change>_<date>.db`). Use a guarded `UPDATE ... WHERE <id> AND <old value>`, check that `rowcount` matches what you expected, then run `python -m pytest`.
