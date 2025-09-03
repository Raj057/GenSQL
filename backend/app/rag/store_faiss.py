import json
from pathlib import Path
from typing import List, Dict
import numpy as np
import faiss

class FaissStore:
    def __init__(self, path: str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.meta_path = self.path.with_suffix(".meta.json")
        self.index = None
        self.meta: List[Dict] = []

    def build(self, vectors: list[list[float]], metas: List[Dict]):
        arr = np.asarray(vectors, dtype="float32")
        index = faiss.IndexFlatIP(arr.shape[1])
        index.add(arr)
        faiss.write_index(index, str(self.path))
        self.meta = metas
        self.meta_path.write_text(json.dumps(self.meta, indent=2))

    def load(self):
        self.index = faiss.read_index(str(self.path))
        self.meta = json.loads(self.meta_path.read_text())

    def search(self, vectors: list[list[float]], k: int = 6) -> List[List[Dict]]:
        D, I = self.index.search(np.asarray(vectors, dtype="float32"), k)
        results: List[List[Dict]] = []
        for row_ids in I:
            results.append([self.meta[i] for i in row_ids if i >= 0])
        return results
