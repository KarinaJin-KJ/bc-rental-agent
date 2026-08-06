"""
File: api/main.py
Purpose: FastAPI backend for the BC Rental Research Agent.

Architecture: Non-blocking Asynchronous Request-Reply Design.
- POST /run         → Starts full pipeline in background, returns run_id immediately in 5ms.
- GET /results/{id} → Returns classified listings with 6-dimension scores when ready.
- GET /stream/{id}  → Server-Sent Events (SSE) stream of live agent progress.
- POST /law-query   → BC Residential Tenancy Act legal Q&A assistant (RAG).
- GET /health       → API health check.
"""

import os
import uuid
import asyncio
import json
import logging
from dotenv import load_dotenv
from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import AsyncGenerator

load_dotenv()
logger = logging.getLogger(__name__)

app = FastAPI(
    title="BC Rental Research Agent API",
    description="Full-stack AI Agent for Vancouver rental research with 6-dimension composite scoring and BC RTA Legal Assistant.",
    version="1.0.0"
)

# Enable CORS for React frontend (Vite default port: 5173, Next.js: 3000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory run store (Correlation Identifier pattern)
runs: dict[str, dict] = {}


class RunRequest(BaseModel):
    requirement: str


class LawQueryRequest(BaseModel):
    question: str


@app.get("/health")
def health_check():
    """Sanity check endpoint for server health."""
    return {"status": "ok", "version": "1.0.0", "service": "bc-rental-agent"}


@app.post("/run")
def start_run(request: RunRequest, background_tasks: BackgroundTasks) -> dict:
    """
    Starts a pipeline run in the background.
    Returns a unique run_id ticket immediately in 5ms.
    """
    run_id = str(uuid.uuid4())[:8]
    runs[run_id] = {
        "status": "running",
        "requirement": request.requirement,
        "events": [],
        "results": None,
    }
    background_tasks.add_task(_run_pipeline, run_id, request.requirement)
    return {"run_id": run_id, "status": "started"}


@app.get("/results/{run_id}")
def get_results(run_id: str) -> dict:
    """Returns run status and classified listing results."""
    if run_id not in runs:
        return {"error": "Run not found", "status": "not_found"}
    run = runs[run_id]
    return {
        "run_id": run_id,
        "status": run["status"],
        "requirement": run["requirement"],
        "results": run.get("results"),
    }


@app.get("/stream/{run_id}")
async def stream_events(run_id: str):
    """
    SSE endpoint: Streams real-time progress events to the browser.
    """
    async def event_generator() -> AsyncGenerator[str, None]:
        last_index = 0
        while True:
            if run_id not in runs:
                yield f"data: {json.dumps({'event': 'error', 'message': 'Run not found'})}\n\n"
                return
            
            run = runs[run_id]
            while last_index < len(run["events"]):
                event_payload = run["events"][last_index]
                yield f"data: {json.dumps(event_payload)}\n\n"
                last_index += 1

            if run["status"] in ("complete", "failed"):
                yield f"data: {json.dumps({'event': 'done', 'status': run['status']})}\n\n"
                return

            await asyncio.sleep(0.5)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


@app.post("/law-query")
def law_query(request: LawQueryRequest) -> dict:
    """Answers a BC Residential Tenancy Act question using RAG."""
    try:
        from src.law_assistant.qa import answer_legal_question
        answer = answer_legal_question(request.question)
        return {"question": request.question, "answer": answer, "status": "ok"}
    except Exception as e:
        logger.error(f"Law query failed: {e}")
        return {"question": request.question, "error": str(e), "status": "error"}


def _emit(run_id: str, event_type: str, data: dict) -> None:
    """Appends an event to the run's event queue for SSE broadcasting."""
    if run_id in runs:
        runs[run_id]["events"].append({"event": event_type, **data})


def _run_pipeline(run_id: str, requirement: str) -> None:
    """
    Background worker: executes the full end-to-end agent pipeline
    and emits live SSE events at each stage.
    """
    try:
        # Stage 1: Parse requirements
        _emit(run_id, "stage", {"message": "Parsing natural language requirements...", "stage": 1})
        from src.requirements_parser import parse_requirements
        reqs = parse_requirements(requirement)

        # Stage 2: Scrape Craigslist
        _emit(run_id, "stage", {"message": "Scraping fresh Vancouver rental listings...", "stage": 2})
        from src.scrapers.craigslist import build_search_url, fetch_listings
        search_url = build_search_url(reqs)
        raw_results = fetch_listings(search_url, limit=6)

        # Stage 3: Normalize & Save to SQLite
        _emit(run_id, "stage", {"message": f"Normalizing {len(raw_results)} listings to SQLite...", "stage": 3})
        from src.normalizers.craigslist_norm import normalize_batch
        from src.storage import save_listings
        normalized = normalize_batch(raw_results)
        save_listings(normalized)

        # Stage 4: Screener Funnel (Hard Constraints & Vetoes)
        _emit(run_id, "stage", {"message": "Applying deterministic screening funnel...", "stage": 4})
        from src.screener import run_screening_funnel
        candidates = run_screening_funnel(reqs)

        if not candidates:
            runs[run_id]["status"] = "complete"
            runs[run_id]["results"] = []
            _emit(run_id, "complete", {"message": "No listings passed hard filters.", "count": 0})
            return

        # Stage 5: Deep Research & 6-Dimension Composite Classification
        results = []
        target_candidates = candidates[:3]  # Process top 3 candidates for optimal speed
        
        for i, candidate in enumerate(target_candidates):
            listing_title = candidate.get("title", "Listing")
            _emit(run_id, "listing", {
                "message": f"Researching listing {i+1}/{len(target_candidates)}: {listing_title[:40]}...",
                "listing_id": candidate.get("id"),
                "title": listing_title,
                "current": i + 1,
                "total": len(target_candidates),
            })

            # 1. Run ReAct Research Agent with Google Maps & Tavily Web Tools
            from src.agent import run_research_agent
            research_data = run_research_agent(candidate, reqs)
            report_text = research_data.get("report", "")
            evidence_list = research_data.get("evidence", [])

            # 2. Run LLM Classifier & 6-Dimension Composite Scoring Math
            from src.classifier import classify_listing
            classify_result = classify_listing(candidate, report_text, reqs, evidence_list)

            # Strip non-serializable fields if needed
            clean_listing = {k: v for k, v in candidate.items() if k != "raw"}
            results.append({
                "listing": clean_listing,
                "screening": classify_result.model_dump(mode="json"),
                "report": report_text,
            })

        # Sort results by composite score descending (highest ranking first)
        results.sort(
            key=lambda item: item.get("screening", {}).get("composite_score") or 0.0,
            reverse=True
        )

        runs[run_id]["status"] = "complete"
        runs[run_id]["results"] = results
        _emit(run_id, "complete", {
            "message": f"Analysis complete! {len(results)} listings ranked.",
            "count": len(results),
        })

    except Exception as e:
        logger.exception(f"Pipeline failed for run {run_id}: {e}")
        runs[run_id]["status"] = "failed"
        _emit(run_id, "error", {"message": f"Pipeline error: {str(e)}"})
