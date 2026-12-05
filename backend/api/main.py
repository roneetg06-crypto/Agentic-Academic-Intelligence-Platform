import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from agents.llm_client import GroqClient
from api.core.config import get_settings
from api.routers.academic import router as academic_router
from api.routers.audit import router as audit_router
from api.routers.auth import router as auth_router
from api.routers.chat import router as chat_router
from api.routers.health import router as health_router
from api.routers.interventions import router as interventions_router
from api.routers.policies import router as policies_router

logger = logging.getLogger(__name__)
settings = get_settings()

is_prod = settings.ENVIRONMENT == "production"

@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        client = GroqClient(timeout=10.0)
        client._client.chat.completions.create(
            model=client.model,
            messages=[{"role": "user", "content": "ping"}],
            max_tokens=5,
        )
        app.state.llm_status = "up"
        app.state.llm_error = None
        logger.info("Startup Groq LLM check passed (model=%s).", client.model)
    except Exception as exc:
        app.state.llm_status = "down"
        app.state.llm_error = f"{type(exc).__name__}: model={getattr(settings, 'GROQ_MODEL', '')}"
        logger.error(
            "Startup Groq LLM check failed (base_url=%s, model=%s): %s",
            getattr(settings, "GROQ_BASE_URL", ""),
            getattr(settings, "GROQ_MODEL", ""),
            type(exc).__name__,
        )
    yield


app = FastAPI(
    title="RRR AI",
    lifespan=lifespan,
    docs_url=None if is_prod else "/docs",
    redoc_url=None if is_prod else "/redoc",
    openapi_url=None if is_prod else "/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Strict-Transport-Security"] = (
        "max-age=31536000; includeSubDomains"
    )
    return response


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    latency_ms = (time.perf_counter() - start) * 1000
    logger.info(
        "%s %s -> %d (%.1f ms)",
        request.method,
        request.url.path,
        response.status_code,
        latency_ms,
    )
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


app.include_router(health_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(audit_router, prefix="/api/v1")
app.include_router(academic_router, prefix="/api/v1")
app.include_router(policies_router, prefix="/api/v1")
app.include_router(chat_router, prefix="/api/v1")
app.include_router(interventions_router, prefix="/api/v1")
