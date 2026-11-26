"""HTTP / REST JSON client connecting Streamlit UI Layer to FastAPI API Gateway."""

from __future__ import annotations

from typing import Any

import httpx

from backend.config import settings


class ApiClientError(RuntimeError):
    """Raised when the FastAPI API Gateway returns an error response."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message


class CourtPulseApiClient:
    """Thin HTTP/REST JSON client using httpx with Bearer token authentication."""

    def __init__(self, base_url: str | None = None, token: str | None = None) -> None:
        self.base_url = (base_url or settings.api_base_url).rstrip("/")
        self.token = token
        self.last_auth_verify_us: float | None = None

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        timeout: float = 60.0,
    ) -> Any:
        url = f"{self.base_url}{path}"
        cleaned_params = (
            {k: v for k, v in params.items() if v is not None} if params else None
        )
        try:
            with httpx.Client(timeout=timeout) as client:
                resp = client.request(
                    method=method,
                    url=url,
                    headers=self._headers(),
                    params=cleaned_params,
                    json=json_body,
                )
        except httpx.RequestError as exc:
            raise ApiClientError(
                0,
                f"Cannot reach API Gateway at {self.base_url}. Ensure FastAPI is running ({exc}).",
            ) from exc

        auth_us = resp.headers.get("X-Gateway-Auth-Verify-Us")
        if auth_us is not None:
            try:
                self.last_auth_verify_us = float(auth_us)
            except ValueError:
                pass

        if resp.status_code >= 400:
            try:
                detail = resp.json().get("detail", resp.text)
            except Exception:
                detail = resp.text
            raise ApiClientError(resp.status_code, str(detail))
        return resp.json()

    # Auth
    def health(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/health", timeout=5.0)

    def login(self, username: str, password: str) -> dict[str, Any]:
        return self._request(
            "POST", "/api/v1/auth/login", json_body={"username": username, "password": password}
        )

    def register(self, username: str, email: str, password: str, role: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/auth/register",
            json_body={"username": username, "email": email, "password": password, "role": role},
        )

    def logout(self) -> dict[str, Any]:
        return self._request("POST", "/api/v1/auth/logout")

    # Core Data
    def get_overview(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/overview")

    def get_teams(self) -> list[dict[str, Any]]:
        return self._request("GET", "/api/v1/teams")

    def get_players(
        self, team_id: int | None = None, position: str | None = None
    ) -> list[dict[str, Any]]:
        return self._request(
            "GET", "/api/v1/players", params={"team_id": team_id, "position": position}
        )

    def record_game_stat(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/v1/games/stats", json_body=payload)

    # Analytics Engine
    def get_rolling_stats(
        self,
        player_id: int,
        metric: str = "points",
        from_date: str | None = None,
        to_date: str | None = None,
        last_n: int | None = None,
        milestone_target: float | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "GET",
            f"/api/v1/analytics/rolling-stats/player/{player_id}",
            params={
                "metric": metric,
                "from_date": from_date,
                "to_date": to_date,
                "last_n": last_n,
                "milestone_target": milestone_target,
            },
        )

    def get_leaderboard(
        self, metric: str = "efficiency", k: int = 10, position: str = "ALL"
    ) -> dict[str, Any]:
        return self._request(
            "GET",
            "/api/v1/analytics/leaderboard",
            params={"metric": metric, "k": k, "position": position},
        )

    def generate_schedule(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request(
            "POST", "/api/v1/analytics/schedule/generate", json_body=payload, timeout=120.0
        )

    def get_head_to_head(self, team_a: int, team_b: int) -> dict[str, Any]:
        return self._request(
            "GET",
            "/api/v1/analytics/matchups/head-to-head",
            params={"team_a": team_a, "team_b": team_b},
        )

    def get_matchup_network(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/analytics/matchups/network")

    # System Telemetry & Benchmark
    def get_system_metrics(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/system/metrics")

    def clear_cache(self) -> dict[str, Any]:
        return self._request("POST", "/api/v1/system/cache/clear")

    def run_benchmark(self, quick: bool = True) -> dict[str, Any]:
        return self._request(
            "POST", "/api/v1/system/benchmark", json_body={"quick": quick}, timeout=180.0
        )
