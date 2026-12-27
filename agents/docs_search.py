"""Search the project documents by meaning.

ponytail: about 20 sections held in memory. Move to a vector database when the documents
no longer fit or change while the app is running.
"""
import pathlib
from functools import lru_cache

import numpy as np
from fastembed import TextEmbedding

DOCS = pathlib.Path(__file__).parent.parent / "docs"

EMBEDDER = "BAAI/bge-small-en-v1.5"


def sections() -> list[dict]:
    """One entry per '## ' heading in docs/*.md."""
    out = []
    for path in sorted(DOCS.glob("*.md")):
        for part in path.read_text().split("\n## ")[1:]:
            title, body = part.split("\n", 1)
            out.append({"source": path.name, "title": title.strip(), "text": body.strip()})
    return out


@lru_cache(maxsize=1)
def index():
    model, found = TextEmbedding(EMBEDDER), sections()
    return model, found, np.array(list(model.embed([f"{s['title']}\n{s['text']}" for s in found])))


def search(question: str, k: int = 3) -> list[dict]:
    model, found, vectors = index()
    scores = vectors @ next(iter(model.query_embed(question)))  # vectors are unit length, so this is cosine
    return [{**found[i], "score": round(float(scores[i]), 3)} for i in np.argsort(-scores)[:k]]
