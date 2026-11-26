"""FastAPI application entry point & API Gateway factory."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes import router
from backend.db.connection import db_manager
from backend.db.repositories import BasketballRepository
from backend.db.seed_data import seed_database
from backend.gateway.auth_middleware import ApiGatewayAuthMiddleware
from backend.services.analytics_engine import CoreAnalyticsEngine
from backend.services.auth_service import AuthService


def create_app(
    repository: BasketballRepository | None = None,
    init_db: bool = True,
) -> FastAPI:
    """Create and wire the FastAPI API Gateway + Core Analytics Engine."""
    repo = repository or BasketballRepository(db_manager)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if init_db and repository is None:
            db_manager.open()
            seed_database(db_manager)
            app.state.db_connected = db_manager.ping()
        else:
            app.state.db_connected = True
        yield
        if init_db and repository is None:
            db_manager.close()

    app = FastAPI(
        title="CourtPulse Analytics API Gateway",
        description=(
            "Basketball Sports Analytics & Tournament Scheduling API Gateway "
            "(COMP50065 Data Structures & Algorithms)"
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    app.state.auth_service = AuthService(repo)
    app.state.analytics_engine = CoreAnalyticsEngine(repo)
    app.state.db_connected = True

    app.add_middleware(ApiGatewayAuthMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)

    @app.get("/")
    def root():
        return {
            "app": "CourtPulse Analytics",
            "docs": "/docs",
            "health": "/api/v1/health",
        }

    return app


app = create_app()
