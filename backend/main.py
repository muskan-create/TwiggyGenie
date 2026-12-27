"""
TwiggyGenie - FastAPI Application Entry Point

Starts:
- FastAPI REST API
- Authentication routes
- MCP Streamable HTTP server
- Background order simulator
- Database initialization
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import (
    Base,
    engine,
    check_database_connection
)
from app.auth import router as auth_router
from app.routes import router as api_router
from app.mcp_server import get_mcp_application
from app.middleware import BearerAuthMiddleware
from app.simulator import (
    start_order_simulator,
    stop_order_simulator
)


# ============================================================
# LOGGING
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s | %(levelname)s | "
        "%(name)s | %(message)s"
    )
)

logger = logging.getLogger("twiggygenie")


# ============================================================
# APPLICATION LIFESPAN
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Starting TwiggyGenie backend...")

    try:
        Base.metadata.create_all(bind=engine)

        if not check_database_connection():
            raise RuntimeError(
                "Database connection failed."
            )

        logger.info("Database initialized successfully.")

        await start_order_simulator()

        logger.info("TwiggyGenie is ready.")

        yield

    finally:
        await stop_order_simulator()

        logger.info("TwiggyGenie backend stopped.")


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "TwiggyGenie - AI-powered food ordering "
        "assistant using Model Context Protocol."
    ),
    lifespan=lifespan
)


# ============================================================
# BEARER AUTHENTICATION
# ============================================================

app.add_middleware(
    BearerAuthMiddleware
)


# ============================================================
# CORS CONFIGURATION
# CORS must be outermost middleware so OPTIONS requests
# are handled before bearer authentication.
# ============================================================

allowed_origins = list(
    set(settings.allowed_origins) |
    {
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    }
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# ============================================================
# ROOT HEALTH
# ============================================================

@app.get("/")
async def root():

    return {
        "application": "TwiggyGenie",
        "version": settings.APP_VERSION,
        "status": "running",
        "description": (
            "AI-powered food ordering assistant."
        ),
        "api_health": "/api/health",
        "mcp_endpoint": "/mcp",
        "documentation": "/docs"
    }


@app.get("/health")
async def health():

    return {
        "success": True,
        "status": "healthy",
        "application": "TwiggyGenie"
    }


# ============================================================
# API ROUTERS
# ============================================================

app.include_router(auth_router)

app.include_router(api_router)


# ============================================================
# MCP STREAMABLE HTTP ENDPOINT
# ============================================================

mcp_application = get_mcp_application()

app.mount(
    "/mcp",
    mcp_application
)


# ============================================================
# APPLICATION ENTRY
# ============================================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )