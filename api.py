"""FastAPI API Gateway + Core Analytics Engine (HTTP / REST JSON).

Architecture mapping:
- API Gateway:      FastAPI routes + verify_token() Bearer check
- Auth Service:     SimpleHashMap (O(1) token verification)
- Analytics Engine: Segment Tree + Binary Search, Min-Max Heap, Backtracking
- Storage Layer:    PostgreSQL 17 (db.py) + LRUCache (Hash Map + Doubly Linked List)
"""

from __future__ import annotations

import random
import secrets
import time
from contextlib import asynccontextmanager
from datetime import date
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import db
from dsa.hash_map import SimpleHashMap
from dsa.lru_cache import LRUCache
from dsa.min_max_heap import MinMaxHeap
from dsa.scheduler import generate_round_robin_schedule, validate_schedule
from dsa.segment_tree import StatsSegmentTree, find_date_range, linear_range_query

# In-memory DSA services
sessions = SimpleHashMap(capacity=32)  # Authentication Service -> Hash Map
cache = LRUCache(capacity=20)          # Cache Service -> Hash Map + Doubly Linked List


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init_and_seed_db(reset=False)
    yield


app = FastAPI(title="CourtPulse API Gateway", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ------------------------------------------------------------------
# API Gateway: Token Verification (O(1) via SimpleHashMap)
# ------------------------------------------------------------------
def verify_token(authorization: str = Header(default="")) -> dict[str, Any]:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token")
    token = authorization[7:].strip()
    user = sessions.get(token)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return {"token": token, **user}


# ------------------------------------------------------------------
# Request Models
# ------------------------------------------------------------------
class AuthPayload(BaseModel):
    username: str
    password: str
    role: str = "COACH"


class NewGamePayload(BaseModel):
    player_id: int
    game_date: date
    opponent: str
    points: int
    rebounds: int
    assists: int


class SchedulePayload(BaseModel):
    num_teams: int = 6
    start_date: date = date(2026, 3, 1)
    rest_days: int = 2


# ------------------------------------------------------------------
# Health & Authentication Service Routes
# ------------------------------------------------------------------
@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "CourtPulse API Gateway"}


@app.post("/auth/login")
def login(payload: AuthPayload) -> dict[str, Any]:
    user = db.authenticate_user(payload.username, payload.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    token = f"tok_{secrets.token_hex(12)}"
    sessions.put(token, user)
    return {"access_token": token, "user": user}


@app.post("/auth/register")
def register(payload: AuthPayload) -> dict[str, Any]:
    try:
        user = db.register_user(payload.username, payload.password, payload.role)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    token = f"tok_{secrets.token_hex(12)}"
    sessions.put(token, user)
    return {"access_token": token, "user": user}


@app.post("/auth/logout")
def logout(current: dict[str, Any] = Depends(verify_token)) -> dict[str, bool]:
    sessions.delete(current["token"])
    return {"logged_out": True}


# ------------------------------------------------------------------
# Core Data Endpoints (Protected by API Gateway)
# ------------------------------------------------------------------
@app.get("/teams")
def list_teams(_user: dict[str, Any] = Depends(verify_token)) -> list[dict[str, Any]]:
    return db.get_teams()


@app.get("/players")
def list_players(_user: dict[str, Any] = Depends(verify_token)) -> list[dict[str, Any]]:
    return db.get_players()


@app.post("/games")
def add_game(payload: NewGamePayload, _user: dict[str, Any] = Depends(verify_token)) -> dict[str, str]:
    db.add_game_stat(
        payload.player_id,
        payload.game_date,
        payload.opponent,
        payload.points,
        payload.rebounds,
        payload.assists,
    )
    cache.clear()  # Invalidate stale cache after PostgreSQL write
    return {"status": "saved", "cache": "cleared"}


# ------------------------------------------------------------------
# Core Analytics Engine Endpoints (3 DSA Modules + LRU Cache)
# ------------------------------------------------------------------
@app.get("/analytics/rolling-stats")
def rolling_stats(
    player_id: int,
    metric: str = "points",
    window: int | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    _user: dict[str, Any] = Depends(verify_token),
) -> dict[str, Any]:
    if metric not in ("points", "rebounds", "assists"):
        raise HTTPException(status_code=400, detail="Unsupported metric")

    cache_key = f"stats:{player_id}:{metric}:{window}:{start_date}:{end_date}"
    cached = cache.get(cache_key)
    if cached is not None:
        return {**cached, "cache_status": "HIT", "cache_key": cache_key}

    games = db.get_player_games(player_id)
    if not games:
        return {"games_matched": 0, "summary": None, "series": [], "cache_status": "MISS", "cache_key": cache_key}

    dates = [g["game_date"] for g in games]
    if window is not None:
        left, right = max(0, len(games) - window), len(games) - 1
    elif start_date is not None and end_date is not None:
        bounds = find_date_range(dates, start_date, end_date)
        if bounds is None:
            return {"games_matched": 0, "summary": None, "series": [], "cache_status": "MISS", "cache_key": cache_key}
        left, right = bounds
    else:
        left, right = 0, len(games) - 1

    values = [float(g[metric]) for g in games]
    tree = StatsSegmentTree(values)
    agg = tree.query(left, right)

    series = [{**g, "game_date": str(g["game_date"])} for g in games[left : right + 1]]
    result = {
        "games_matched": agg.count,
        "summary": {
            "count": agg.count,
            "total": agg.total,
            "average": agg.average,
            "max": agg.max_val,
            "min": agg.min_val,
        },
        "series": series,
        "min_date": str(dates[0]),
        "max_date": str(dates[-1]),
        "total_games": len(games),
    }
    cache.put(cache_key, result)
    return {**result, "cache_status": "MISS", "cache_key": cache_key}


@app.get("/analytics/leaderboard")
def leaderboard(
    metric: str = "points",
    position: str = "ALL",
    k: int = 5,
    _user: dict[str, Any] = Depends(verify_token),
) -> dict[str, Any]:
    if metric not in ("points", "rebounds", "assists"):
        raise HTTPException(status_code=400, detail="Unsupported metric")

    cache_key = f"leaderboard:{metric}:{position}:{k}"
    cached = cache.get(cache_key)
    if cached is not None:
        return {**cached, "cache_status": "HIT", "cache_key": cache_key}

    rows = db.get_player_averages(position=position)
    heap = MinMaxHeap(rows, key=lambda r: (r[metric], r["player_id"]))
    result = {
        "top_k": heap.get_top_k(k),
        "bottom_k": heap.get_bottom_k(k),
        "peek_max": heap.peek_max() if len(heap) else None,
        "peek_min": heap.peek_min() if len(heap) else None,
    }
    cache.put(cache_key, result)
    return {**result, "cache_status": "MISS", "cache_key": cache_key}


@app.post("/analytics/schedule")
def generate_schedule(
    payload: SchedulePayload, _user: dict[str, Any] = Depends(verify_token)
) -> dict[str, Any]:
    teams = db.get_teams()
    if payload.num_teams not in (4, 6) or payload.num_teams > len(teams):
        raise HTTPException(status_code=400, detail="Choose 4 or 6 teams")
    selected = [f"{t['abbreviation']} ({t['name']})" for t in teams[: payload.num_teams]]
    result = generate_round_robin_schedule(selected, payload.start_date, payload.rest_days)
    fixtures = result["fixtures"]
    return {
        "success": result["success"],
        "nodes_explored": result["nodes_explored"],
        "valid": validate_schedule(fixtures),
        "fixtures": fixtures,
    }


@app.get("/analytics/speed-test")
def speed_test(_user: dict[str, Any] = Depends(verify_token)) -> list[dict[str, Any]]:
    rng = random.Random(42)
    rows: list[dict[str, Any]] = []
    for n in [100, 1_000, 5_000, 20_000]:
        arr = [float(rng.randint(5, 45)) for _ in range(n)]
        queries = [(rng.randint(0, n // 3), rng.randint(2 * n // 3, n - 1)) for _ in range(200)]

        tree = StatsSegmentTree(arr)
        t0 = time.perf_counter()
        for l, r in queries:
            tree.query(l, r)
        seg_ms = round((time.perf_counter() - t0) * 1000, 3)

        t1 = time.perf_counter()
        for l, r in queries:
            linear_range_query(arr, l, r)
        lin_ms = round((time.perf_counter() - t1) * 1000, 3)

        rows.append({"Dataset Size (N)": n, "Segment Tree (ms)": seg_ms, "Linear Scan (ms)": lin_ms})
    return rows


# ------------------------------------------------------------------
# Cache & Auth HashMap Diagnostics
# ------------------------------------------------------------------
@app.get("/cache/metrics")
def cache_metrics(_user: dict[str, Any] = Depends(verify_token)) -> dict[str, Any]:
    return {
        "size": len(cache),
        "capacity": cache.capacity,
        "hits": cache.hits,
        "misses": cache.misses,
        "hit_rate": cache.hit_rate(),
        "evictions": cache.evictions,
        "keys_mru_to_lru": cache.keys_mru_to_lru(),
        "auth_active_sessions": len(sessions),
        "auth_load_factor": sessions.load_factor(),
    }


@app.post("/cache/clear")
def clear_cache(_user: dict[str, Any] = Depends(verify_token)) -> dict[str, str]:
    cache.clear()
    return {"status": "cleared"}
