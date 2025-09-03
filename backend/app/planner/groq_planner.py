import json, re, httpx
from app.core.config import settings

SYSTEM = "You produce JSON plans for SELECT-only SQL. Only use provided tables/columns. No DDL/DML. No table/column invention. Reflect NL constraints as SQL boolean expressions in `filters`."

USER_TPL = """Schema context:
{schema}

Question:
{question}

Return ONLY valid JSON with keys: tables, joins, selects, filters, group_by, order_by, limit."""

_json_block = re.compile(r"\{.*\}", re.S)

def _coerce_json(text: str) -> dict:
    try:
        return json.loads(text)
    except Exception:
        m = _json_block.search(text)
        if not m:
            raise ValueError(f"Planner did not return JSON: {text[:200]}...")
        return json.loads(m.group(0))

def _escape_braces(s: str) -> str:
    # Prevent str.format from interpreting user braces as placeholders
    return s.replace("{", "{{").replace("}", "}}")

def _call_groq(model: str, question: str, schema_context: str) -> dict:
    payload = {
        "model": model,
        "temperature": 0.1,
        "max_tokens": 800,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM},
            {
                "role": "user",
                "content": USER_TPL.format(
                    schema=_escape_braces(schema_context or ""),
                    question=_escape_braces(question or "")
                ),
            },
        ],
    }
    headers = {
        "Authorization": f"Bearer {settings.groq_api_key}",
        "Content-Type": "application/json",
    }
    with httpx.Client(timeout=60) as client:
        r = client.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers)
        if r.status_code >= 400:
            raise RuntimeError(f"Groq error {r.status_code}: {r.text}")
        txt = r.json()["choices"][0]["message"]["content"].strip()
    return _coerce_json(txt)

def llm_plan(question: str, schema_context: str) -> dict:
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY missing")
    candidates = [
        getattr(settings, "groq_model", "llama-3.3-70b-versatile"),
        "llama-3.3-70b-versatile",
        "llama-3.1-8b-instant",
    ]
    last_err = None
    for m in candidates:
        try:
            return _call_groq(m, question, schema_context)
        except Exception as e:
            last_err = e
    raise RuntimeError(str(last_err))

def llm_plan_raw(question: str, schema_context: str) -> str:
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY missing")
    model = getattr(settings, "groq_model", "llama-3.3-70b-versatile")
    payload = {
        "model": model,
        "temperature": 0.1,
        "max_tokens": 800,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM},
            {
                "role": "user",
                "content": USER_TPL.format(
                    schema=_escape_braces(schema_context or ""),
                    question=_escape_braces(question or "")
                ),
            },
        ],
    }
    headers = {
        "Authorization": f"Bearer {settings.groq_api_key}",
        "Content-Type": "application/json",
    }
    with httpx.Client(timeout=60) as client:
        r = client.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers)
        if r.status_code >= 400:
            raise RuntimeError(f"Groq error {r.status_code}: {r.text}")
        return r.json()["choices"][0]["message"]["content"].strip()
