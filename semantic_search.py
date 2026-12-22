"""Extra (not one of the 10 steps, not used by the website): semantic search with embeddings.

    pip install -r requirements-semantic.txt
    python crawl.py
    python semantic_search.py "كيف يصبر المسلم عند البلاء"

The first run downloads the model and embeds every document, which can take a long time on a CPU.
"""
import sys

import chromadb
from sentence_transformers import SentenceTransformer

from engine import load_documents

MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def chunks(text, size=120, overlap=25):
    words = text.split()
    for start in range(0, len(words), size - overlap):
        yield " ".join(words[start:start + size])
        if start + size >= len(words):
            break


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    query = sys.argv[1] if len(sys.argv) > 1 else "كيف يصبر المسلم عند البلاء والشدائد"
    model = SentenceTransformer(MODEL)
    collection = chromadb.PersistentClient(path="./chroma_db").get_or_create_collection(
        "tafsir_semantic", metadata={"hnsw:space": "cosine"})
    docs, meta = load_documents("documents.json")
    items = [(f"{d}__c{i}", piece, d) for d, text in docs.items() for i, piece in enumerate(chunks(text))]
    if collection.count() < len(items):  # first run, or an interrupted one
        for start in range(0, len(items), 128):
            batch = items[start:start + 128]
            collection.upsert(
                ids=[x[0] for x in batch], documents=[x[1] for x in batch],
                metadatas=[{"parent_id": x[2]} for x in batch],
                embeddings=model.encode([x[1] for x in batch], normalize_embeddings=True).tolist())
            print(f"\rIndexed {start + len(batch)} / {len(items)}", end="")
        print()
    res = collection.query(query_embeddings=model.encode([query], normalize_embeddings=True).tolist(), n_results=5)
    for rank, (m, dist, text) in enumerate(zip(res["metadatas"][0], res["distances"][0], res["documents"][0]), 1):
        d = m["parent_id"]
        print(f"{rank}. [{1 - dist:.4f}] {meta[d]['title']}\n   {meta[d]['url']}\n   {text[:180]}...")


if __name__ == "__main__":
    main()
