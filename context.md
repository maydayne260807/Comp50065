# Project Context — CourtPulse Analytics (COMP50065)

> **Purpose:** Single source of truth describing the current state, architecture, files, database schema, DSA implementations, API endpoints, and design rules of this repository so any developer or future session can resume seamlessly.

---

## 1. Academic & Project Overview

- **Project Name:** CourtPulse Analytics — Basketball Sports Analytics & Tournament Scheduling App
- **Course:** COMP50065 – Data Structures and Algorithms (BUV / University of Staffordshire, Autumn 2026)
- **Assessment:** 100% Individual Practical Assessment Presentation (15-minute presentation + viva)
  - Slides must be **Microsoft PowerPoint (`.pptx`)**, named with the **Student Number**, with **no personal name** on slides, and **Harvard-style references**.
- **Domain:** Basketball (Sports Analytics)
- **Design Goal:** Target a solid **60–75%** on the COMP50065 rubric by keeping the codebase **compact, readable, and easy to defend line-by-line during the 15-minute viva**, while matching **100% of the submitted system architecture diagram** (including the `API GATEWAY` + `HTTP / REST JSON` layer).

---

## 2. Tech Stack & Local Environment

- **Language:** Python 3.15.2 (virtual environment at `Comp50065/.venv`)
- **UI Layer:** Streamlit + Plotly + Pandas + `httpx` (`app.py`, port `8501`)
- **API Gateway & Logic Layer:** FastAPI + Uvicorn + Pydantic (`api.py`, port `8000`)
- **Database:** PostgreSQL 17 (`courtpulse_db`, accessed via `psycopg[binary]`)
  - Local credentials are stored in `.env` (**gitignored** — never commit `.env`; template is in `.env.example`).
- **Testing:** `pytest` (`tests/test_dsa.py`, configured via `pytest.ini`)

---

## 3. System Architecture (Matches Submitted Diagram 100%)

```mermaid
flowchart TB
    UI["USER INTERFACE LAYER<br/>Streamlit + Plotly App (app.py)"]
    GW{{"API GATEWAY<br/>FastAPI (api.py)"}}
    AUTH["Authentication Service<br/>SimpleHashMap O(1)"]
    ENGINE["CORE ANALYTICS ENGINE<br/>Rolling Stats | Leaderboard | Scheduler"]
    DB[("PostgreSQL 17<br/>users, teams, players, game_stats")]
    CACHE[("LRU Cache Service<br/>Hash Map + Doubly Linked List")]

    UI <-->|"HTTP / REST JSON (httpx)"| GW
    GW <-->|"Verify Token"| AUTH
    GW <-->|"Route Requests"| ENGINE
    ENGINE <-->|"Read / Write"| DB
    ENGINE <-->|"Fast Cache Lookup"| CACHE
```

- `app.py` is strictly the **UI Layer**: it does **not** import `db.py` or `dsa/` directly; all operations travel over `HTTP / REST JSON` (`httpx`) to `api.py` with `Authorization: Bearer <token>`.
- `api.py` enforces `verify_token()` via `SimpleHashMap` (`O(1)` average) on all protected routes, coordinates `LRUCache` (`O(1)`), invokes the custom DSA modules, and reads/writes PostgreSQL via `db.py`.

---

## 4. Repository File Map

| Path | Role |
| :--- | :--- |
| `run.py` | One-command launcher starting FastAPI (`127.0.0.1:8000`) and Streamlit (`localhost:8501`) |
| `api.py` | FastAPI API Gateway, `verify_token()` Bearer auth, Core Analytics Engine routes, LRU Cache & speed test |
| `app.py` | Streamlit + Plotly Web App UI (Login/Register gate + 3 basketball tabs) communicating via `httpx` |
| `db.py` | PostgreSQL 17 connection, 4-table DDL, salted SHA-256 auth queries, basketball CRUD & deterministic seeder |
| `dsa/hash_map.py` | `SimpleHashMap` (Separate Chaining + polynomial rolling hash) for `O(1)` session token verification |
| `dsa/lru_cache.py` | `LRUCache` (Hash Map + sentinel Doubly Linked List) for `O(1)` `get`, `put`, and LRU eviction (`capacity=20`) |
| `dsa/segment_tree.py` | `lower_bound`, `upper_bound`, `find_date_range` (Binary Search) + Iterative `StatsSegmentTree` + `linear_range_query` |
| `dsa/min_max_heap.py` | `MinMaxHeap` (Atkinson et al., 1986) for `O(1)` `peek_min`/`peek_max` and dual `get_top_k`/`get_bottom_k` |
| `dsa/scheduler.py` | `generate_round_robin_schedule` (Backtracking for 4 or 6 teams, zero same-round conflicts) + `validate_schedule` |
| `tests/test_dsa.py` | Unit tests covering all 5 custom DSA modules |
| `docs/PROJECT_SUMMARY.md` | Concise Viva guide: architecture diagram, Big-O table, justifications, 2–3 min demo script & Harvard references |
| `README.md` | Quick-start setup and run instructions |
| `PROJECT_PLAN.md` | Original early full-scale planning blueprint *(historical reference; actual simplified implementation follows `context.md` & `docs/PROJECT_SUMMARY.md`)* |
| `.streamlit/config.toml` | Dark basketball theme (`#F97316` primary / `#0F172A` background) |
| `.env` / `.env.example` | PostgreSQL connection variables (`.env` is gitignored) |
| `requirements.txt` | Project Python dependencies (`fastapi`, `uvicorn`, `httpx`, `streamlit`, `plotly`, `pandas`, `psycopg[binary]`, `python-dotenv`, `pytest`) |

---

## 5. PostgreSQL 17 Database Schema (`courtpulse_db`)

4 normalized tables created and seeded automatically by `db.init_and_seed_db()`:

1. **`users`** (`id`, `username` UNIQUE, `password_hash`, `role`) — salted SHA-256 password hashes.
   - Seeded demo accounts: `coach / coach123` (`COACH`) and `admin / admin123` (`ADMIN`).
2. **`teams`** (`id`, `name` UNIQUE, `abbreviation` UNIQUE) — 6 basketball teams (`SKY`, `BHH`, `CLB`, `PAC`, `DEN`, `MIA`).
3. **`players`** (`id`, `team_id` FK, `full_name`, `position` CHECK `PG/SG/SF/PF/C`) — 30 players (5 per team).
4. **`game_stats`** (`id`, `player_id` FK, `game_date`, `opponent`, `points`, `rebounds`, `assists`) — 300 chronological game logs (10 per player), indexed on `(player_id, game_date)`.

---

## 6. Core DSA Modules & Complexity

| Module | File | Data Structure / Algorithm | Time Complexity | Space Complexity |
| :--- | :--- | :--- | :--- | :---: |
| **Auth Service** | `dsa/hash_map.py` | `SimpleHashMap` (Separate Chaining) | Avg $O(1)$ / Worst $O(N)$ | $O(N + M)$ |
| **Cache Service** | `dsa/lru_cache.py` | `LRUCache` (Hash Map + Doubly Linked List) | $O(1)$ `get` / `put` / `evict` | $O(\text{capacity})$ |
| **Rolling Stats** | `dsa/segment_tree.py` | Binary Search + Iterative `StatsSegmentTree` | Build $O(N)$, Query/Update $O(\log N)$ | $O(N)$ |
| **Leaderboard** | `dsa/min_max_heap.py` | `MinMaxHeap` | Build $O(N)$, Peek $O(1)$, Top/Bottom-K $O(K \log N)$ | $O(N)$ |
| **Scheduler** | `dsa/scheduler.py` | Backtracking Round-Robin | Worst $O(R^M)$ | $O(M + R \cdot T)$ |

---

## 7. REST JSON API Contract (`api.py`)

- **Public:** `GET /health`, `POST /auth/login`, `POST /auth/register`
- **Protected (`Authorization: Bearer <token>`):**
  - `POST /auth/logout` — remove token from `SimpleHashMap`
  - `GET /teams`, `GET /players` — list teams & roster from PostgreSQL
  - `POST /games` — insert new box-score into PostgreSQL & clear stale `LRUCache`
  - `GET /analytics/rolling-stats` — Binary Search + Segment Tree + `LRUCache` (`HIT`/`MISS`)
  - `GET /analytics/leaderboard` — `MinMaxHeap` Top-K & Bottom-K + `LRUCache` (`HIT`/`MISS`)
  - `POST /analytics/schedule` — Backtracking round-robin generator (`num_teams`: 4 or 6)
  - `GET /analytics/speed-test` — live 200-query timing comparison (`Segment Tree` vs `Linear Scan` up to $N = 20{,}000$)
  - `GET /cache/metrics`, `POST /cache/clear` — live LRU Cache (`MRU -> LRU`) & Auth HashMap diagnostics

---

## 8. Commands & Verification Status

Run from `c:\Users\Admin\Desktop\sport analysist\Comp50065`:

```powershell
# Run unit tests (5/5 passing)
.\.venv\Scripts\pytest.exe -v

# Re-seed PostgreSQL 17 (optional — auto-initializes on startup)
.\.venv\Scripts\python.exe db.py

# Launch API Gateway (:8000) + Streamlit App (:8501)
.\.venv\Scripts\python.exe run.py
```

**Last Verified Status:**
- PostgreSQL 17 (`courtpulse_db`) initialized and seeded: `{'users': 2, 'teams': 6, 'players': 30, 'game_stats': 300}`.
- `pytest -v`: **5/5 passed in 0.04s**.
- End-to-end API Gateway smoke test against PostgreSQL 17 passed (`POST /auth/login` -> `rolling-stats` `MISS -> HIT` -> `leaderboard` `MinMaxHeap` -> `schedule` 15 valid fixtures).

---

## 9. Rules & Guardrails for Future Changes

1. **Keep it simple & viva-friendly:** Avoid adding unnecessary abstraction layers, frameworks, or extra database tables unless explicitly requested.
2. **Preserve the API Gateway boundary:** Keep `app.py` talking to `api.py` over `HTTP / REST JSON` so the implementation stays 100% aligned with the submitted architecture diagram.
3. **Protect secrets:** Never hardcode PostgreSQL credentials in tracked files or commit `.env`.
4. **Pure Python DSA:** Keep all 5 core data structures/algorithms inside `dsa/` implemented cleanly from scratch.
