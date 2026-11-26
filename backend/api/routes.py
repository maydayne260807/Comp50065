"""REST JSON routes exposed through the FastAPI API Gateway."""

from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request

from backend.api.schemas import (
    BenchmarkRequest,
    LoginRequest,
    RecordGameStatRequest,
    RegisterRequest,
    ScheduleGenerateRequest,
)

router = APIRouter(prefix="/api/v1", tags=["CourtPulse Analytics"])


# ------------------------------------------------------------------
# Health & Authentication
# ------------------------------------------------------------------
@router.get("/health")
def health_check(request: Request) -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "CourtPulse Analytics API Gateway",
        "database_connected": getattr(request.app.state, "db_connected", True),
    }


@router.post("/auth/register")
def register(payload: RegisterRequest, request: Request) -> dict[str, Any]:
    auth_service = request.app.state.auth_service
    try:
        return auth_service.register(
            username=payload.username,
            email=payload.email,
            password=payload.password,
            role=payload.role,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/auth/login")
def login(payload: LoginRequest, request: Request) -> dict[str, Any]:
    auth_service = request.app.state.auth_service
    try:
        return auth_service.login(username=payload.username, password=payload.password)
    except PermissionError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@router.post("/auth/logout")
def logout(request: Request) -> dict[str, Any]:
    session = request.state.session
    request.app.state.auth_service.logout(session.token)
    return {"logged_out": True, "username": session.username}


@router.get("/auth/me")
def current_user(request: Request) -> dict[str, Any]:
    session = request.state.session
    return {
        "user": {
            "id": session.user_id,
            "username": session.username,
            "email": session.email,
            "role": session.role,
        },
        "auth_verify_us": request.state.auth_verify_us,
    }


# ------------------------------------------------------------------
# Core Basketball Data Endpoints
# ------------------------------------------------------------------
@router.get("/overview")
def overview(request: Request) -> dict[str, Any]:
    engine = request.app.state.analytics_engine
    return {
        "counts": engine.repo.get_overview_counts(),
        "tournaments": [
            {
                **t,
                "start_date": str(t["start_date"]),
                "end_date": str(t["end_date"]),
            }
            for t in engine.repo.list_tournaments()
        ],
    }


@router.get("/teams")
def list_teams(request: Request) -> list[dict[str, Any]]:
    return request.app.state.analytics_engine.repo.list_teams()


@router.get("/players")
def list_players(
    request: Request,
    team_id: int | None = Query(default=None),
    position: str | None = Query(default=None),
) -> list[dict[str, Any]]:
    return request.app.state.analytics_engine.repo.list_players(
        team_id=team_id, position=position
    )


@router.get("/games")
def list_games(
    request: Request,
    tournament_id: int | None = Query(default=None),
    status: str | None = Query(default=None),
) -> list[dict[str, Any]]:
    games = request.app.state.analytics_engine.repo.list_games(
        tournament_id=tournament_id, status=status
    )
    return [{**g, "game_date": str(g["game_date"])} for g in games]


@router.post("/games/stats")
def record_game_stat(payload: RecordGameStatRequest, request: Request) -> dict[str, Any]:
    engine = request.app.state.analytics_engine
    if payload.fg_made > payload.fg_attempted:
        raise HTTPException(status_code=400, detail="fg_made cannot exceed fg_attempted")
    if payload.three_pm > payload.three_pa:
        raise HTTPException(status_code=400, detail="three_pm cannot exceed three_pa")
    if payload.ft_made > payload.ft_attempted:
        raise HTTPException(status_code=400, detail="ft_made cannot exceed ft_attempted")
    try:
        return engine.record_new_game_stat(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# ------------------------------------------------------------------
# Core Analytics Engine Endpoints (DSA Integration Points)
# ------------------------------------------------------------------
@router.get("/analytics/rolling-stats/player/{player_id}")
def player_rolling_stats(
    player_id: int,
    request: Request,
    metric: str = Query(default="points"),
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    last_n: int | None = Query(default=None, ge=1, le=200),
    milestone_target: float | None = Query(default=None, gt=0),
) -> dict[str, Any]:
    engine = request.app.state.analytics_engine
    try:
        return engine.get_rolling_stats(
            player_id=player_id,
            metric=metric,
            from_date=from_date,
            to_date=to_date,
            last_n=last_n,
            milestone_target=milestone_target,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/analytics/leaderboard")
def leaderboard(
    request: Request,
    metric: str = Query(default="efficiency"),
    k: int = Query(default=10, ge=1, le=50),
    position: str = Query(default="ALL"),
) -> dict[str, Any]:
    engine = request.app.state.analytics_engine
    try:
        return engine.get_leaderboard(metric=metric, k=k, position=position)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/analytics/schedule/generate")
def generate_schedule(payload: ScheduleGenerateRequest, request: Request) -> dict[str, Any]:
    engine = request.app.state.analytics_engine
    try:
        return engine.generate_schedule(**payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/analytics/matchups/head-to-head")
def head_to_head(
    request: Request,
    team_a: int = Query(..., ge=1),
    team_b: int = Query(..., ge=1),
) -> dict[str, Any]:
    engine = request.app.state.analytics_engine
    if team_a == team_b:
        raise HTTPException(status_code=400, detail="team_a and team_b must be different")
    try:
        return engine.get_head_to_head(team_a=team_a, team_b=team_b)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/analytics/matchups/network")
def matchup_network(request: Request) -> dict[str, Any]:
    return request.app.state.analytics_engine.get_matchup_network()


# ------------------------------------------------------------------
# System Telemetry & Empirical Benchmarking
# ------------------------------------------------------------------
@router.get("/system/metrics")
def system_metrics(request: Request) -> dict[str, Any]:
    engine = request.app.state.analytics_engine
    auth_service = request.app.state.auth_service
    return {
        "lru_cache": engine.cache.get_metrics(),
        "auth_service": auth_service.get_metrics(),
        "last_auth_verify_us": request.state.auth_verify_us,
    }


@router.post("/system/cache/clear")
def clear_cache(request: Request) -> dict[str, Any]:
    return request.app.state.analytics_engine.clear_cache()


@router.post("/system/benchmark")
def run_benchmark(payload: BenchmarkRequest, request: Request) -> dict[str, Any]:
    engine = request.app.state.analytics_engine
    return engine.benchmark.run_all(quick=payload.quick)
