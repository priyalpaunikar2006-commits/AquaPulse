"""
providers.py — Groq/Gemini async client + deterministic offline fallback for AquaPulse.
"""

import os
import httpx
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

GROQ_BASE_URL = "https://api.groq.com/openai/v1/chat/completions"
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

# Models
GROQ_SLM = "llama-3.1-8b-instant"
GROQ_LLM = "llama-3.3-70b-versatile"
GEMINI_SLM = "gemini-2.0-flash-lite"
GEMINI_LLM = "gemini-2.0-flash"


# ---------------------------------------------------------------------------
# Deterministic offline mock responses
# ---------------------------------------------------------------------------

MOCK_RESPONSES = {
    # Simple/educational
    "photosynthesis": (
        "Photosynthesis is the biological process by which green plants, algae, "
        "and some bacteria convert light energy (usually from the sun) into chemical "
        "energy stored as glucose. The process occurs in chloroplasts and follows the "
        "general equation: 6CO₂ + 6H₂O + light energy → C₆H₁₂O₆ + 6O₂. "
        "It has two stages: the light-dependent reactions (in the thylakoid membranes) "
        "and the Calvin cycle (in the stroma)."
    ),
    "dbms": (
        "A Database Management System (DBMS) is software that manages the storage, "
        "retrieval, and manipulation of structured data. It provides an interface between "
        "users/applications and the underlying database. Examples include MySQL, PostgreSQL, "
        "Oracle, and SQLite. Key features include ACID transactions, concurrent access control, "
        "data integrity enforcement, and query optimization via SQL."
    ),
    "sick leave": (
        "Subject: Sick Leave Request\n\nDear [Manager's Name],\n\nI am writing to inform you "
        "that I am feeling unwell today and will be unable to come into the office. "
        "I would like to request a sick leave for [Date(s)].\n\nI will ensure that any urgent "
        "tasks are handed off appropriately and I will check my email periodically if needed. "
        "I expect to return by [Return Date].\n\nPlease let me know if you need any additional "
        "information.\n\nBest regards,\n[Your Name]"
    ),
    "sql": (
        "A recursive Common Table Expression (CTE) in SQL allows you to reference the CTE "
        "itself within its own definition. Structure:\n\n"
        "```sql\nWITH RECURSIVE cte_name AS (\n"
        "    -- Anchor member (base case)\n"
        "    SELECT id, parent_id, name, 1 AS level\n"
        "    FROM categories\n"
        "    WHERE parent_id IS NULL\n\n"
        "    UNION ALL\n\n"
        "    -- Recursive member\n"
        "    SELECT c.id, c.parent_id, c.name, cte.level + 1\n"
        "    FROM categories c\n"
        "    INNER JOIN cte_name cte ON c.parent_id = cte.id\n"
        ")\nSELECT * FROM cte_name ORDER BY level, id;\n```\n\n"
        "Common pitfalls: missing termination condition (infinite recursion), "
        "forgetting UNION ALL vs UNION, and not handling circular references. "
        "Use MAX_RECURSION hint in SQL Server or CYCLE clause in PostgreSQL 14+ to guard against loops."
    ),
    "machine learning": (
        "Machine learning (ML) is a subfield of artificial intelligence where algorithms "
        "learn patterns from data to make predictions or decisions without being explicitly programmed. "
        "Main categories:\n\n"
        "1. **Supervised Learning** — trained on labeled data (e.g., classification, regression)\n"
        "2. **Unsupervised Learning** — finds patterns in unlabeled data (e.g., clustering, PCA)\n"
        "3. **Reinforcement Learning** — agent learns via reward signals\n\n"
        "Key algorithms: Linear/Logistic Regression, Decision Trees, Random Forests, "
        "SVMs, Neural Networks, and Gradient Boosting (XGBoost, LightGBM)."
    ),
    "climate change": (
        "Climate change refers to long-term shifts in global temperatures and weather patterns. "
        "While some climate change is natural, since the mid-20th century human activities — "
        "primarily burning fossil fuels — have been the dominant driver. Effects include rising "
        "sea levels, increased frequency of extreme weather events, ecosystem disruptions, "
        "and threats to food security. Mitigation strategies include transitioning to renewable "
        "energy, improving energy efficiency, carbon capture, and international agreements like "
        "the Paris Accord."
    ),
    "api": (
        "An API (Application Programming Interface) is a set of rules and protocols that allows "
        "different software applications to communicate with each other. REST APIs use HTTP methods "
        "(GET, POST, PUT, DELETE) and typically exchange JSON data. Key concepts:\n\n"
        "- **Endpoint**: A specific URL that accepts requests\n"
        "- **Request/Response**: Client sends a request, server returns a response\n"
        "- **Authentication**: API keys, OAuth2, JWT tokens\n"
        "- **Rate Limiting**: Throttling to prevent abuse\n\n"
        "Example: `GET /api/users/123` returns user data for ID 123."
    ),
    "default": (
        "Thank you for your query. Based on the information provided, here is a comprehensive "
        "analysis:\n\n"
        "The topic you've raised is multifaceted and requires careful consideration of several "
        "key factors. From a technical perspective, the core principles involve systematic "
        "decomposition of the problem into manageable components, applying domain-specific "
        "knowledge, and validating outputs against established benchmarks.\n\n"
        "Key recommendations:\n"
        "1. Start with clearly defined objectives and success metrics\n"
        "2. Apply iterative refinement based on feedback loops\n"
        "3. Leverage existing frameworks and best practices\n"
        "4. Document assumptions and constraints throughout\n\n"
        "This approach ensures reliability, maintainability, and scalability of the solution."
    ),
}


def _mock_response(prompt: str) -> tuple[str, int, int]:
    """Return (response_text, input_tokens, output_tokens) deterministically."""
    prompt_lower = prompt.lower()
    response = MOCK_RESPONSES["default"]

    for keyword, text in MOCK_RESPONSES.items():
        if keyword != "default" and keyword in prompt_lower:
            response = text
            break

    # Deterministic token counts (aligned with engine.token_count: words * 1.3)
    input_tokens = max(1, int(len(prompt.split()) * 1.3))
    output_tokens = max(1, int(len(response.split()) * 1.3))
    return response, input_tokens, output_tokens


async def call_groq(prompt: str, model: str) -> tuple[str, int, int]:
    """Call Groq API; raises on failure."""
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 512,
        "temperature": 0.3,
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(GROQ_BASE_URL, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        input_tokens = usage.get("prompt_tokens", len(prompt.split()))
        output_tokens = usage.get("completion_tokens", len(content.split()))
        return content, input_tokens, output_tokens


async def call_gemini(prompt: str, model: str) -> tuple[str, int, int]:
    """Call Gemini API; raises on failure."""
    url = f"{GEMINI_BASE_URL}/{model}:generateContent?key={GEMINI_API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"maxOutputTokens": 512, "temperature": 0.3},
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        content = data["candidates"][0]["content"]["parts"][0]["text"]
        usage = data.get("usageMetadata", {})
        input_tokens = usage.get("promptTokenCount", len(prompt.split()))
        output_tokens = usage.get("candidatesTokenCount", len(content.split()))
        return content, input_tokens, output_tokens


async def infer(prompt: str, route: str) -> tuple[str, str, int, int]:
    """
    Route the prompt to the appropriate provider + model.
    Returns (response_text, model_used, input_tokens, output_tokens).
    Falls back to mock on any error or missing key.
    """
    use_slm = route == "SLM-Eco"

    if GROQ_API_KEY:
        model = GROQ_SLM if use_slm else GROQ_LLM
        try:
            resp, inp, out = await call_groq(prompt, model)
            return resp, model, inp, out
        except Exception:
            pass  # fall through to Gemini or mock

    if GEMINI_API_KEY:
        model = GEMINI_SLM if use_slm else GEMINI_LLM
        try:
            resp, inp, out = await call_gemini(prompt, model)
            return resp, model, inp, out
        except Exception:
            pass

    # Deterministic offline fallback
    model_name = ("mock-slm-8b" if use_slm else "mock-llm-70b")
    resp, inp, out = _mock_response(prompt)
    return resp, model_name, inp, out


def has_groq() -> bool:
    return bool(GROQ_API_KEY)


def has_gemini() -> bool:
    return bool(GEMINI_API_KEY)


async def call_gemini_vision(
    prompt: str, image_bytes: bytes, mime_type: str, model: str
) -> tuple[str, int, int]:
    """Call Gemini API with inline image bytes; raises on failure."""
    import base64

    url = f"{GEMINI_BASE_URL}/{model}:generateContent?key={GEMINI_API_KEY}"
    b64 = base64.b64encode(image_bytes).decode("ascii")
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": mime_type, "data": b64}},
                ]
            }
        ],
        "generationConfig": {"maxOutputTokens": 512, "temperature": 0.3},
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        content = data["candidates"][0]["content"]["parts"][0]["text"]
        usage = data.get("usageMetadata", {})
        input_tokens = usage.get("promptTokenCount", max(1, int(len(prompt.split()) * 1.3)) + 258)
        output_tokens = usage.get("candidatesTokenCount", max(1, int(len(content.split()) * 1.3)))
        return content, input_tokens, output_tokens


async def infer_document(
    prompt: str, extracted_text: str, filename: str, route: str
) -> tuple[str, str, int, int]:
    """Infer over extracted document text using existing text providers or deterministic fallback."""
    combined_prompt = (
        f"User request: {prompt}\n\n"
        f"Document ({filename}) excerpt:\n{extracted_text[:2500]}"
    )
    use_slm = route == "SLM-Eco"

    if GROQ_API_KEY or GEMINI_API_KEY:
        return await infer(combined_prompt, route)

    # Deterministic offline fallback tailored to document content
    words = extracted_text.split()
    preview = " ".join(words[:45]) + ("..." if len(words) > 45 else "")
    line_count = len(extracted_text.splitlines())
    resp = (
        f"Document Analysis ({filename} — {len(words)} words, {line_count} lines):\n\n"
        f"Summary based on your request (\"{prompt}\"):\n"
        f"• Extracted key excerpt: \"{preview}\"\n"
        f"• Processing path: {'Lightweight SLM-Eco text distillation' if use_slm else 'Full LLM-Heavy deep document reasoning'}\n"
        f"• Key takeaway: The document contains structured technical/operational context "
        f"and was processed without polluting the live semantic text cache."
    )
    model_name = "mock-slm-8b" if use_slm else "mock-llm-70b"
    input_tokens = max(1, int((len(prompt.split()) + min(len(words), 300)) * 1.3))
    output_tokens = max(1, int(len(resp.split()) * 1.3))
    return resp, model_name, input_tokens, output_tokens


async def infer_image(
    prompt: str,
    image_bytes: bytes,
    mime_type: str,
    filename: str,
    source_type: str,
    route: str,
) -> tuple[str, str, int, int]:
    """Infer over an uploaded image or live camera capture."""
    use_slm = route == "SLM-Eco"

    if GEMINI_API_KEY:
        model = GEMINI_SLM if use_slm else GEMINI_LLM
        try:
            resp, inp, out = await call_gemini_vision(prompt, image_bytes, mime_type, model)
            return resp, model, inp, out
        except Exception:
            pass

    size_kb = round(len(image_bytes) / 1024, 1)
    source_label = "Live Camera Capture" if source_type == "camera" else f"Uploaded Image ({filename})"
    resp = (
        f"Visual Inspection — {source_label} ({mime_type}, {size_kb} KB):\n\n"
        f"Prompt: \"{prompt}\"\n"
        f"• Eco-Routing Decision: {'Lightweight SLM-Eco visual/OCR pass (low-compute path)' if use_slm else 'LLM-Heavy multimodal visual reasoning'}\n"
        f"• Observation (Demo Mode): Image payload received cleanly ({size_kb} KB). "
        f"In live Gemini Vision mode, inline pixel frames are analyzed directly on the backend; "
        f"in offline Demo mode, AquaPulse simulates deterministic visual token overhead (258 image tokens + prompt) "
        f"so hydro-telemetry and cost receipts remain exact."
    )
    model_name = "mock-slm-vision" if use_slm else "mock-llm-vision"
    # Standard 258-token visual patch estimate + prompt tokens
    input_tokens = 258 + max(1, int(len(prompt.split()) * 1.3))
    output_tokens = max(1, int(len(resp.split()) * 1.3))
    return resp, model_name, input_tokens, output_tokens


def generate_eco_image(prompt: str, quality_tier: str) -> tuple[str, str, str, str]:
    """
    Generate a deterministic local SVG data URL for eco_diagram or standard_hd tiers.
    Returns (image_data_url, summary_text, model_used, provenance).
    Works 100% offline with $0 infrastructure overhead.
    """
    import base64
    import hashlib
    import html

    digest = hashlib.sha256(f"{quality_tier}:{prompt}".encode("utf-8")).hexdigest()
    seed_ints = [int(digest[i : i + 2], 16) for i in range(0, 16, 2)]
    safe_prompt = html.escape(prompt[:56] + ("..." if len(prompt) > 56 else ""))
    is_eco = quality_tier == "eco_diagram"

    if is_eco:
        bg1, bg2 = "#f0fdfa", "#ccfbf1"
        accent = "#0d9488"
        accent2 = "#059669"
        tier_label = "ECO DIAGRAM / VECTOR"
        model_used = "aquapulse-svg-eco-v1"
        shapes = []
        for idx in range(4):
            cx = 90 + idx * 110
            cy = 120 + ((seed_ints[idx] % 5) - 2) * 18
            shapes.append(
                f'<circle cx="{cx}" cy="{cy}" r="28" fill="white" stroke="{accent}" stroke-width="2.5"/>'
                f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" font-family="sans-serif" font-size="11" font-weight="600" fill="#0f172a">Node {idx + 1}</text>'
            )
            if idx > 0:
                prev_cy = 120 + ((seed_ints[idx - 1] % 5) - 2) * 18
                shapes.append(
                    f'<line x1="{cx - 82}" y1="{prev_cy}" x2="{cx - 28}" y2="{cy}" stroke="{accent2}" stroke-width="2" stroke-dasharray="4 3"/>'
                )
        visual_body = "\n".join(shapes)
    else:
        bg1, bg2 = "#0f172a", "#1e293b"
        accent = "#14b8a6"
        accent2 = "#f59e0b"
        tier_label = "STANDARD HD VISUAL"
        model_used = "aquapulse-hd-synth-v1"
        bars = []
        for idx in range(8):
            bx = 60 + idx * 52
            bh = 40 + (seed_ints[idx] % 110)
            by = 210 - bh
            color = accent if idx % 2 == 0 else accent2
            bars.append(
                f'<rect x="{bx}" y="{by}" width="32" height="{bh}" rx="6" fill="{color}" opacity="0.88"/>'
            )
        wave_y = 95 + (seed_ints[0] % 30)
        visual_body = (
            f'<path d="M 40 {wave_y} Q 160 {wave_y - 45} 280 {wave_y} T 500 {wave_y}" '
            f'fill="none" stroke="#38bdf8" stroke-width="3" opacity="0.75"/>\n' + "\n".join(bars)
        )

    title_fill = "#0f172a" if is_eco else "#f8fafc"
    sub_fill = "#475569" if is_eco else "#94a3b8"
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="520" height="260" viewBox="0 0 520 260">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{bg1}"/>
      <stop offset="100%" stop-color="{bg2}"/>
    </linearGradient>
  </defs>
  <rect width="520" height="260" rx="14" fill="url(#bg)"/>
  <rect x="18" y="16" width="175" height="22" rx="11" fill="{accent}" opacity="0.16"/>
  <text x="28" y="31" font-family="sans-serif" font-size="10" font-weight="700" fill="{accent}">{tier_label}</text>
  <text x="20" y="58" font-family="sans-serif" font-size="14" font-weight="700" fill="{title_fill}">{safe_prompt}</text>
  {visual_body}
  <text x="20" y="242" font-family="sans-serif" font-size="10" fill="{sub_fill}">AquaPulse Deterministic Local Renderer • Seed {digest[:8]}</text>
</svg>'''

    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    data_url = f"data:image/svg+xml;base64,{b64}"
    summary = (
        f"Generated {'lightweight vector/diagram' if is_eco else 'standard high-detail'} visual for \"{prompt}\" "
        f"using deterministic local renderer ({model_used})."
    )
    return data_url, summary, model_used, "demo"
