"""Pydantic v2 request schemas for CourtPulse Analytics REST JSON API."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    email: str = Field(..., min_length=5, max_length=128)
    password: str = Field(..., min_length=6, max_length=128)
    role: str = Field(default="ANALYST", pattern="^(ADMIN|COACH|ANALYST)$")


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)


class RecordGameStatRequest(BaseModel):
    player_id: int = Field(..., ge=1)
    opponent_team_id: int = Field(..., ge=1)
    game_date: date
    minutes_played: int = Field(default=32, ge=1, le=60)
    points: int = Field(..., ge=0, le=120)
    rebounds: int = Field(..., ge=0, le=45)
    assists: int = Field(..., ge=0, le=35)
    steals: int = Field(default=1, ge=0, le=15)
    blocks: int = Field(default=1, ge=0, le=15)
    turnovers: int = Field(default=2, ge=0, le=20)
    fg_made: int = Field(default=8, ge=0, le=50)
    fg_attempted: int = Field(default=16, ge=0, le=60)
    three_pm: int = Field(default=2, ge=0, le=25)
    three_pa: int = Field(default=6, ge=0, le=35)
    ft_made: int = Field(default=4, ge=0, le=30)
    ft_attempted: int = Field(default=5, ge=0, le=35)
    home_score: int = Field(default=110, ge=40, le=220)
    away_score: int = Field(default=104, ge=40, le=220)


class ScheduleGenerateRequest(BaseModel):
    team_count: int = Field(default=6, ge=2, le=12)
    start_date: date = Field(default=date(2026, 4, 1))
    double_round_robin: bool = Field(default=False)
    min_rest_days: int = Field(default=1, ge=0, le=5)
    max_consecutive_home_away: int = Field(default=2, ge=1, le=5)
    horizon_days: int | None = Field(default=None, ge=1, le=200)
    use_pruning: bool = Field(default=True)
    compare_with_naive: bool = Field(default=True)
    save_to_db: bool = Field(default=False)
    tournament_name: str | None = Field(default=None, max_length=120)


class BenchmarkRequest(BaseModel):
    quick: bool = Field(default=True)
