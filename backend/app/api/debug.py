from fastapi import APIRouter
from app.core.config import settings

router = APIRouter(prefix="/debug", tags=["debug"])

@router.get("/config")
def debug_config():
    # Don't leak secrets � just indicate presence.
    return {
        "groq_key_present": bool(settings.groq_api_key),
        "openai_key_present": bool(settings.openai_api_key),
        "embed_model": settings.embed_model,
        "dialect": settings.default_dialect,
        "db_path": settings.sandbox_db_path,
    }

from fastapi import Body
import json

from app.schema.registry import load_schema_doc
from app.api.generate import build_schema_context, _ensure_dict, _normalize_plan
from app.planner.groq_planner import llm_plan_raw

@router.post("/plan")
def debug_plan(body: dict = Body(...)):
    """
    Body:
    {
      "question": "...",
      "schema_id": "..."
    }
    Returns the raw LLM plan text, parsed JSON (if any), and normalized plan.
    """
    question = body.get("question", "")
    schema_id = body.get("schema_id")

    schema_doc = load_schema_doc(schema_id) if schema_id else {"tables": {}}
    schema_ctx = build_schema_context(question, schema_id, schema_doc)

    raw = llm_plan_raw(question, schema_ctx)
    parsed = None
    parse_error = None
    try:
        parsed = json.loads(raw)
    except Exception as e:
        parse_error = str(e)

    norm = None
    norm_error = None
    try:
        norm = _normalize_plan(_ensure_dict(parsed if parsed is not None else raw))
    except Exception as e:
        norm_error = str(e)

    return {
        "raw": raw,
        "parsed_ok": parsed is not None,
        "parse_error": parse_error,
        "parsed": parsed,
        "normalized_ok": norm is not None,
        "normalize_error": norm_error,
        "normalized": norm,
    }

from app.api.generate import build_schema_context, _ensure_dict, _normalize_plan, _ensure_joins
from app.schema.registry import load_schema_doc
from app.planner.groq_planner import llm_plan
from app.planner.rules_planner import plan as rules_plan
from app.sqlgen.ast_builder import build_sql

@router.post("/compile")
def debug_compile(body: dict = Body(...)):
    """
    Same pipeline as /generate, but only returns plan + SQL (no DB execution).
    Body: { "question": "...", "schema_id": "...", "dialect": "duckdb" }
    """
    question  = body.get("question", "")
    schema_id = body.get("schema_id")
    dialect   = body.get("dialect", "duckdb")

    schema_doc = load_schema_doc(schema_id) if schema_id else {"tables": {}}
    ctx = build_schema_context(question, schema_id, schema_doc)

    used_llm = True
    try:
        plan = _normalize_plan(_ensure_dict(llm_plan(question, ctx)))
    except Exception as e:
        used_llm = False
        plan = _normalize_plan(_ensure_dict(rules_plan(question, ctx)))

    plan = _ensure_joins(plan, schema_doc)
    sql = build_sql(plan, dialect=dialect)
    return {"used_llm": used_llm, "plan": plan, "sql": sql}
