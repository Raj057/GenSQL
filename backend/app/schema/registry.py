import uuid, json
from pathlib import Path
from typing import Dict, Any
import pandas as pd

REG_DIR = Path(".data/schemas"); REG_DIR.mkdir(parents=True, exist_ok=True)

def save_schema_doc(schema_doc: Dict[str, Any]) -> str:
    sid = str(uuid.uuid4())
    (REG_DIR / f"{sid}.json").write_text(json.dumps(schema_doc, indent=2))
    return sid

def load_schema_doc(schema_id: str) -> Dict[str, Any]:
    return json.loads((REG_DIR / f"{schema_id}.json").read_text())

def schema_from_ddl(ddl: str) -> Dict[str, Any]:
    return {"type": "ddl", "ddl": ddl}

def schema_from_files(files: Dict[str, str]) -> Dict[str, Any]:
    tables = {}
    for table, path in files.items():
        if path.lower().endswith(".csv"):
            df = pd.read_csv(path)
        else:
            df = pd.read_excel(path)
        cols = [{"name": c, "dtype": str(df[c].dtype)} for c in df.columns]
        tables[table] = {
            "columns": cols,
            "sample": df.head(3).to_dict(orient="records")
        }
    return {"type": "files", "tables": tables}
