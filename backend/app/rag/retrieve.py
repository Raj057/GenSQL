from typing import Tuple, List, Dict
from app.rag.embed import embed_texts
from app.rag.store_faiss import FaissStore

def _build_schema_chunks(schema_doc: dict) -> Tuple[list[str], list[dict]]:
    texts, metas = [], []
    if schema_doc.get("tables"):
        for tname, tinfo in schema_doc["tables"].items():
            cols = ", ".join([c["name"] for c in tinfo.get("columns", [])])
            txt = f"Table {tname} with columns: {cols}"
            texts.append(txt)
            metas.append({"type": "table", "table": tname, "text": txt})
    if schema_doc.get("ddl"):
        ddl = schema_doc["ddl"]
        texts.append(ddl)
        metas.append({"type": "ddl", "text": ddl})
    if not texts:
        texts = ["No schema available."]
        metas = [{"type": "none", "text": "No schema available."}]
    return texts, metas

def index_schema(schema_id: str, schema_doc: dict, store_path: str):
    texts, metas = _build_schema_chunks(schema_doc)
    vecs = embed_texts(texts)
    store = FaissStore(store_path)
    store.build(vecs, metas)

def retrieve(question: str, store_path: str, k: int = 6) -> List[Dict]:
    store = FaissStore(store_path)
    store.load()
    qvec = embed_texts([question])
    return store.search(qvec, k=k)[0]
