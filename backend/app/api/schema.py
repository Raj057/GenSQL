from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List
import pandas as pd

from app.schema.registry import load_schema_doc
from app.core.config import settings
from app.exec.sandbox import preview  # already used by /generate

router = APIRouter(prefix="/schema", tags=["schema"])

@router.get("/{schema_id}")
def get_schema(schema_id: str) -> Dict[str, Any]:
    """
    Return the stored schema document (tables -> columns).
    """
    doc = load_schema_doc(schema_id)
    if not doc or not doc.get("tables"):
        raise HTTPException(404, "Schema not found")
    return doc

@router.get("/{schema_id}/tables")
def list_tables(schema_id: str) -> List[str]:
    doc = load_schema_doc(schema_id)
    if not doc or not doc.get("tables"):
        raise HTTPException(404, "Schema not found")
    return list(doc["tables"].keys())

@router.get("/{schema_id}/preview/{table}")
def preview_table(schema_id: str, table: str, limit: int = 20):
    """
    Return a small preview of a table's contents.
    """
    doc = load_schema_doc(schema_id)
    if not doc or table not in (doc.get("tables") or {}):
        raise HTTPException(404, f"Table '{table}' not found in schema")

    # Use the existing safe preview executor (DuckDB in a sandbox)
    df: pd.DataFrame = preview(f'SELECT * FROM "{table}" LIMIT {int(limit)}', limit=limit)
    return {
        "columns": list(df.columns),
        "rows": df.values.tolist(),
        "limit": limit,
        "table": table,
    }
