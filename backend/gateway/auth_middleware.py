"""API Gateway Middleware verifying Bearer tokens via Authentication Service."""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

PUBLIC_PATHS = {
    "/",
    "/docs",
    "/openapi.json",
    "/redoc",
    "/api/v1/health",
    "/api/v1/auth/login",
    "/api/v1/auth/register",
}


class ApiGatewayAuthMiddleware(BaseHTTPMiddleware):
    """Intercepts protected /api/v1/* requests and verifies session tokens in O(1)."""

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if request.method == "OPTIONS" or path in PUBLIC_PATHS or not path.startswith("/api/v1"):
            return await call_next(request)

        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={"detail": "API Gateway: Missing or malformed Bearer token"},
            )

        token = auth_header[7:].strip()
        auth_service = request.app.state.auth_service
        session, verify_us = auth_service.verify_token(token)
        if session is None:
            return JSONResponse(
                status_code=401,
                content={"detail": "API Gateway: Invalid or expired session token"},
            )

        request.state.session = session
        request.state.auth_verify_us = verify_us
        response = await call_next(request)
        response.headers["X-Gateway-Auth-Verify-Us"] = str(verify_us)
        return response
