from fastapi import APIRouter, UploadFile, File, Body, HTTPException
from typing import List
from pathlib import Path
import duckdb, pandas as pd
from loguru import logger

from app.schema.registry import save_schema_doc, schema_from_ddl, schema_from_files
from app.rag.retrieve import index_schema
from app.core.config import settings

router = APIRouter(prefix="/register", tags=["register"])
DATA_DIR = Path(".data/uploads"); DATA_DIR.mkdir(parents=True, exist_ok=True)
INDEX_DIR = Path(".data/index"); INDEX_DIR.mkdir(parents=True, exist_ok=True)

def _safe_ident(name: str) -> str:
    return "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in name)

def _load_csv_with_fallback(con: duckdb.DuckDBPyConnection, table: str, path: str):
    """
    Try DuckDB fast path; if sniffing fails, fall back to pandas (auto sep/encoding),
    then create/replace the table from the dataframe.
    """
    # 1) Fast path: DuckDB reader (more efficient)
    try:
        con.execute(f"""
            CREATE OR REPLACE TABLE "{table}" AS
            SELECT * FROM read_csv_auto(
                '{path}',
                header = TRUE,
                sample_size = -1,        -- scan full file for better inference
                ignore_errors = TRUE,
                null_padding = TRUE
            );
        """)
        logger.info(f'DuckDB read_csv_auto succeeded -> table "{table}" from {path}')
        return
    except Exception as e1:
        logger.warning(f"read_csv_auto failed for {path}: {e1!s}")

    # 2) Fallback: pandas with best-effort encoding/sep detection
    # Try a few common encodings; let pandas sniff the delimiter (engine='python')
    encodings = ["utf-8", "utf-8-sig", "utf-16", "latin1"]
    for enc in encodings:
        try:
            df = pd.read_csv(path, engine="python", encoding=enc, encoding_errors="replace")
            if df is not None and df.shape[0] >= 0:  # accept even empty df with columns
                con.register("tmp_df", df)
                con.execute(f'CREATE OR REPLACE TABLE "{table}" AS SELECT * FROM tmp_df;')
                con.unregister("tmp_df")
                logger.info(f'pandas fallback succeeded -> table "{table}" from {path} (encoding={enc})')
                return
        except Exception as e2:
            logger.warning(f"pandas read_csv failed for {path} encoding={enc}: {e2!s}")
            continue

    # 3) As a last resort, try some common separators explicitly
    seps = [",", ";", "|", "\t"]
    for sep in seps:
        try:
            df = pd.read_csv(path, sep=sep, engine="python", encoding="utf-8", encoding_errors="replace")
            con.register("tmp_df", df)
            con.execute(f'CREATE OR REPLACE TABLE "{table}" AS SELECT * FROM tmp_df;')
            con.unregister("tmp_df")
            logger.info(f'pandas fallback with sep="{sep}" succeeded -> table "{table}" from {path}')
            return
        except Exception as e3:
            logger.warning(f"pandas read_csv with sep='{sep}' failed for {path}: {e3!s}")
            continue

    raise HTTPException(
        status_code=400,
        detail=f"Could not parse CSV '{path}'. Try re-saving it as a UTF-8 CSV with a header row."
    )

@router.post("/ddl")
async def register_ddl(ddl: str = Body(..., media_type="text/plain")):
    doc = schema_from_ddl(ddl)
    sid = save_schema_doc(doc)
    try:
        index_schema(sid, doc, str(INDEX_DIR / f"{sid}.faiss"))
    except Exception as e:
        logger.warning(f"RAG index build failed for DDL schema_id={sid}: {e}")
    return {"schema_id": sid}

@router.post("/csv")
async def register_csv(files: List[UploadFile] = File(...)):
    """
    Upload one or more CSV/XLSX files.
    - Saves files under .data/uploads
    - Creates/overwrites DuckDB tables (table name = file stem)
    - Builds a FAISS index for RAG (best-effort)
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")

    saved = {}
    # 1) Save files to disk
    try:
        for f in files:
            dest = DATA_DIR / f.filename
            content = await f.read()
            dest.write_bytes(content)
            saved[dest.stem] = str(dest)
            logger.info(f"Saved upload -> {dest}")
    except Exception as e:
        logger.error(f"Failed saving uploads: {e}")
        raise HTTPException(status_code=400, detail=f"Failed saving uploads: {e}")

    # 2) Build schema doc for RAG/UI
    try:
        doc = schema_from_files(saved)
        sid = save_schema_doc(doc)
    except Exception as e:
        logger.error(f"Failed to profile schema from files: {e}")
        raise HTTPException(status_code=400, detail=f"Failed to read files: {e}")

    # 3) Load data into DuckDB (robust CSV/XLSX ingest)
    con = duckdb.connect(settings.sandbox_db_path)
    try:
        for tname, path in saved.items():
            table = _safe_ident(tname)
            try:
                if path.lower().endswith(".csv"):
                    _load_csv_with_fallback(con, table, path)
                else:
                    df = pd.read_excel(path)
                    con.register("tmp_df", df)
                    con.execute(f'CREATE OR REPLACE TABLE "{table}" AS SELECT * FROM tmp_df;')
                    con.unregister("tmp_df")
                    logger.info(f'Loaded Excel -> table "{table}" from {path}')
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Failed loading '{path}' into DuckDB: {e}")
                raise HTTPException(status_code=400, detail=f"Failed loading '{path}' into DuckDB: {e}")
    finally:
        con.close()

    # 4) Build FAISS index (best-effort)
    try:
        index_schema(sid, doc, str(INDEX_DIR / f"{sid}.faiss"))
        logger.info(f"Built FAISS index for schema_id={sid}")
    except Exception as e:
        logger.warning(f"RAG index build failed for schema_id={sid}: {e}")

    return {"schema_id": sid}
