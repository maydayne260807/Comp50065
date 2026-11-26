"""Authentication Service backed by CustomHashMap for O(1) token verification."""

from __future__ import annotations

import secrets
import time
from dataclasses import dataclass
from typing import Any

from backend.config import settings
from backend.db.repositories import BasketballRepository, verify_password
from backend.dsa.hash_map import CustomHashMap


@dataclass(frozen=True)
class SessionRecord:
    """In-memory authenticated session stored inside CustomHashMap."""

    token: str
    user_id: int
    username: str
    email: str
    role: str
    created_at: float
    expires_at: float


class AuthService:
    """Manages user registration, login, and O(1) Bearer token verification."""

    def __init__(
        self,
        repository: BasketballRepository,
        token_ttl_seconds: int | None = None,
    ) -> None:
        self._repo = repository
        self._ttl = token_ttl_seconds if token_ttl_seconds is not None else settings.token_ttl_seconds
        self._sessions: CustomHashMap[str, SessionRecord] = CustomHashMap(initial_capacity=32)

    def register(
        self, username: str, email: str, password: str, role: str = "ANALYST"
    ) -> dict[str, Any]:
        """Create a new user in PostgreSQL and issue an active session token."""
        existing = self._repo.get_user_by_username(username)
        if existing is not None:
            raise ValueError(f"Username '{username}' is already taken")
        user = self._repo.create_user(username=username, email=email, password=password, role=role)
        session = self._issue_session(user)
        return self._format_auth_response(session)

    def login(self, username: str, password: str) -> dict[str, Any]:
        """Authenticate credentials against PostgreSQL and store session in CustomHashMap."""
        user = self._repo.get_user_by_username(username)
        if user is None or not verify_password(password, str(user["password_hash"])):
            raise PermissionError("Invalid username or password")
        session = self._issue_session(user)
        return self._format_auth_response(session)

    def _issue_session(self, user: dict[str, Any]) -> SessionRecord:
        now = time.time()
        token = f"cp_{secrets.token_urlsafe(32)}"
        session = SessionRecord(
            token=token,
            user_id=int(user["id"]),
            username=str(user["username"]),
            email=str(user["email"]),
            role=str(user["role"]),
            created_at=now,
            expires_at=now + self._ttl,
        )
        self._sessions.put(token, session)
        return session

    def verify_token(self, token: str) -> tuple[SessionRecord | None, float]:
        """Verify a session token using CustomHashMap.get() in O(1) average time.

        Returns (SessionRecord | None, verification_time_microseconds).
        """
        t0 = time.perf_counter()
        session = self._sessions.get(token)
        if session is not None and time.time() > session.expires_at:
            self._sessions.delete(token)
            session = None
        elapsed_us = round((time.perf_counter() - t0) * 1_000_000.0, 3)
        return session, elapsed_us

    def logout(self, token: str) -> bool:
        """Revoke an active session token in O(1) average time."""
        return self._sessions.delete(token)

    def get_metrics(self) -> dict[str, Any]:
        """Return CustomHashMap diagnostics for the Authentication Service."""
        return {
            "active_sessions": len(self._sessions),
            "token_ttl_seconds": self._ttl,
            "hashmap_metrics": self._sessions.get_metrics(),
        }

    @staticmethod
    def _format_auth_response(session: SessionRecord) -> dict[str, Any]:
        return {
            "access_token": session.token,
            "token_type": "bearer",
            "user": {
                "id": session.user_id,
                "username": session.username,
                "email": session.email,
                "role": session.role,
            },
        }
