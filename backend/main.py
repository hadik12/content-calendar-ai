from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import planner
from caption_generator import QuotaExhaustedError, generate_plan, make_client

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"
MAX_POSTS = 40

load_dotenv(ROOT / ".env")
app = FastAPI(title="Content Calendar AI")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
_client = None


def client():
    global _client
    if _client is None:
        _client = make_client()
    return _client


class GenerateRequest(BaseModel):
    brand_guide: str = Field(min_length=10)
    platforms: list[str] = Field(min_length=1)
    posts_per_week: int = Field(ge=1, le=7)
    weeks: int = Field(ge=1, le=6)
    start_date: str | None = None


@app.post("/generate")
def generate(req: GenerateRequest):
    start = date.fromisoformat(req.start_date) if req.start_date else planner.next_monday()
    slots = planner.build_schedule(start, req.weeks, req.posts_per_week, req.platforms)
    if len(slots) > MAX_POSTS:
        return JSONResponse(
            status_code=400,
            content={"error": f"{len(slots)} posts exceeds the {MAX_POSTS}-post limit for one plan; "
                              "reduce weeks or posts per week."},
        )
    try:
        plan = generate_plan(client(), req.brand_guide, slots)
    except QuotaExhaustedError as err:
        return JSONResponse(status_code=503, content={"error": str(err)})
    except Exception as err:
        return JSONResponse(status_code=500, content={"error": str(err)})
    return {
        "start_date": start.isoformat(),
        "weeks": req.weeks,
        "posts": [p.model_dump() for p in plan.posts],
    }


@app.get("/health")
def health():
    return {"status": "ok"}


if FRONTEND.is_dir():
    app.mount("/static", StaticFiles(directory=str(FRONTEND)), name="static")


@app.get("/")
def index():
    idx = FRONTEND / "index.html"
    if idx.is_file():
        return FileResponse(idx)
    return JSONResponse({"message": "Content Calendar AI backend. POST /generate."})
