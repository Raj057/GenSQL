from sentence_transformers import SentenceTransformer
from functools import lru_cache
from app.core.config import settings

@lru_cache(maxsize=1)
def _model():
    return SentenceTransformer(settings.embed_model)

def embed_texts(texts: list[str]) -> list[list[float]]:
    return _model().encode(texts, normalize_embeddings=True).tolist()
