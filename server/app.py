from contextlib import asynccontextmanager
import os
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles

from .contracts import Catalog, InterviewId, Session, SessionSummary

DATA = Path(__file__).resolve().parents[1] / "data"


@asynccontextmanager
async def lifespan(app: FastAPI):
    private = DATA / "private" / "practice-plans.json"
    default_catalog = private if private.is_file() else DATA / "practice-plans.json"
    path = Path(os.environ.get("GOCRACKIT_CATALOG", default_catalog))
    try:
        catalog = Catalog.model_validate_json(path.read_bytes())
        app.state.sessions = {session.id: session for session in catalog.sessions}
    except (OSError, ValueError):
        app.state.sessions = None
    yield


routes = APIRouter()


async def prevent_caching(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
        if revision := getattr(request.app.state, "revision", None) or os.environ.get("GOCRACKIT_COMMIT"):
            response.headers["X-App-Revision"] = revision
    return response


def sessions(request: Request) -> dict[str, Session]:
    if request.app.state.sessions is None:
        raise HTTPException(503, "Practice plans are unavailable. Check the local dataset and restart the API.")
    return request.app.state.sessions


@routes.get("/api/sessions", response_model=list[SessionSummary])
async def list_sessions(request: Request):
    return list(sessions(request).values())


@routes.get("/api/sessions/{interview_id}", response_model=Session)
async def read_session(interview_id: InterviewId, request: Request):
    session = sessions(request).get(interview_id)
    if session is None:
        raise HTTPException(404, "That mock interview could not be found.")
    return session


def create_app(*, lifespan=lifespan) -> FastAPI:
    application = FastAPI(title="GoCrackIt Practice Planner", version="0.1.0", lifespan=lifespan)
    application.middleware("http")(prevent_caching)
    application.include_router(routes)
    return application


app = create_app()
frontend = DATA.parent / "frontend" / "dist"
if frontend.is_dir():
    app.mount("/", StaticFiles(directory=frontend, html=True), name="frontend")
