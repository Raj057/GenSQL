import duckdb
from app.core.config import settings

def ensure_db():
    duckdb.connect(settings.sandbox_db_path).close()

def preview(sql: str, limit: int | None = None):
    con = duckdb.connect(settings.sandbox_db_path)
    try:
        q = f"SELECT * FROM ({sql}) AS sub" + (f" LIMIT {limit}" if limit else "")
        df = con.execute(q).fetchdf()
        return df
    finally:
        con.close()

def explain(sql: str) -> str:
    con = duckdb.connect(settings.sandbox_db_path)
    try:
        return con.execute(f"EXPLAIN {sql}").fetchone()[0]
    finally:
        con.close()
