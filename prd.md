# PRODUCT REQUIREMENTS DOCUMENT (PRD): AQUAPULSE

## 1. SYSTEM OBJECTIVE & ARCHITECTURE

Build **AquaPulse**, a full-stack B2B AI Inference Gateway & Hydro-Telemetry Web App that optimizes prompt execution to reduce data center freshwater consumption and API compute costs.

* **Tech Stack:** Python 3.11+ (`FastAPI`, `uvicorn`, `httpx`, `sqlite3`, `scikit-learn`) + Single-Page Frontend (`React 18` via Vite + `Tailwind CSS` + `Lucide Icons` + `Chart.js` / `react-chartjs-2`).

* **Execution Mode:** Dual-mode operation: uses live `GROQ_API_KEY` / `GEMINI_API_KEY` if present in `.env`, or automatically falls back to deterministic local mock inference so the demo never fails offline.

* **Auth:** None (open single-workspace MVP for hackathon demo).

## 2. DIRECTORY STRUCTURE

```
aquapulse/
├── backend/
│   ├── main.py              # FastAPI app, CORS, static mount, API routes
│   ├── engine.py            # Token Slimmer, Semantic Cache, Complexity Router, Water/Cost Math
│   ├── providers.py         # Groq/Gemini async client + deterministic offline fallback
│   ├── db.py                # SQLite init, cache lookup, telemetry persistence
│   ├── requirements.txt     # fastapi, uvicorn, httpx, scikit-learn, pydantic, python-dotenv
│   └── .env.example         # GROQ_API_KEY=, GEMINI_API_KEY=, SIMILARITY_THRESHOLD=0.88
├── frontend/
│   ├── package.json
│   ├── index.html
│   └── src/
│       ├── App.jsx          # Main layout: Top KPI Bar + Playground Tab + ESG Dashboard Tab
│       ├── components/
│       │   ├── PipelineVisualizer.jsx  # 4-step animated execution trace
│       │   └── TelemetryCharts.jsx     # Water saved & routing distribution charts
│       └── main.jsx
└── PRD.md

```

## 3. DATABASE SCHEMA (`backend/aquapulse.db` — SQLite)

| Table | Columns & Types | Purpose | 
| ----- | ----- | ----- | 
| `semantic_cache` | `id INTEGER PK`, `normalized_prompt TEXT`, `raw_prompt TEXT`, `response TEXT`, `model_used TEXT`, `hit_count INTEGER DEFAULT 0`, `created_at TIMESTAMP` | Stores deterministic/factual Q&A for zero-compute cache hits | 
| `query_logs` | `id INTEGER PK`, `raw_prompt TEXT`, `slimmed_prompt TEXT`, `mode TEXT`, `route_taken TEXT`, `model_used TEXT`, `tokens_baseline INTEGER`, `tokens_actual INTEGER`, `water_baseline_ml REAL`, `water_actual_ml REAL`, `water_saved_ml REAL`, `cost_saved_usd REAL`, `latency_ms INTEGER`, `created_at TIMESTAMP` | Audit ledger for live telemetry & ESG dashboard | 

## 4. CORE ALGORITHMS & TELEMETRY FORMULAS (`backend/engine.py`)

1. **Token Slimmer:** Strip politeness/filler regex patterns (`please`, `kindly`, `hey ai`, `can you help me`, extra whitespace) while preserving core intent; record `tokens_baseline` vs `tokens_actual` (`len(text.split()) * 1.3`).

2. **Semantic Cache Vault:** Bypass caching if prompt contains time-sensitive keywords (`today`, `latest`, `news`, `weather`, `stock`, `now`) or creative generation verbs (`write a poem`, `story`). Otherwise compute TF-IDF cosine similarity against `semantic_cache.normalized_prompt`. If max similarity `>= 0.88` and `mode == "eco"`, return cached response (`route_taken = "CACHE_HIT"`, `water_actual_ml = 0.0`).

3. **Complexity & Eco Router:**

   * Score complexity: mark `COMPLEX` if prompt length `> 25 words` OR contains keywords (`code`, `debug`, `algorithm`, `architect`, `analyze`, `prove`, `sql`, `python`, `java`, `step-by-step`); else `SIMPLE`.

   * If `mode == "normal"`: always route to `LLM-Heavy` without slimming or caching.

   * If `mode == "eco"`: route `SIMPLE` -> `SLM-Eco` (`llama-3.1-8b-instant` / `gemini-2.0-flash-lite`); route `COMPLEX` -> `LLM-Heavy` (`llama-3.3-70b-versatile` / `gemini-2.0-flash`).

4. **Hydro & Cost Telemetry Constants:**

   * Baseline rate: `0.045 mL/token` (calibrated to UC Riverside benchmark: \~500 mL per 10–50 queries including cooling + power; \~80% cooling evaporation factor) and `$0.000015/token`.

   * `SLM-Eco` rate: `0.006 mL/token` (\~87% reduction) and `$0.000001/token`.

   * `CACHE_HIT` rate: `0.0 mL` and `$0.0`.

   * `water_saved_ml = max(0.0, water_baseline_ml - water_actual_ml)`.

## 5. API SPECIFICATION (`backend/main.py`)

| Method & Route | Request Payload / Params | Response JSON | 
| ----- | ----- | ----- | 
| `GET /api/health` | None | `{"status": "ok", "providers": {"groq": bool, "gemini": bool}}` | 
| `POST /api/infer` | `{"prompt": str, "mode": "eco" | "normal", "region": "cool-eu" | "hot-in"}` | `{"response": str, "trace": {"slimmed_prompt": str, "tokens_saved": int, "route_taken": str, "model_used": str, "water_baseline_ml": float, "water_actual_ml": float, "water_saved_ml": float, "cost_saved_usd": float, "latency_ms": int}}` | 
| `GET /api/telemetry` | None | `{"totals": {"queries": int, "water_saved_ml": float, "cost_saved_usd": float, "cache_hits": int, "slm_routes": int, "llm_routes": int}, "recent_logs": [...]}` | 
| `POST /api/seed` | None | Seeds 8 realistic enterprise/ed-tech demo logs into `query_logs` for instant chart visualization. | 

## 6. FRONTEND UI & USER FLOW (`frontend/src/App.jsx`)

* **Visual Theme:** Clean, high-trust DeepTech / Eco-Enterprise aesthetic — crisp white/slate-50 background, deep ocean-teal (`#0D9488`) and slate-900 typography, subtle glass cards, zero neon clutter.

* **Persistent Header:** Brand mark **AquaPulse**, Live Global Counters (`Total Water Saved (mL)`, `API Spend Saved ($)`, `Cache Hit Rate (%)`), and a prominent **"Normal AI vs. AquaPulse Eco-Mode"** toggle switch.

* **Tab 1 — Inference Playground:**

  * Left column: Prompt input box, 4 quick-test preset chips (*"What is photosynthesis?"* \[Cache/Simple\], *"Write a sick leave email"* \[SLM Route\], *"Debug a recursive SQL CTE query"* \[LLM Route\], *"Hey AI please kindly tell me what is DBMS?"* \[Token Slimmer demo\]), and Region selector (`Mumbai 36°C — High WUE` vs `Stockholm 11°C — Low WUE`).

  * Right column: **4-Stage Live Pipeline Visualizer** (`1. Token Slimmer` -> `2. Semantic Cache` -> `3. Complexity Router` -> `4. Hydro-Telemetry`), side-by-side comparison badge (`Normal: X mL` vs `AquaPulse: Y mL — Z% Saved`), and formatted AI response.

* **Tab 2 — Enterprise ESG & Cost Dashboard:**

  * Summary metric cards, Bar Chart comparing `Baseline Water vs. AquaPulse Water`, Doughnut Chart showing `Routing Split (Cache vs. SLM vs. LLM)`, and an auditable `ESG Query Ledger` table.

## 7. OUT OF SCOPE (STRICT BOUNDARIES)

* Do NOT add user authentication, OAuth, Stripe billing, Dockerfiles, or external vector DBs (Pinecone/Chroma/Redis).

* Do NOT use dark hacker themes or generic chat-only UIs without telemetry visualization.

* Do NOT require paid API keys to run; offline fallback mode must produce realistic, distinct responses for every preset and arbitrary prompt.

## 8. PHASED BUILD & VERIFICATION PLAN

* **Phase 1 (Setup & DB):** Create folder structure, `requirements.txt`, `db.py`, and initialize SQLite tables.

  * *Verify:* `cd backend && python -c "import db; db.init_db(); print('DB_OK')"`

* **Phase 2 (Backend Engine & API):** Implement `providers.py`, `engine.py`, and `main.py` with all 4 endpoints and seed logic.

  * *Verify:* `cd backend && uvicorn main:app --port 8000 & sleep 2 && curl -s -X POST http://localhost:8000/api/infer -H "Content-Type: application/json" -d '{"prompt":"Hey please kindly explain photosynthesis","mode":"eco","region":"hot-in"}' | grep "water_saved_ml"`

* **Phase 3 (Frontend UI):** Scaffold Vite + React + Tailwind + Chart.js app with Playground, Pipeline Visualizer, Mode Toggle, and ESG Dashboard.

  * *Verify:* `cd frontend && npm install && npm run build`

* **Phase 4 (End-to-End Integration):** Connect frontend to `http://localhost:8000`, trigger `/api/seed` on first load if DB is empty, and verify duplicate prompt triggers `CACHE_HIT` with `0.0` actual water.

  * *Verify:* Run both servers and execute two identical `POST /api/infer` calls confirming second call returns `"route_taken":"CACHE_HIT"`.



  CRITICAL MATH & TELEMETRY SPEC FOR backend/pipeline.py (DO NOT USE RANDOM NUMBERS):

Use this exact deterministic physics-based formula for Water & Cost estimation:
1. Energy per 1,000 tokens (kWh):
   - Heavy LLM (Baseline): 0.0040 kWh per 1,000 tokens (input + output)
   - Lightweight SLM: 0.0006 kWh per 1,000 tokens (85% less energy than LLM)
   - Cache Hit (new_model_calls = 0): 0.0000 kWh (0 new inference compute)

2. Total Water Intensity Factor (Liters per kWh, combining on-site cooling + off-site power):
   - standard_evaporative: 4.2 L/kWh (derived from ~1.8 L/kWh on-site cooling + ~2.4 L/kWh grid power water, matching ~16.8 mL per 1,000-token LLM query / ~500 mL per 30 queries)
   - water_stressed: 5.6 L/kWh (hot/drought-prone region multiplier)
   - closed_loop: 1.2 L/kWh (minimal on-site evaporation, mostly grid power water)

3. Exact Formula per Request:
   - Total Tokens = input_tokens + output_tokens
   - Baseline_Energy_kWh = (original_input_tokens + output_tokens) / 1000 * 0.0040
   - Baseline_Water_mL = Baseline_Energy_kWh * Water_Factor_L_per_kWh * 1000
   - Actual_Energy_kWh = (Total_Tokens / 1000) * Route_Energy_Rate (0.0 if cache_hit, 0.0006 if slm_route, 0.0040 if llm_route)
   - Actual_Water_mL = Actual_Energy_kWh * Water_Factor_L_per_kWh * 1000
   - Water_Saved_mL = round(Baseline_Water_mL - Actual_Water_mL, 2)

4. Demo Pricing Rates (clearly labeled "Demo Rate" in UI):
   - Heavy LLM: $0.005 per 1K input tokens, $0.015 per 1K output tokens
   - Lightweight SLM: $0.0002 per 1K input tokens, $0.0006 per 1K output tokens
   - Cache Hit: $0.0000

5. Expose these exact constants in GET /api/assumptions so the "How calculated" modal renders the live backend constants dynamically.