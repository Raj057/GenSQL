from fastapi import APIRouter, HTTPException
from pathlib import Path
import json
import re
import sqlglot

from app.models.io import GenerateRequest, GenerateResponse
from app.schema.registry import load_schema_doc
from app.planner.rules_planner import plan as rules_plan
from app.planner.groq_planner import llm_plan
from app.sqlgen.ast_builder import build_sql
from app.sqlgen.guardrails import assert_safe
from app.exec.sandbox import preview
from app.core.config import settings
from app.rag.retrieve import retrieve as rag_retrieve

router = APIRouter(prefix="", tags=["generate"])

# ----------------------------
# Schema context helpers
# ----------------------------

def schema_text_from_doc(doc: dict) -> str:
    if doc.get("tables"):
        lines = []
        for tname, tinfo in doc["tables"].items():
            cols = ", ".join([c["name"] for c in tinfo["columns"]])
            lines.append(f"Table {tname} with columns: {cols}")
        return "\n".join(lines)
    if doc.get("ddl"):
        return doc["ddl"]
    return ""

def build_schema_context(question: str, schema_id: str | None, doc: dict) -> str:
    if not schema_id:
        return schema_text_from_doc(doc)
    idx_path = Path(f".data/index/{schema_id}.faiss")
    if idx_path.exists() and idx_path.with_suffix(".meta.json").exists():
        hits = rag_retrieve(question, str(idx_path), k=6)
        texts = []
        for h in hits:
            if isinstance(h, dict):
                texts.append(h.get("text", ""))
        return "\n".join(t for t in texts if t)
    return schema_text_from_doc(doc)

# ----------------------------
# Plan coercion & normalization
# ----------------------------

def _ensure_dict(x):
    if isinstance(x, dict):
        return x
    if isinstance(x, str):
        try:
            return json.loads(x)
        except Exception:
            return {}
    return {}

def _normalize_plan(p: dict) -> dict:
    """
    Coerce LLM/rules output into a canonical dict the AST can consume.
    Accepts a variety of shapes and normalizes to:
      - tables: list[str]
      - selects: list[ str | dict ], (AST tolerates both)
      - joins: list[ {left_table,right_table,left_on,right_on,type} ]
      - filters: list[ str | {"expr": str} ]
      - order_by: list[[expr, DIR]] (strings also OK in AST, but normalized here)
      - limit: int | None
    """
    if not isinstance(p, dict):
        return {}

    # Support single "table" -> "tables"
    if "tables" not in p and isinstance(p.get("table"), str):
        p["tables"] = [p["table"]]

    # Defaults
    p.setdefault("tables", [])
    p.setdefault("selects", [])
    p.setdefault("joins", [])
    p.setdefault("filters", [])
    p.setdefault("group_by", [])
    p.setdefault("order_by", [])

    # tables: coerce to list
    if isinstance(p["tables"], str):
        p["tables"] = [p["tables"]]

    # --- JOINS ---
    norm_joins = []
    for j in p.get("joins", []) or []:
        if isinstance(j, dict):
            # Common variants
            lt = j.get("left_table") or j.get("left") or j.get("leftTable") or j.get("table1")
            rt = j.get("right_table") or j.get("right") or j.get("rightTable") or j.get("table2") or j.get("table")
            lo = j.get("left_on") or j.get("leftKey") or j.get("left_key") or j.get("on_left") or j.get("leftOn")
            ro = j.get("right_on") or j.get("rightKey") or j.get("right_key") or j.get("on_right") or j.get("rightOn")

            # If a single "condition": "A.x = B.y", split it
            cond = j.get("condition") or j.get("on")
            if cond and (not lo or not ro):
                m = re.search(r"([A-Za-z0-9_]+)\.([A-Za-z0-9_]+)\s*=\s*([A-Za-z0-9_]+)\.([A-Za-z0-9_]+)", cond)
                if m:
                    lt = lt or m.group(1)
                    rt = rt or m.group(3)
                    lo = lo or m.group(2)
                    ro = ro or m.group(4)

            # Infer left_table if missing (use first table as default)
            if not lt and rt and p["tables"]:
                lt = p["tables"][0]

            jt = (j.get("type") or j.get("join") or "inner").lower()

            if lt and rt and lo and ro:
                norm_joins.append({
                    "left_table": str(lt),
                    "right_table": str(rt),
                    "left_on": str(lo).split(".")[-1],
                    "right_on": str(ro).split(".")[-1],
                    "type": jt
                })
            # else: skip silently

        elif isinstance(j, str):
            # Very loose parser: "... join X on A.k = X.k ..."
            m = re.search(r"join\s+([A-Za-z0-9_]+).*?on\s+([A-Za-z0-9_\.]+)\s*=\s*([A-Za-z0-9_\.]+)", j, re.I)
            if m:
                rt = m.group(1)
                left_on, right_on = m.group(2), m.group(3)
                lt = left_on.split(".")[0] if "." in left_on else (p["tables"][0] if p["tables"] else None)
                if lt:
                    norm_joins.append({
                        "left_table": str(lt),
                        "right_table": str(rt),
                        "left_on": left_on.split(".")[-1],
                        "right_on": right_on.split(".")[-1],
                        "type": "inner"
                    })
            # else: skip
        # else: skip
    p["joins"] = norm_joins

    # --- ORDER BY ---
    ob = []
    for item in p.get("order_by", []) or []:
        if isinstance(item, str):
            parts = item.strip().rsplit(" ", 1)
            if len(parts) == 2 and parts[1].upper() in {"ASC", "DESC"}:
                ob.append([parts[0], parts[1].upper()])
            else:
                ob.append([item, "ASC"])
        elif isinstance(item, list) and item:
            col = item[0]
            dir_ = (item[1] if len(item) > 1 else "ASC").upper()
            ob.append([col, dir_])
        elif isinstance(item, dict):
            col = item.get("column") or item.get("col") or item.get("expr")
            dir_ = (item.get("order") or item.get("direction") or "ASC").upper()
            if col:
                ob.append([col, dir_])
    if ob:
        p["order_by"] = ob

    # --- LIMIT ---
    if "limit" in p:
        try:
            p["limit"] = int(p["limit"])
        except Exception:
            p["limit"] = None

    return p

# ----------------------------
# Join inference safety net
# ----------------------------

_DOTTED = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)\b")

def _schema_columns(schema_doc: dict, table: str) -> set[str]:
    try:
        return {c["name"] for c in (schema_doc.get("tables", {}).get(table, {}).get("columns", []))}
    except Exception:
        return set()

def _infer_join_pair(left: str, right: str, schema_doc: dict):
    """
    Try common FK patterns to join `left` -> `right`.
    Returns a join dict or None.
    """
    left_cols  = _schema_columns(schema_doc, left)
    right_cols = _schema_columns(schema_doc, right)
    if not left_cols or not right_cols:
        return None

    # 1) left.id -> right.<singular(left)>_id
    singular = left[:-1] if left.endswith("s") and len(left) > 1 else left
    candidates = [f"{singular}_id", f"{left}_id", f"{singular}Id", f"{left}Id"]
    for rk in candidates:
        if "id" in left_cols and rk in right_cols:
            return {
                "left_table": left,
                "right_table": right,
                "left_on": "id",
                "right_on": rk,
                "type": "inner",
            }

    # 2) right.id -> left.<singular(right)>_id
    singular_r = right[:-1] if right.endswith("s") and len(right) > 1 else right
    candidates_r = [f"{singular_r}_id", f"{right}_id", f"{singular_r}Id", f"{right}Id"]
    for lk in candidates_r:
        if "id" in right_cols and lk in left_cols:
            return {
                "left_table": right,
                "right_table": left,
                "left_on": "id",
                "right_on": lk,
                "type": "inner",
            }
    return None

def _tables_mentioned_in_exprs(items) -> set[str]:
    """
    Scan strings and dicts with 'expr'/'column'/'col' for dotted identifiers like t.col
    and return the set of table names mentioned.
    """
    tables = set()
    for it in items or []:
        s = it
        if isinstance(it, dict):
            s = it.get("expr") or it.get("column") or it.get("col") or ""
        if isinstance(s, str):
            for m in _DOTTED.finditer(s):
                tables.add(m.group(1))
    return tables

def _ensure_joins(plan: dict, schema_doc: dict) -> dict:
    """
    If plan references multiple tables but has no joins,
    try to infer a single sensible join using common FK patterns
    and actual dotted references in expressions.
    """
    tables = plan.get("tables") or []
    joins  = plan.get("joins")  or []
    if len(tables) < 2:
        return plan

    if joins:
        return plan  # already has joins

    # If no joins, see which tables are referenced in expressions.
    mentioned = set()
    mentioned |= _tables_mentioned_in_exprs(plan.get("selects"))
    mentioned |= _tables_mentioned_in_exprs(plan.get("filters"))
    mentioned |= _tables_mentioned_in_exprs(plan.get("order_by"))
    # Include listed tables
    mentioned |= set(tables)

    ordered = [t for t in tables if t in mentioned]
    if len(ordered) >= 2:
        j = _infer_join_pair(ordered[0], ordered[1], schema_doc)
        if j:
            plan["joins"] = [j]
    return plan

# ----------------------------
# Alternates filtering util
# ----------------------------

def _tables_in_sql(sql: str) -> set[str]:
    try:
        expr = sqlglot.parse_one(sql)
        return {t.name for t in expr.find_all(sqlglot.exp.Table)}
    except Exception:
        return set()

# ----------------------------
# Main route
# ----------------------------

@router.post("/generate", response_model=GenerateResponse)
def generate(req: GenerateRequest):
    try:
        # Load schema + build context (for RAG chunking)
        schema_doc = load_schema_doc(req.schema_id) if req.schema_id else {"tables": {}}
        schema_ctx = build_schema_context(req.question, req.schema_id, schema_doc)

        llm_error = None
        used_llm = False

        # 1) Try LLM planner first
        try:
            plan = _normalize_plan(_ensure_dict(llm_plan(req.question, schema_ctx)))
            plan = _ensure_joins(plan, schema_doc)
            used_llm = True
        except Exception as e:
            llm_error = str(e)
            # 2) Fallback to rules
            plan = _normalize_plan(_ensure_dict(rules_plan(req.question, schema_ctx)))
            plan = _ensure_joins(plan, schema_doc)
            used_llm = False

        if not plan or not plan.get("tables"):
            raise HTTPException(
                400,
                "Could not infer target table. Try 'from <table>' in your question, or register schema."
            )

        # 3) Build SQL via AST, validate, preview
        from loguru import logger

        sql = build_sql(plan, dialect=req.dialect)
        logger.info(f"GEN PLAN -> {plan}")
        logger.info(f"GEN SQL  -> {sql}")

        assert_safe(sql)
        rows_df = preview(sql, limit=settings.max_preview_rows)


        # 4) Alternates: best-effort from the other planner and filter to known tables
        alternates = []
        try:
            if used_llm:
                alt = _normalize_plan(_ensure_dict(rules_plan(req.question, schema_ctx)))
                alt = _ensure_joins(alt, schema_doc)
                if alt.get("tables"):
                    alternates.append(build_sql(alt, dialect=req.dialect))
            else:
                alt = _normalize_plan(_ensure_dict(llm_plan(req.question, schema_ctx)))
                alt = _ensure_joins(alt, schema_doc)
                if alt.get("tables"):
                    alternates.append(build_sql(alt, dialect=req.dialect))
        except Exception:
            pass

        known_tables = set((schema_doc.get("tables") or {}).keys())
        alternates = [a for a in alternates if _tables_in_sql(a) <= known_tables]

        # 5) Compose explanation
        why_bits = []
        if used_llm:
            why_bits.append("LLM planner (Groq) with RAG context → AST-constrained SQL.")
        else:
            why_bits.append("Rules fallback used (LLM unavailable).")
        if llm_error:
            why_bits.append(f"[planner note: {llm_error}]")

        return GenerateResponse(
            sql=sql,
            why=" ".join(why_bits),
            confidence=0.72 if used_llm else 0.55,
            alternates=alternates,
            preview=rows_df.values.tolist(),
            columns=list(rows_df.columns),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(400, f"Generation failed: {e}")
