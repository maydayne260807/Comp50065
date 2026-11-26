# CourtPulse Analytics — Basketball Sports Analytics & Tournament Scheduling Platform

**Module:** COMP50065 – Data Structures and Algorithms (BUV / University of Staffordshire)  
**Stack:** Python 3.11/3.12 · FastAPI (API Gateway) · Streamlit + Plotly (App UI) · PostgreSQL 16 (`psycopg3`)

---

## Architecture Overview

CourtPulse Analytics implements a layered software architecture where **every core data structure and algorithm is written from scratch in Pure Python** (`backend/dsa/`):

| Layer / Module | Component | Custom DSA Implementation | Time Complexity |
| :--- | :--- | :--- | :--- |
| **User Interface Layer** | Streamlit + Plotly App | Interactive Dashboards, Network Graph & 300-DPI PNG Export | — |
| **API Gateway** | FastAPI Middleware | Bearer Token verification & request routing | $O(1)$ avg |
| **Authentication Service** | `backend/services/auth_service.py` | `CustomHashMap` (Separate Chaining + FNV-1a + Dynamic Rehashing) | $O(1)$ avg |
| **Rolling Stats & Range Module** | `backend/services/rolling_stats_service.py` | `DateRangeBinarySearch` + Iterative `StatsSegmentTree` | $O(\log N)$ query & update |
| **Leaderboard & Top-K Module** | `backend/services/leaderboard_service.py` | `MinMaxHeap` (Atkinson et al. 1986) | $O(1)$ peek, $O(K \log N)$ dual extract |
| **Schedule & Matchup Graph Module** | `backend/services/schedule_graph_service.py` | `BacktrackingScheduler` (MRV + Forward Checking) + `MatchupGraph` (BFS) | Pruned CSP / $O(V + E)$ BFS |
| **Cache Service** | `backend/dsa/lru_cache.py` | `LRUCache` (`CustomHashMap` + `DoublyLinkedList`) | $O(1)$ get / put / evict |
| **Persistent Database** | `backend/db/` | PostgreSQL 16 (7 normalized basketball tables + B-Tree indexes) | Indexed SQL |

---

## Quick Start (Windows / macOS / Linux)

### 1. Prerequisites
- **Python 3.11 or 3.12** (with `Add to PATH` enabled on Windows)
- **PostgreSQL 16** (installed locally **or** via Docker Desktop)

### 2. Start PostgreSQL 16
- **Option A (Docker):**
  ```powershell
  docker compose up -d
  ```
- **Option B (Local PostgreSQL 16):**
  Create a database named `courtpulse_db` in pgAdmin or `psql`:
  ```sql
  CREATE DATABASE courtpulse_db;
  ```

### 3. Configure Environment & Install Dependencies
```powershell
copy .env.example .env
# Edit .env if your PostgreSQL password differs from 'postgres'

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 4. Seed the Basketball Database (Optional — auto-runs on API startup)
```powershell
python -m backend.db.seed_data
```
Creates 12 basketball teams, 12 arenas, 144 players, 132 completed games, ~2,640 box-score records, and 3 demo accounts (`coach/coach123`, `analyst/analyst123`, `admin/admin123`).

### 5. Launch the Application (API Gateway + Streamlit UI)
```powershell
python run_app.py
```
- **Streamlit + Plotly App UI:** `http://localhost:8501`
- **FastAPI API Gateway Swagger Docs:** `http://127.0.0.1:8000/docs`

---

## Running Tests & Empirical Benchmarks

```powershell
# Run full unit & integration test suite
pytest -v

# Run standalone empirical Big-O benchmarks and export CSV + 300-DPI Plotly PNG charts
python -m tests.benchmark.run_benchmarks
```

Exported benchmark evidence is saved to `docs/test-evidence/`.

---

## Supporting Documentation
- [PROJECT_PLAN.md](PROJECT_PLAN.md) — Complete system design, ERD, API contract, and phased roadmap
- [docs/algorithms/DSA_COMPLEXITY_AND_PSEUDOCODE.md](docs/algorithms/DSA_COMPLEXITY_AND_PSEUDOCODE.md) — Formal pseudocode, Big-O derivations, justifications, and Harvard references
- [docs/presentation/PRESENTATION_OUTLINE_AND_VIVA_QA.md](docs/presentation/PRESENTATION_OUTLINE_AND_VIVA_QA.md) — 15-minute presentation structure and viva Q&A guide
