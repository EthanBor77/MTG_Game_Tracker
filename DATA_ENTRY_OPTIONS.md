# Upgrading game logging: the options

Notes from Dec 2026, for deciding later. No decision has been made yet.

## The problem

Getting a game into the tracker takes too long today:

1. Run `data_entry.py`. Logging one 4-player game takes about 13 prompts: date, player count, first blood turn, end turn, win condition, then a text search and an ID pick for every player and every deck, plus a "did they win?" for each.
2. Any deck that isn't in the database yet has to be added first, from a different menu: search for the owner, pick an ID, type the name, type a WUBRG string. **This is the slowest part.** New decks can't be avoided, but adding them can be faster.
3. Commit and push `mtg_stats.db` so the live site gets the new games.

## Requirements

- **Free.**
- **Easy to set up**, and **little or no upkeep** afterwards.
- Works on **both computers** (Windows and Linux).
- Fits with how the live site works: Streamlit Cloud serves `master`, and every push redeploys it.

### A constraint every option has to deal with

`mtg_stats.db` is one binary file, and git can't merge two versions of it. If you log games on Windows and Linux without syncing in between, one computer's games will be lost when you push. Every option that keeps the `.db` in git still needs a **pull before logging, push after** routine. Only the hosted-database option (C) removes this rule.

---

## The options

### A. Local data-entry app (Streamlit) ⭐ current favorite

A separate app, `admin.py`, run on your own computer with `streamlit run admin.py`. It opens in the browser, writes to the local `mtg_stats.db`, and combines `data_entry.py` and the useful parts of `db_manager.py`. It is **not** added to the live site.

- **Add Deck:** pick the owner from a dropdown, tick W/U/B/R/G/Colorless boxes (no typing color strings), and add several decks in a row.
- **Log Game:** one form. The date defaults to today, there's one row per player with dropdowns you can type into, the player's own decks are listed first, and you pick the winner with a radio button (or choose "Draw"). Seat order is the row order.
- **Add a missing deck without leaving the game form.**
- **Back up now** button, taken from `db_manager.py`.
- Optional **Pull / Push** buttons, so switching computers becomes: open the app, Pull, log games, Push.

| Pros | Cons |
|---|---|
| No new installs or services. Streamlit is already in `requirements.txt` | Still needs a computer with the repo, so you can't log from your phone |
| Same on Windows and Linux | The `.db` still goes through git (Pull/Push buttons make this one click) |
| Reuses `common.py` and the existing rules (WUBRG order, one winner, `game_number`) | Some code to build and test, though the test setup already supports it (`AppTest`) |
| Can be tested like the other pages | |
| Can be built one page at a time | |

**Setup:** none. **Upkeep:** none.

### B. Faster command line

Keep a terminal tool, but take a whole game on one line:

```
2026-12-20 | fb 3 | end 9 | combo | Ethan:Atraxa*, Sam:Krenko, Jo:Edgar, Max:Yuriko
```

Names are matched loosely, `*` marks the winner, and you confirm before it saves. You can paste several games at once, and it can push for you.

| Pros | Cons |
|---|---|
| Fastest to build | You have to remember the format |
| No setup or upkeep | Adding decks stays text-based, and that's the slowest part |
| Good for entering a backlog of games | A typo in a name means a correction step |

### C. Form on the live site with a hosted database

A password-protected "Log Game" page on the live site, so you can log from anywhere, including your phone. Streamlit Cloud doesn't keep files it writes, so the data would have to move to a hosted database: **Turso** (hosted SQLite, closest to today) or **Supabase** (Postgres).

| Pros | Cons |
|---|---|
| Log from your phone at the table | Moves your data to an outside service, which needs an account, keys and a migration |
| No git step and no two-computer sync problem | Free tiers can change or pause inactive projects |
| | The biggest rewrite. The tests are built around a local SQLite file |
| | More to manage, which goes against the "minimal management" requirement |

### D. Form on the live site that saves through GitHub

Like C, but you keep SQLite. When you submit, the page commits the updated `mtg_stats.db` to GitHub with a token stored in Streamlit's secrets, and the site redeploys.

| Pros | Cons |
|---|---|
| Log from your phone, no new database service | The token expires and has to be renewed (you can make it last a year or more) |
| No git step on your computers | Logging from the site while also logging on a computer can still overwrite games |
| | Every saved game triggers a redeploy, about a minute before it shows up |
| | A token that can write to your repo, stored in the cloud |

### E. Google Form → Google Sheet → import script

A phone-friendly Google Form with dropdowns. Responses go into a Sheet, and a script imports any new rows into `mtg_stats.db`.

| Pros | Cons |
|---|---|
| Very easy to fill in from your phone | Every new deck has to be added to the form's dropdown too, so deck adding gets **slower** |
| Free | Two places hold the data, which can disagree |
| | You still run the import and push the `.db` |

### F. Spreadsheet / CSV import

Enter games as rows in a spreadsheet, and a script imports the new ones.

| Pros | Cons |
|---|---|
| Good for batches and backfills | Typing exact player and deck names into cells is easy to get wrong |
| No services | Doesn't help with adding decks |

### G. Desktop app (tkinter)

A real window instead of a browser tab. tkinter comes with Python.

| Pros | Cons |
|---|---|
| Feels like an "app" | More code than Streamlit for the same forms, and it looks dated |
| No browser needed | Can't reuse Streamlit's testing; harder to test |
| | On Linux, tkinter sometimes needs a separate system package |

---

## Side-by-side

| | Setup | Upkeep | Faster deck adding | From phone | Fixes 2-computer sync | Build effort |
|---|---|---|---|---|---|---|
| **A. Local Streamlit app** | None | None | ✅ Yes | ❌ | Pull/Push buttons | Medium |
| B. Faster CLI | None | None | ⚠️ A little | ❌ | Can auto-push | Small |
| C. Site + hosted DB | Medium | Some | ✅ Yes | ✅ | ✅ Fully | Large |
| D. Site + GitHub save | Small | Token renewal | ✅ Yes | ✅ | ⚠️ Partly | Medium |
| E. Google Form | Small | Every new deck | ❌ Worse | ✅ | ❌ | Small |
| F. CSV import | None | None | ❌ | ❌ | ❌ | Small |
| G. tkinter app | None | None | ✅ Yes | ❌ | Pull/Push buttons | Medium–Large |

## Where this landed

Option **A** fits the requirements best: free, no setup, no upkeep, works on both computers, and it targets the real time sink, which is adding decks. If logging from a phone ever matters, **D** could be added on top of A later, because both keep SQLite.

### Still to decide before building A

1. Should the app have **Pull / Push** buttons, or keep doing git by hand?
2. Keep `data_entry.py` and `db_manager.py` as a fallback, or retire them once the app works? (Leaning: keep them for now.)

### Suggested build order for A

1. **Add Deck** page: owner dropdown, color checkboxes, add several in a row.
2. **Log Game** page, with "add a missing deck" inside it.
3. Backup button, then Pull/Push if wanted.
4. Rename and remove for decks and games, the rest of `data_entry.py`.
