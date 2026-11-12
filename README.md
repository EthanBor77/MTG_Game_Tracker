# MTG Commander Game Tracker

A local stats tracker and Streamlit web dashboard built for Magic The Gathering playgroups. This site keeps track of match history, player performance, individual deck win rates, color presence metas, and session analytics.

---

## Features

- **Interactive Streamlit Dashboard:**
  - **Group Analytics:** Meta-wide individual color frequencies sorted in strict WUBRG order, color win rates, and a deep-dive treemap of popular deck color identities.
  - **Player Analytics:** Personal color distributions via customized donut charts and individualized performance dataframes.
  - **Deck Performance:** High-level player metrics (total games logged, decks owned vs. played) paired with detailed win rate tables.
- **Command-Line Data Entry (`data_entry.py`):**
  - Frictionless interactive script to register players and manage decks.
  - **Strict Color Validation:** Enforces proper WUBRG positioning and blocks invalid color identity keys.
  - **Match Logging:** Supports dynamic player counts (3–6+ players), first-blood turns, win conditions, and turn-order tracking.
  - **Management Utilities:** Safely rename decks, remove misinput decks, or roll back incorrect game entries using internal database IDs.
- **Local SQLite Storage:** Lightweight `mtg_stats.db` database for fast execution and complete offline utility.

---

## Project Structure

```text
mtg_game_tracker/
│
├── app.py                # Main multi-page Streamlit application entry point
├── data_entry.py         # CLI tool for logging matches, players, and decks
├── mtg_stats.db          # SQLite database storing the playgroup's data
└── pages/
    ├── color_stats.py    # Group & Player color analytics dashboard
    └── deck_stats.py     # Individual player deck performance metrics
```

---

# Tech Stack, Programs & Tools

This project was built using a lightweight, modern Python data stack designed for local execution and seamless web deployment:

- **Language:**
  - **Python (3.10+)** – Core programming language used for database interaction, script automation, and web application logic.
- **Web Framework & UI:**
  - **Streamlit** – Powers the multi-page web dashboard (`app.py` and `pages/`), enabling reactive UI components, sidebar/page navigation, metric cards, and layout grids with zero traditional HTML/CSS overhead.
- **Data Processing & Analysis:**
  - **Pandas** – Used for data transformation, grouping participants, aggregating game win rates, and formatting tabular outputs.
- **Data Visualization:**
  - **Plotly (Express & Graph Objects)** – Powers interactive charts (meta-wide color frequency bar charts, player win-rate breakdowns, custom donut distributions, and tree-maps) with strict WUBRG color mapping.
- **Database & Storage:**
  - **SQLite (`sqlite3`)** – Embedded, zero-configuration relational database storing games, players, decks, and participant records in `mtg_stats.db`.
- **Version Control & Deployment:**
  - **Git & GitHub** – Source code management, version control, and repository hosting.
  - **Streamlit Community Cloud** – Cloud hosting platform used to deploy and render the live web app directly from GitHub.
