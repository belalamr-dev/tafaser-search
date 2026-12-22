"""Steps 9 and 10: evaluate the engine and compare settings.

Usage:
    python evaluate.py [collection] [qrels.json]

collection : documents.json or a folder of .txt files   (default: documents.json if it exists, else documents/)
qrels.json : {"query text": ["relevant_doc_id", ...], ...}   (10+ queries)

Metrics per query: Precision@k, Recall@k, Average Precision, Reciprocal Rank.
Over all queries: mean P@k, mean R@k, MAP, MRR.
Step 10 runs several settings (stemming on/off, stop words on/off, TF-IDF vs BM25)
and prints the best one by MAP.
"""

import json
import os
import sys

from engine import SearchEngine, load_documents

K = 5


def precision_at_k(ranked, relevant, k):
    return sum(1 for d in ranked[:k] if d in relevant) / k


def recall_at_k(ranked, relevant, k):
    return sum(1 for d in ranked[:k] if d in relevant) / len(relevant) if relevant else 0.0


def average_precision(ranked, relevant):
    hits, total = 0, 0.0
    for i, d in enumerate(ranked, 1):
        if d in relevant:
            hits += 1
            total += hits / i
    return total / len(relevant) if relevant else 0.0


def reciprocal_rank(ranked, relevant):
    for i, d in enumerate(ranked, 1):
        if d in relevant:
            return 1 / i
    return 0.0


def evaluate(engine, qrels, model, k=K, verbose=False):
    rows = []
    for q, rel in qrels.items():
        rel = set(rel)
        ranked = [d for d, _ in engine.search(q, k=engine.N, model=model)]
        row = (q, precision_at_k(ranked, rel, k), recall_at_k(ranked, rel, k),
               average_precision(ranked, rel), reciprocal_rank(ranked, rel))
        rows.append(row)
        if verbose:
            # precision and recall over everything the engine returned (no cut-off)
            hits = len(rel & set(ranked))
            print(f"{q[:34]:34} retrieved={len(ranked):5} precision={hits / len(ranked) if ranked else 0:.3f} "
                  f"recall={hits / len(rel) if rel else 0:.3f}")
            print(f"{q[:34]:34} P@{k}={row[1]:.2f} R@{k}={row[2]:.2f} AP={row[3]:.2f} RR={row[4]:.2f}")
    n = len(rows)
    return {"P@k": sum(r[1] for r in rows) / n, "R@k": sum(r[2] for r in rows) / n,
            "MAP": sum(r[3] for r in rows) / n, "MRR": sum(r[4] for r in rows) / n}


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Arabic on Windows consoles
    args = sys.argv[1:]
    default = "documents.json" if os.path.exists("documents.json") else "documents"
    source = args[0] if args else default
    qrels_path = args[1] if len(args) > 1 else "qrels.json"
    docs, meta = load_documents(source)
    with open(qrels_path, encoding="utf-8") as f:
        qrels = json.load(f)
    print(f"{len(docs)} documents, {len(qrels)} queries\n")

    base = SearchEngine(docs, meta=meta)
    print("Per-query results (stemming + stop words, TF-IDF):")
    evaluate(base, qrels, "tfidf", verbose=True)

    print(f"\nStep 10: comparing settings (k={K})")
    print(f"{'setting':44}{'P@k':>7}{'R@k':>7}{'MAP':>7}{'MRR':>7}")
    results = []
    for stem in (True, False):
        for stop in (True, False):
            engine = SearchEngine(docs, stop_words=None if stop else set(), use_stemming=stem, meta=meta)
            for model in ("tfidf", "bm25"):
                m = evaluate(engine, qrels, model)
                name = f"stemming={'on' if stem else 'off':3} stopwords={'on' if stop else 'off':3} {model}"
                results.append((m["MAP"], m["MRR"], name, m))
                print(f"{name:44}{m['P@k']:7.3f}{m['R@k']:7.3f}{m['MAP']:7.3f}{m['MRR']:7.3f}")
    best = max(results, key=lambda r: (r[0], r[1]))
    print(f"\nBest setting by MAP: {best[2]}  (MAP={best[0]:.3f}, MRR={best[1]:.3f})")


if __name__ == "__main__":
    main()
