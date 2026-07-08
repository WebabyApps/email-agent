from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from app.api.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging
from app.infrastructure.database.session import create_database_schema
from app.web.routes import router as web_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    if settings.auto_create_tables:
        await create_database_schema()
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Multi-tenant AI mail agent with FastAPI, LangGraph, PostgreSQL and Qdrant.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="app/web/static"), name="static")
app.include_router(web_router)
app.include_router(api_router)
FastAPIInstrumentor.instrument_app(app)
