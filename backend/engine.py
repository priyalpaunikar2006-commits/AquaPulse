"""
engine.py — Token Slimmer, Semantic Cache Vault, Complexity Router, and
            deterministic physics-based Hydro & Cost Telemetry for AquaPulse.

CRITICAL MATH SPEC (from PRD):
  Energy rates:
    Heavy LLM (Baseline): 0.0040 kWh / 1,000 tokens
    Lightweight SLM:      0.0006 kWh / 1,000 tokens
    Cache Hit:            0.0000 kWh

  Water Intensity Factors (L/kWh):
    standard_evaporative: 4.2
    water_stressed:       5.6  (hot/drought-prone region)
    closed_loop:          1.2

  Exact formulas:
    Baseline_Energy_kWh = (orig_input + output_tokens) / 1000 * 0.0040
    Baseline_Water_mL   = Baseline_Energy_kWh * Water_Factor * 1000
    Actual_Energy_kWh   = (input + output) / 1000 * Route_Energy_Rate
    Actual_Water_mL     = Actual_Energy_kWh * Water_Factor * 1000
    Water_Saved_mL      = round(Baseline_Water_mL - Actual_Water_mL, 2)

  Pricing (Demo Rates):
    Heavy LLM:  $0.005 / 1K input  + $0.015 / 1K output
    SLM-Eco:    $0.0002 / 1K input + $0.0006 / 1K output
    Cache Hit:  $0.0000
"""

import re
from typing import Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

import db

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SIMILARITY_THRESHOLD = 0.88

# Energy rates (kWh per 1,000 tokens)
ENERGY_RATE_LLM = 0.0040
ENERGY_RATE_SLM = 0.0006
ENERGY_RATE_CACHE = 0.0000

# Water intensity factors (L/kWh)
WATER_FACTOR = {
    "standard_evaporative": 4.2,
    "water_stressed": 5.6,   # hot/drought-prone (e.g., Mumbai)
    "closed_loop": 1.2,
}

# Region → water factor mapping
REGION_WATER_FACTOR = {
    "hot-in": "water_stressed",         # Mumbai 36°C — 5.6 L/kWh
    "cool-eu": "standard_evaporative",  # Stockholm 11°C — 4.2 L/kWh
    "closed-eu": "closed_loop",         # Closed-Loop Liquid Cooling — 1.2 L/kWh
}

# Image generation energy (kWh per image) and demo pricing (USD per image)
IMAGE_ENERGY_KWH = {
    "standard_hd": 0.0120,
    "eco_diagram": 0.0018,  # 85% less energy than standard HD
    "cache_hit": 0.0000,
}

IMAGE_PRICING_USD = {
    "standard_hd": 0.0400,
    "eco_diagram": 0.0040,
    "cache_hit": 0.0000,
}

# Demo pricing (USD per 1,000 tokens)
PRICING = {
    "LLM-Heavy": {"input": 0.005, "output": 0.015},
    "SLM-Eco":   {"input": 0.0002, "output": 0.0006},
    "CACHE_HIT": {"input": 0.0, "output": 0.0},
}

# Time-sensitive / creative bypass keywords
BYPASS_KEYWORDS = {
    "today", "latest", "news", "weather", "stock", "now",
    "write a poem", "story",
}

# Complexity keywords
COMPLEXITY_KEYWORDS = {
    "code", "debug", "algorithm", "architect", "analyze", "analyse",
    "prove", "sql", "python", "java", "step-by-step", "step by step",
}

# Token slimmer patterns (order matters)
SLIM_PATTERNS = [
    (r"(?i)\bhey\s+ai\b[,\s]*", ""),
    (r"(?i)\bplease\s+kindly\b[,\s]*", ""),
    (r"(?i)\bkindly\s+please\b[,\s]*", ""),
    (r"(?i)\bplease\b[,\s]*", ""),
    (r"(?i)\bkindly\b[,\s]*", ""),
    (r"(?i)\bcan\s+you\s+help\s+me\b[,\s]*", ""),
    (r"(?i)\bhey\b[,\s]*", ""),
    (r"\s{2,}", " "),
]

# ---------------------------------------------------------------------------
# Assumptions dict (exposed via GET /api/assumptions)
# ---------------------------------------------------------------------------

ASSUMPTIONS = {
    "energy_rates_kwh_per_1k_tokens": {
        "llm_heavy": ENERGY_RATE_LLM,
        "slm_eco": ENERGY_RATE_SLM,
        "cache_hit": ENERGY_RATE_CACHE,
    },
    "water_intensity_factors_L_per_kWh": WATER_FACTOR,
    "region_water_factor_mapping": REGION_WATER_FACTOR,
    "demo_pricing_usd_per_1k_tokens": PRICING,
    "similarity_threshold": SIMILARITY_THRESHOLD,
    "reference": (
        "UC Riverside benchmark: ~500 mL per 10-50 LLM queries; "
        "~80% cooling evaporation factor; combined on-site + off-site grid water."
    ),
}


# ---------------------------------------------------------------------------
# Token Slimmer
# ---------------------------------------------------------------------------

def slim_tokens(text: str) -> str:
    """Strip politeness/filler patterns while preserving core intent."""
    result = text
    for pattern, replacement in SLIM_PATTERNS:
        result = re.sub(pattern, replacement, result)
    return result.strip()


def token_count(text: str) -> int:
    """Approximate token count: words * 1.3."""
    return max(1, int(len(text.split()) * 1.3))


# ---------------------------------------------------------------------------
# Semantic Cache
# ---------------------------------------------------------------------------

def _normalize(text: str) -> str:
    """Lowercase + strip for cache key normalization."""
    return slim_tokens(text.lower().strip())


def _is_bypass(prompt: str) -> bool:
    """Return True if prompt should bypass cache (time-sensitive or creative)."""
    lower = prompt.lower()
    return any(kw in lower for kw in BYPASS_KEYWORDS)


def cache_lookup(prompt: str) -> Optional[tuple[int, str, str]]:
    """
    Returns (row_id, cached_response, model_used) if cache hit, else None.
    Skips lookup for time-sensitive / creative prompts.
    """
    if _is_bypass(prompt):
        return None

    normalized = _normalize(prompt)
    rows = db.cache_lookup(normalized)
    if not rows:
        return None

    cached_texts = [r["normalized_prompt"] for r in rows]
    all_texts = [normalized] + cached_texts

    try:
        vectorizer = TfidfVectorizer().fit(all_texts)
        vecs = vectorizer.transform(all_texts)
        query_vec = vecs[0]
        cached_vecs = vecs[1:]
        sims = cosine_similarity(query_vec, cached_vecs)[0]
        best_idx = int(np.argmax(sims))
        best_sim = float(sims[best_idx])
    except Exception:
        return None

    if best_sim >= SIMILARITY_THRESHOLD:
        row = rows[best_idx]
        return int(row["id"]), str(row["response"]), str(row["model_used"])
    return None


def cache_store(raw_prompt: str, response: str, model_used: str):
    """Store a new cache entry."""
    normalized = _normalize(raw_prompt)
    db.cache_insert(normalized, raw_prompt, response, model_used)


# ---------------------------------------------------------------------------
# Complexity Router
# ---------------------------------------------------------------------------

def classify_complexity(prompt: str) -> str:
    """Return 'COMPLEX' or 'SIMPLE'."""
    lower = prompt.lower()
    words = lower.split()
    if len(words) > 25:
        return "COMPLEX"
    if any(kw in lower for kw in COMPLEXITY_KEYWORDS):
        return "COMPLEX"
    return "SIMPLE"


def choose_route(mode: str, complexity: str) -> str:
    """
    Return route name:
      - 'normal' mode → always 'LLM-Heavy'
      - 'eco' mode + SIMPLE → 'SLM-Eco'
      - 'eco' mode + COMPLEX → 'LLM-Heavy'
    """
    if mode == "normal":
        return "LLM-Heavy"
    return "SLM-Eco" if complexity == "SIMPLE" else "LLM-Heavy"


# ---------------------------------------------------------------------------
# Hydro & Cost Telemetry (physics-based, deterministic)
# ---------------------------------------------------------------------------

def _water_factor_for_region(region: str) -> float:
    factor_key = REGION_WATER_FACTOR.get(region, "standard_evaporative")
    return WATER_FACTOR[factor_key]


def compute_telemetry(
    orig_input_tokens: int,
    actual_input_tokens: int,
    output_tokens: int,
    route_taken: str,
    region: str,
) -> dict:
    """
    Compute water and cost telemetry using the exact physics-based formulas from the PRD.
    Returns dict with all telemetry fields.
    """
    wf = _water_factor_for_region(region)

    # Baseline (always LLM-Heavy rate)
    baseline_energy = (orig_input_tokens + output_tokens) / 1000 * ENERGY_RATE_LLM
    baseline_water_ml = baseline_energy * wf * 1000

    # Actual energy based on route
    if route_taken == "CACHE_HIT":
        energy_rate = ENERGY_RATE_CACHE
    elif route_taken == "SLM-Eco":
        energy_rate = ENERGY_RATE_SLM
    else:  # LLM-Heavy
        energy_rate = ENERGY_RATE_LLM

    actual_energy = (actual_input_tokens + output_tokens) / 1000 * energy_rate
    actual_water_ml = actual_energy * wf * 1000
    water_saved_ml = round(baseline_water_ml - actual_water_ml, 2)

    # Cost calculation (demo rates)
    if route_taken == "CACHE_HIT":
        baseline_cost = (orig_input_tokens / 1000 * PRICING["LLM-Heavy"]["input"] +
                         output_tokens / 1000 * PRICING["LLM-Heavy"]["output"])
        actual_cost = 0.0
    elif route_taken == "SLM-Eco":
        baseline_cost = (orig_input_tokens / 1000 * PRICING["LLM-Heavy"]["input"] +
                         output_tokens / 1000 * PRICING["LLM-Heavy"]["output"])
        actual_cost = (actual_input_tokens / 1000 * PRICING["SLM-Eco"]["input"] +
                       output_tokens / 1000 * PRICING["SLM-Eco"]["output"])
    else:  # LLM-Heavy
        baseline_cost = (orig_input_tokens / 1000 * PRICING["LLM-Heavy"]["input"] +
                         output_tokens / 1000 * PRICING["LLM-Heavy"]["output"])
        actual_cost = baseline_cost  # same route, no savings

    cost_saved_usd = round(baseline_cost - actual_cost, 6)
    savings_pct = round((water_saved_ml / baseline_water_ml) * 100, 1) if baseline_water_ml > 0 else 0.0

    return {
        "baseline_energy_kwh": round(baseline_energy, 6),
        "actual_energy_kwh": round(actual_energy, 6),
        "water_factor_L_per_kWh": wf,
        "water_baseline_ml": round(baseline_water_ml, 4),
        "water_actual_ml": round(actual_water_ml, 4),
        "water_saved_ml": water_saved_ml,
        "baseline_cost_usd": round(baseline_cost, 6),
        "aquapulse_cost_usd": round(actual_cost, 6),
        "cost_saved_usd": cost_saved_usd,
        "savings_pct": savings_pct,
    }


# ---------------------------------------------------------------------------
# Eco-Routed Image Cache & Telemetry
# ---------------------------------------------------------------------------

def image_cache_lookup(prompt: str, quality_tier: str) -> Optional[tuple[int, str, str]]:
    """Strict-qualifier image cache lookup: matches quality_tier + TF-IDF >= 0.88."""
    if _is_bypass(prompt):
        return None
    normalized = _normalize(prompt)
    rows = db.image_cache_lookup(quality_tier)
    if not rows:
        return None

    cached_texts = [r["normalized_prompt"] for r in rows]
    all_texts = [normalized] + cached_texts
    try:
        vectorizer = TfidfVectorizer().fit(all_texts)
        vecs = vectorizer.transform(all_texts)
        sims = cosine_similarity(vecs[0], vecs[1:])[0]
        best_idx = int(np.argmax(sims))
        best_sim = float(sims[best_idx])
    except Exception:
        return None

    if best_sim >= SIMILARITY_THRESHOLD:
        row = rows[best_idx]
        return int(row["id"]), str(row["image_data_url"]), str(row["model_used"])
    return None


def image_cache_store(raw_prompt: str, quality_tier: str, image_data_url: str, model_used: str):
    normalized = _normalize(raw_prompt)
    db.image_cache_insert(normalized, quality_tier, raw_prompt, image_data_url, model_used)


def compute_image_telemetry(quality_tier: str, route_taken: str, region: str) -> dict:
    """Compute deterministic water, energy, and cost telemetry for image generation."""
    wf = _water_factor_for_region(region)
    baseline_energy = IMAGE_ENERGY_KWH["standard_hd"]
    baseline_water_ml = baseline_energy * wf * 1000
    baseline_cost = IMAGE_PRICING_USD["standard_hd"]

    if route_taken == "CACHE_HIT":
        actual_energy = IMAGE_ENERGY_KWH["cache_hit"]
        actual_cost = IMAGE_PRICING_USD["cache_hit"]
    elif quality_tier == "eco_diagram":
        actual_energy = IMAGE_ENERGY_KWH["eco_diagram"]
        actual_cost = IMAGE_PRICING_USD["eco_diagram"]
    else:
        actual_energy = IMAGE_ENERGY_KWH["standard_hd"]
        actual_cost = IMAGE_PRICING_USD["standard_hd"]

    actual_water_ml = actual_energy * wf * 1000
    water_saved_ml = round(baseline_water_ml - actual_water_ml, 2)
    cost_saved_usd = round(baseline_cost - actual_cost, 6)
    savings_pct = round((water_saved_ml / baseline_water_ml) * 100, 1) if baseline_water_ml > 0 else 0.0

    return {
        "baseline_energy_kwh": round(baseline_energy, 6),
        "actual_energy_kwh": round(actual_energy, 6),
        "water_factor_L_per_kWh": wf,
        "water_baseline_ml": round(baseline_water_ml, 4),
        "water_actual_ml": round(actual_water_ml, 4),
        "water_saved_ml": water_saved_ml,
        "baseline_cost_usd": round(baseline_cost, 6),
        "aquapulse_cost_usd": round(actual_cost, 6),
        "cost_saved_usd": cost_saved_usd,
        "savings_pct": savings_pct,
    }
