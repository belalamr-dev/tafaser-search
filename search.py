"""Steps 5 to 8: process a query, score, rank and show the top X results in the terminal.

    python search.py "بر الوالدين" [top X, default 5]
"""
import sys

from engine import SearchEngine, load_documents


def show(engine, query, model, k):
    results = engine.search(query, k=k, model=model)
    print(f"\n--- {'BM25 (bonus)' if model == 'bm25' else 'TF-IDF + cosine'} ---")
    for rank, (doc_id, score) in enumerate(results, 1):
        print(f"{rank}. score={score:.4f}  {engine.title(doc_id)}")
        print(f"   URL: {engine.url(doc_id)}")
        print(f"   {engine.snippet(doc_id, query)}")
    if not results:
        print("No results.")


def main():
    for stream in (sys.stdout,):
        stream.reconfigure(encoding="utf-8", errors="replace")
    query = sys.argv[1] if len(sys.argv) > 1 else "بر الوالدين"
    k = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    print("Building the index (about a minute)...")
    docs, meta = load_documents("documents.json")
    engine = SearchEngine(docs, meta=meta)
    print("Query terms after preprocessing:", engine.pre.process(query))
    for model in ("tfidf", "bm25"):
        show(engine, query, model, k)


if __name__ == "__main__":
    main()
