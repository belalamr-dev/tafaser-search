"""Steps 3 and 4: save the inverted index and the TF-IDF vectors as readable JSON files.

    python export_index.py
"""
import json

from engine import SearchEngine, load_documents

docs, meta = load_documents("documents.json")
engine = SearchEngine(docs, meta=meta)
ids = engine.doc_ids

# term -> {doc_id: tf}
index = {term: {ids[i]: tf for i, tf in postings.items()} for term, postings in engine.index.items()}
# doc_id -> {term: (1 + log10 tf) * log10(N / df)}
vectors = {ids[i]: {t: round(w, 4) for t, w in v.items()} for i, v in enumerate(engine.doc_vectors)}

for name, data in (("inverted_index", index), ("tfidf_vectors", vectors)):
    with open(f"data/{name}.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    print(f"data/{name}.json: {len(data)} entries")
