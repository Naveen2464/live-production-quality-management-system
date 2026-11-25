import logging
import uuid
from typing import Optional
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.core.config import settings
from app.db.session import engine, get_db, Base
from app.core.websocket_manager import ws_manager
from app.api.v1.api import api_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("nidec_app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Ensure tables exist
    logger.info("Initializing database schema on startup...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database schema validated.")
    yield
    # Shutdown
    logger.info("Shutting down application...")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Industry-level Live Production & Quality Management System for Manufacturing Operations.",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def correlation_id_middleware(request: Request, call_next):
    corr_id = request.headers.get("X-Correlation-ID") or uuid.uuid4().hex[:16]
    request.state.correlation_id = corr_id
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = corr_id
    return response


# API v1 Router
app.include_router(api_router, prefix=settings.API_V1_STR)


# Health Check Endpoints
@app.get("/api/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT
    }


@app.get("/api/health/db", tags=["System"])
def db_health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {
            "status": "healthy",
            "database_connected": True,
            "engine": str(engine.url.drivername)
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "database_connected": False,
            "error": str(e)
        }


# WebSocket endpoint for dashboard live push (Authenticated)
@app.websocket("/ws/dashboard")
async def websocket_dashboard(websocket: WebSocket, token: Optional[str] = None):
    # Retrieve token from query params or Sec-WebSocket-Protocol
    ws_token = token or websocket.query_params.get("token") or websocket.headers.get("sec-websocket-protocol")
    user_payload = None
    if ws_token:
        from app.core.security import decode_access_token
        user_payload = decode_access_token(ws_token)

    if not user_payload:
        logger.warning("Rejected unauthenticated WebSocket connection attempt on /ws/dashboard")
        await websocket.close(code=1008)  # 1008: Policy Violation
        return

    await ws_manager.connect(websocket)
    try:
        while True:
            # Keep alive and receive optional client heartbeats
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as e:
        logger.warning(f"WebSocket connection closed: {e}")
        ws_manager.disconnect(websocket)

