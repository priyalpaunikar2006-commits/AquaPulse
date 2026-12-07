"""
main.py — FastAPI application for AquaPulse: CORS, static mount, and all API routes.
"""

import time
import os
import sys
from pathlib import Path
from datetime import datetime

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Literal, Optional

import db
import engine
import providers

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(title="AquaPulse", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

db.init_db()

# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------

class InferRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=4000)
    mode: Literal["eco", "normal"] = "eco"
    region: Literal["cool-eu", "hot-in", "closed-eu"] = "cool-eu"


class GenerateImageRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=1000)
    mode: Literal["eco", "normal"] = "eco"
    region: Literal["cool-eu", "hot-in", "closed-eu"] = "cool-eu"
    quality_tier: Literal["eco_diagram", "standard_hd"] = "eco_diagram"


# ---------------------------------------------------------------------------
# Seed data (8 realistic enterprise/ed-tech demo logs)
# ---------------------------------------------------------------------------

SEED_LOGS = [
    {
        "raw_prompt": "What is photosynthesis?",
        "slimmed_prompt": "What is photosynthesis?",
        "mode": "eco",
        "route_taken": "CACHE_HIT",
        "model_used": "cache",
        "tokens_baseline": 7,
        "tokens_actual": 0,
        "water_baseline_ml": 1.176,
        "water_actual_ml": 0.0,
        "water_saved_ml": 1.176,
        "cost_saved_usd": 0.000105,
        "latency_ms": 12,
    },
    {
        "raw_prompt": "Hey please kindly tell me what is DBMS?",
        "slimmed_prompt": "what is DBMS?",
        "mode": "eco",
        "route_taken": "SLM-Eco",
        "model_used": "llama-3.1-8b-instant",
        "tokens_baseline": 10,
        "tokens_actual": 6,
        "water_baseline_ml": 1.68,
        "water_actual_ml": 0.252,
        "water_saved_ml": 1.428,
        "cost_saved_usd": 0.000147,
        "latency_ms": 340,
    },
    {
        "raw_prompt": "Debug a recursive SQL CTE query that causes infinite loops",
        "slimmed_prompt": "Debug a recursive SQL CTE query that causes infinite loops",
        "mode": "eco",
        "route_taken": "LLM-Heavy",
        "model_used": "llama-3.3-70b-versatile",
        "tokens_baseline": 15,
        "tokens_actual": 15,
        "water_baseline_ml": 2.52,
        "water_actual_ml": 2.52,
        "water_saved_ml": 0.0,
        "cost_saved_usd": 0.0,
        "latency_ms": 1240,
    },
    {
        "raw_prompt": "Write a sick leave email for tomorrow",
        "slimmed_prompt": "Write a sick leave email for tomorrow",
        "mode": "eco",
        "route_taken": "SLM-Eco",
        "model_used": "llama-3.1-8b-instant",
        "tokens_baseline": 10,
        "tokens_actual": 10,
        "water_baseline_ml": 2.1,
        "water_actual_ml": 0.315,
        "water_saved_ml": 1.785,
        "cost_saved_usd": 0.000182,
        "latency_ms": 420,
    },
    {
        "raw_prompt": "Explain the difference between supervised and unsupervised machine learning",
        "slimmed_prompt": "Explain the difference between supervised and unsupervised machine learning",
        "mode": "eco",
        "route_taken": "SLM-Eco",
        "model_used": "llama-3.1-8b-instant",
        "tokens_baseline": 13,
        "tokens_actual": 13,
        "water_baseline_ml": 2.184,
        "water_actual_ml": 0.328,
        "water_saved_ml": 1.856,
        "cost_saved_usd": 0.000189,
        "latency_ms": 510,
    },
    {
        "raw_prompt": "Architect a microservices system for a fintech payment platform with high availability",
        "slimmed_prompt": "Architect a microservices system for a fintech payment platform with high availability",
        "mode": "eco",
        "route_taken": "LLM-Heavy",
        "model_used": "llama-3.3-70b-versatile",
        "tokens_baseline": 18,
        "tokens_actual": 18,
        "water_baseline_ml": 3.024,
        "water_actual_ml": 3.024,
        "water_saved_ml": 0.0,
        "cost_saved_usd": 0.0,
        "latency_ms": 1870,
    },
    {
        "raw_prompt": "What is photosynthesis?",
        "slimmed_prompt": "What is photosynthesis?",
        "mode": "eco",
        "route_taken": "CACHE_HIT",
        "model_used": "cache",
        "tokens_baseline": 7,
        "tokens_actual": 0,
        "water_baseline_ml": 1.176,
        "water_actual_ml": 0.0,
        "water_saved_ml": 1.176,
        "cost_saved_usd": 0.000105,
        "latency_ms": 8,
    },
    {
        "raw_prompt": "Analyze and optimize this Python algorithm for finding prime numbers up to N",
        "slimmed_prompt": "Analyze and optimize this Python algorithm for finding prime numbers up to N",
        "mode": "normal",
        "route_taken": "LLM-Heavy",
        "model_used": "llama-3.3-70b-versatile",
        "tokens_baseline": 17,
        "tokens_actual": 17,
        "water_baseline_ml": 2.856,
        "water_actual_ml": 2.856,
        "water_saved_ml": 0.0,
        "cost_saved_usd": 0.0,
        "latency_ms": 1540,
        "days_ago": 0,
    },
    {
        "raw_prompt": "Summarize Q3 data center cooling efficiency report",
        "slimmed_prompt": "Summarize Q3 data center cooling efficiency report",
        "mode": "eco",
        "route_taken": "SLM-Eco",
        "model_used": "llama-3.1-8b-instant",
        "tokens_baseline": 12,
        "tokens_actual": 12,
        "water_baseline_ml": 2.419,
        "water_actual_ml": 0.363,
        "water_saved_ml": 2.06,
        "cost_saved_usd": 0.00021,
        "latency_ms": 380,
        "days_ago": 3,
    },
    {
        "raw_prompt": "What is Water Usage Effectiveness (WUE) in cloud regions?",
        "slimmed_prompt": "What is Water Usage Effectiveness (WUE) in cloud regions?",
        "mode": "eco",
        "route_taken": "CACHE_HIT",
        "model_used": "cache",
        "tokens_baseline": 11,
        "tokens_actual": 0,
        "water_baseline_ml": 2.15,
        "water_actual_ml": 0.0,
        "water_saved_ml": 2.15,
        "cost_saved_usd": 0.00019,
        "latency_ms": 9,
        "days_ago": 14,
    },
    {
        "raw_prompt": "Draft annual sustainability compliance summary for board",
        "slimmed_prompt": "Draft annual sustainability compliance summary for board",
        "mode": "eco",
        "route_taken": "SLM-Eco",
        "model_used": "llama-3.1-8b-instant",
        "tokens_baseline": 10,
        "tokens_actual": 10,
        "water_baseline_ml": 2.016,
        "water_actual_ml": 0.302,
        "water_saved_ml": 1.71,
        "cost_saved_usd": 0.000175,
        "latency_ms": 410,
        "days_ago": 95,
    },
]


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "providers": {
            "groq": providers.has_groq(),
            "gemini": providers.has_gemini(),
        },
    }


@app.get("/api/assumptions")
async def assumptions():
    """Expose exact backend constants for the 'How calculated' modal."""
    return engine.ASSUMPTIONS


@app.post("/api/infer")
async def infer(req: InferRequest):
    t0 = time.time()

    raw_prompt = req.prompt
    mode = req.mode
    region = req.region

    # 1. Token Slimmer
    slimmed = engine.slim_tokens(raw_prompt) if mode == "eco" else raw_prompt
    orig_input_tokens = engine.token_count(raw_prompt)
    actual_input_tokens = engine.token_count(slimmed)
    tokens_saved = orig_input_tokens - actual_input_tokens

    # 2. Semantic Cache Vault (eco mode only)
    cache_result = None
    if mode == "eco":
        cache_result = engine.cache_lookup(raw_prompt)

    if cache_result:
        row_id, cached_response, model_used = cache_result
        db.cache_increment_hit(row_id)
        route_taken = "CACHE_HIT"
        response_text = cached_response
        output_tokens = engine.token_count(response_text)
        telo = engine.compute_telemetry(
            orig_input_tokens, 0, output_tokens, route_taken, region
        )
    else:
        # 3. Complexity & Eco Router
        complexity = engine.classify_complexity(slimmed)
        route_taken = engine.choose_route(mode, complexity)

        # 4. Inference
        response_text, model_used, inp_toks, out_toks = await providers.infer(
            slimmed, route_taken
        )
        actual_input_tokens = inp_toks
        output_tokens = out_toks

        telo = engine.compute_telemetry(
            orig_input_tokens, actual_input_tokens, output_tokens, route_taken, region
        )

        # Store in semantic cache (eco mode, non-bypass)
        if mode == "eco" and route_taken != "LLM-Heavy":
            engine.cache_store(raw_prompt, response_text, model_used)

    latency_ms = int((time.time() - t0) * 1000)

    if mode == "normal":
        stage_states = {
            "slimmer": "BYPASSED",
            "cache": "BYPASSED",
            "router": "EXECUTED",
            "telemetry": "EXECUTED",
        }
        route_reason = "Normal AI mode — eco-optimizations bypassed; routed directly to LLM-Heavy."
    elif cache_result:
        stage_states = {
            "slimmer": "EXECUTED" if tokens_saved > 0 else "SKIPPED",
            "cache": "EXECUTED",
            "router": "BYPASSED",
            "telemetry": "EXECUTED",
        }
        route_reason = "Semantic cache hit (≥88% TF-IDF similarity) — zero model compute."
    else:
        stage_states = {
            "slimmer": "EXECUTED" if tokens_saved > 0 else "SKIPPED",
            "cache": "BYPASSED" if engine._is_bypass(raw_prompt) else "SKIPPED",
            "router": "EXECUTED",
            "telemetry": "EXECUTED",
        }
        route_reason = (
            "Simple prompt routed to lean SLM-Eco (85% less energy)."
            if route_taken == "SLM-Eco"
            else "Complex or technical prompt escalated to LLM-Heavy."
        )

    # Persist to query_logs
    db.log_query(
        raw_prompt=raw_prompt,
        slimmed_prompt=slimmed,
        mode=mode,
        route_taken=route_taken,
        model_used=model_used,
        tokens_baseline=orig_input_tokens,
        tokens_actual=actual_input_tokens if cache_result is None else 0,
        water_baseline_ml=telo["water_baseline_ml"],
        water_actual_ml=telo["water_actual_ml"],
        water_saved_ml=telo["water_saved_ml"],
        cost_saved_usd=telo["cost_saved_usd"],
        latency_ms=latency_ms,
    )

    provenance = (
        "demo"
        if (cache_result or model_used.startswith("mock-"))
        else "live"
    )

    return {
        "response": response_text,
        "trace": {
            "slimmed_prompt": slimmed,
            "tokens_baseline": orig_input_tokens,
            "tokens_actual": actual_input_tokens if cache_result is None else 0,
            "tokens_saved": tokens_saved,
            "route_taken": route_taken,
            "model_used": model_used,
            "water_baseline_ml": telo["water_baseline_ml"],
            "water_actual_ml": telo["water_actual_ml"],
            "water_saved_ml": telo["water_saved_ml"],
            "baseline_water_ml": telo["water_baseline_ml"],
            "baseline_cost_usd": telo["baseline_cost_usd"],
            "aquapulse_water_ml": telo["water_actual_ml"],
            "aquapulse_cost_usd": telo["aquapulse_cost_usd"],
            "savings_pct": telo["savings_pct"],
            "energy_kwh": telo["actual_energy_kwh"],
            "cost_saved_usd": telo["cost_saved_usd"],
            "latency_ms": latency_ms,
            "region": region,
            "stage_states": stage_states,
            "route_reason": route_reason,
            "input_type": "text",
            "provenance": provenance,
        },
    }


def _extract_document_text(raw_bytes: bytes, filename: str) -> str:
    """Safely extract readable text from uploaded documents without external dependencies."""
    try:
        text = raw_bytes.decode("utf-8")
        if text.strip():
            return text.strip()
    except UnicodeDecodeError:
        pass
    # Fallback for binary/PDF-like files: extract printable ASCII/UTF-8 runs
    import re
    printable = re.findall(r"[A-Za-z0-9 ,.;:!?()\-/'\"\n]{5,}", raw_bytes.decode("latin-1", errors="ignore"))
    extracted = " ".join(printable).strip()
    return extracted if extracted else f"Binary document '{filename}' ({len(raw_bytes)} bytes)"


@app.post("/api/infer-multimodal")
async def infer_multimodal(
    prompt: str = Form("Summarize this file"),
    mode: Literal["eco", "normal"] = Form("eco"),
    region: Literal["cool-eu", "hot-in", "closed-eu"] = Form("cool-eu"),
    source_type: Literal["document", "image", "camera"] = Form("document"),
    file: UploadFile = File(...),
):
    """Eco-routed multimodal endpoint for document uploads, image uploads, and camera captures.
    Never writes to semantic_cache so live text cache entries remain unpolluted."""
    t0 = time.time()
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(raw_bytes) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File exceeds 5 MB limit.")

    filename = file.filename or ("camera-capture.jpg" if source_type == "camera" else "upload")
    mime_type = file.content_type or "application/octet-stream"
    is_image = source_type in ("image", "camera") or mime_type.startswith("image/")

    raw_prompt = prompt.strip() or ("Describe this image" if is_image else "Summarize this document")
    slimmed = engine.slim_tokens(raw_prompt) if mode == "eco" else raw_prompt
    tokens_saved = engine.token_count(raw_prompt) - engine.token_count(slimmed)

    if is_image:
        simple_visual_kws = {"describe", "what", "read", "ocr", "caption", "label", "identify", "summary"}
        lower_p = slimmed.lower()
        is_simple_visual = (
            len(slimmed.split()) <= 15
            and engine.classify_complexity(slimmed) == "SIMPLE"
            and (any(k in lower_p for k in simple_visual_kws) or len(slimmed.split()) <= 6)
        )
        if mode == "normal":
            route_taken = "LLM-Heavy"
            route_reason = "Normal AI mode — visual input bypassed eco-routing and went to LLM-Heavy."
        elif is_simple_visual:
            route_taken = "SLM-Eco"
            route_reason = "Simple visual/OCR query routed to lean SLM-Eco vision path (no cache pollution)."
        else:
            route_taken = "LLM-Heavy"
            route_reason = "Complex visual analysis escalated to LLM-Heavy."

        orig_input_tokens = 258 + engine.token_count(raw_prompt)
        response_text, model_used, actual_input_tokens, output_tokens = await providers.infer_image(
            slimmed, raw_bytes, mime_type if mime_type.startswith("image/") else "image/jpeg",
            filename, source_type, route_taken
        )
        input_type = "camera" if source_type == "camera" else "image"
    else:
        extracted_text = _extract_document_text(raw_bytes, filename)
        doc_words = len(extracted_text.split())
        prompt_complexity = engine.classify_complexity(slimmed)
        doc_complex = doc_words > 120 or engine.classify_complexity(extracted_text[:1000]) == "COMPLEX"

        if mode == "normal":
            route_taken = "LLM-Heavy"
            route_reason = "Normal AI mode — document bypassed eco-routing and went to LLM-Heavy."
        elif prompt_complexity == "SIMPLE" and not doc_complex:
            route_taken = "SLM-Eco"
            route_reason = f"Lightweight document ({doc_words} words) extracted & routed via lean SLM-Eco."
        else:
            route_taken = "LLM-Heavy"
            route_reason = f"Complex or large document ({doc_words} words) escalated to LLM-Heavy."

        doc_token_est = min(doc_words, 300)
        orig_input_tokens = engine.token_count(raw_prompt) + max(1, int(doc_token_est * 1.3))
        response_text, model_used, actual_input_tokens, output_tokens = await providers.infer_document(
            slimmed, extracted_text, filename, route_taken
        )
        input_type = "document"

    telo = engine.compute_telemetry(
        orig_input_tokens, actual_input_tokens, output_tokens, route_taken, region
    )
    latency_ms = int((time.time() - t0) * 1000)

    stage_states = {
        "slimmer": "BYPASSED" if mode == "normal" else ("EXECUTED" if tokens_saved > 0 else "SKIPPED"),
        "cache": "BYPASSED",
        "router": "EXECUTED",
        "telemetry": "EXECUTED",
    }

    label_prefix = (
        "[Camera]" if input_type == "camera"
        else f"[Image: {filename}]" if input_type == "image"
        else f"[Doc: {filename}]"
    )
    logged_prompt = f"{label_prefix} {raw_prompt}"

    db.log_query(
        raw_prompt=logged_prompt,
        slimmed_prompt=f"{label_prefix} {slimmed}",
        mode=mode,
        route_taken=route_taken,
        model_used=model_used,
        tokens_baseline=orig_input_tokens,
        tokens_actual=actual_input_tokens,
        water_baseline_ml=telo["water_baseline_ml"],
        water_actual_ml=telo["water_actual_ml"],
        water_saved_ml=telo["water_saved_ml"],
        cost_saved_usd=telo["cost_saved_usd"],
        latency_ms=latency_ms,
    )

    provenance = "demo" if model_used.startswith("mock-") else "live"

    return {
        "response": response_text,
        "trace": {
            "slimmed_prompt": slimmed,
            "tokens_baseline": orig_input_tokens,
            "tokens_actual": actual_input_tokens,
            "tokens_saved": tokens_saved,
            "route_taken": route_taken,
            "model_used": model_used,
            "water_baseline_ml": telo["water_baseline_ml"],
            "water_actual_ml": telo["water_actual_ml"],
            "water_saved_ml": telo["water_saved_ml"],
            "baseline_water_ml": telo["water_baseline_ml"],
            "baseline_cost_usd": telo["baseline_cost_usd"],
            "aquapulse_water_ml": telo["water_actual_ml"],
            "aquapulse_cost_usd": telo["aquapulse_cost_usd"],
            "savings_pct": telo["savings_pct"],
            "energy_kwh": telo["actual_energy_kwh"],
            "cost_saved_usd": telo["cost_saved_usd"],
            "latency_ms": latency_ms,
            "region": region,
            "stage_states": stage_states,
            "route_reason": route_reason,
            "input_type": input_type,
            "provenance": provenance,
        },
    }


@app.post("/api/generate-image")
async def generate_image(req: GenerateImageRequest):
    """Eco-routed image generation with strict-qualifier image cache and local fallback."""
    t0 = time.time()
    raw_prompt = req.prompt.strip()
    mode = req.mode
    region = req.region
    effective_tier = "standard_hd" if mode == "normal" else req.quality_tier

    slimmed = engine.slim_tokens(raw_prompt) if mode == "eco" else raw_prompt
    orig_input_tokens = engine.token_count(raw_prompt)
    actual_input_tokens = engine.token_count(slimmed)
    tokens_saved = orig_input_tokens - actual_input_tokens

    cache_hit = None
    if mode == "eco":
        cache_hit = engine.image_cache_lookup(raw_prompt, effective_tier)

    if cache_hit:
        row_id, image_url, model_used = cache_hit
        db.image_cache_increment_hit(row_id)
        route_taken = "CACHE_HIT"
        response_text = f"Returned cached {effective_tier} visual for \"{raw_prompt}\" (0.00 mL compute water)."
        telo = engine.compute_image_telemetry(effective_tier, route_taken, region)
        stage_states = {
            "slimmer": "EXECUTED" if tokens_saved > 0 else "SKIPPED",
            "cache": "EXECUTED",
            "router": "BYPASSED",
            "telemetry": "EXECUTED",
        }
        route_reason = f"Strict-qualifier image cache hit (tier={effective_tier}, ≥88% match) — zero compute."
        provenance = "demo"
    else:
        image_url, response_text, model_used, provenance = providers.generate_eco_image(
            slimmed, effective_tier
        )
        route_taken = "SLM-Eco" if effective_tier == "eco_diagram" else "LLM-Heavy"
        telo = engine.compute_image_telemetry(effective_tier, route_taken, region)

        if mode == "eco" and not engine._is_bypass(raw_prompt):
            engine.image_cache_store(raw_prompt, effective_tier, image_url, model_used)

        if mode == "normal":
            stage_states = {
                "slimmer": "BYPASSED",
                "cache": "BYPASSED",
                "router": "EXECUTED",
                "telemetry": "EXECUTED",
            }
            route_reason = "Normal AI mode — bypassed cache & forced Standard HD image tier."
        elif effective_tier == "eco_diagram":
            stage_states = {
                "slimmer": "EXECUTED" if tokens_saved > 0 else "SKIPPED",
                "cache": "BYPASSED" if engine._is_bypass(raw_prompt) else "SKIPPED",
                "router": "EXECUTED",
                "telemetry": "EXECUTED",
            }
            route_reason = "Eco Diagram/Vector tier routed to low-compute SVG renderer (85% less energy)."
        else:
            stage_states = {
                "slimmer": "EXECUTED" if tokens_saved > 0 else "SKIPPED",
                "cache": "BYPASSED" if engine._is_bypass(raw_prompt) else "SKIPPED",
                "router": "EXECUTED",
                "telemetry": "EXECUTED",
            }
            route_reason = "Standard High-Detail image tier requested — higher compute & water footprint logged."

    latency_ms = int((time.time() - t0) * 1000)
    logged_prompt = f"[GenImage:{effective_tier}] {raw_prompt}"

    db.log_query(
        raw_prompt=logged_prompt,
        slimmed_prompt=f"[GenImage:{effective_tier}] {slimmed}",
        mode=mode,
        route_taken=route_taken,
        model_used=model_used,
        tokens_baseline=orig_input_tokens,
        tokens_actual=0 if cache_hit else actual_input_tokens,
        water_baseline_ml=telo["water_baseline_ml"],
        water_actual_ml=telo["water_actual_ml"],
        water_saved_ml=telo["water_saved_ml"],
        cost_saved_usd=telo["cost_saved_usd"],
        latency_ms=latency_ms,
    )

    return {
        "image_url": image_url,
        "response": response_text,
        "trace": {
            "slimmed_prompt": slimmed,
            "tokens_baseline": orig_input_tokens,
            "tokens_actual": 0 if cache_hit else actual_input_tokens,
            "tokens_saved": tokens_saved,
            "route_taken": route_taken,
            "model_used": model_used,
            "quality_tier": effective_tier,
            "water_baseline_ml": telo["water_baseline_ml"],
            "water_actual_ml": telo["water_actual_ml"],
            "water_saved_ml": telo["water_saved_ml"],
            "baseline_water_ml": telo["water_baseline_ml"],
            "baseline_cost_usd": telo["baseline_cost_usd"],
            "aquapulse_water_ml": telo["water_actual_ml"],
            "aquapulse_cost_usd": telo["aquapulse_cost_usd"],
            "savings_pct": telo["savings_pct"],
            "energy_kwh": telo["actual_energy_kwh"],
            "cost_saved_usd": telo["cost_saved_usd"],
            "latency_ms": latency_ms,
            "region": region,
            "stage_states": stage_states,
            "route_reason": route_reason,
            "input_type": "image_gen",
            "provenance": provenance,
        },
    }


@app.get("/api/telemetry")
async def telemetry():
    return db.get_telemetry()


@app.get("/api/telemetry/rollup")
async def telemetry_rollup(period: Literal["daily", "weekly", "monthly", "yearly"] = "daily"):
    """Aggregate persisted query_logs across daily, weekly, monthly, or yearly windows."""
    return db.get_telemetry_rollup(period)


@app.post("/api/seed")
async def seed():
    """Seed realistic historical demo logs into query_logs (tagged is_demo=1)."""
    from datetime import timedelta

    now = datetime.utcnow()
    for log in SEED_LOGS:
        days_ago = log.get("days_ago", 0)
        ts = now - timedelta(days=days_ago)
        db.log_query(
            raw_prompt=log["raw_prompt"],
            slimmed_prompt=log["slimmed_prompt"],
            mode=log["mode"],
            route_taken=log["route_taken"],
            model_used=log["model_used"],
            tokens_baseline=log["tokens_baseline"],
            tokens_actual=log["tokens_actual"],
            water_baseline_ml=log["water_baseline_ml"],
            water_actual_ml=log["water_actual_ml"],
            water_saved_ml=log["water_saved_ml"],
            cost_saved_usd=log["cost_saved_usd"],
            latency_ms=log["latency_ms"],
            is_demo=1,
            created_at=ts,
        )
    return {"seeded": len(SEED_LOGS), "status": "ok"}


# ---------------------------------------------------------------------------
# Static frontend (served from ../frontend/dist)
# ---------------------------------------------------------------------------

FRONTEND_DIST = Path(__file__).parent.parent / "frontend" / "dist"

if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        index = FRONTEND_DIST / "index.html"
        return FileResponse(
            str(index),
            headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
        )
