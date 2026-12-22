"""Builds the static search data in public/idx from data/ (run download.sh in data/ first)."""
import gzip, json, os, re, shutil
from collections import Counter, defaultdict
from engine import SearchEngine, normalize_arabic
from evaluate import evaluate

ED = [("ar-tafsir-muyassar", "التفسير الميسر"), ("ar-tafseer-al-saddi", "تفسير السعدي"),
      ("ar-tafsir-ibn-kathir", "تفسير ابن كثير")]
def load(p):
    with open(p, encoding="utf-8") as f: return json.load(f)
def quran(n): return {(v["chapter"], v["verse"]): v["text"] for v in load(f"data/{n}.json")["quran"]}
simple, uthmani = quran("ara-quransimple"), quran("ara-quranuthmanihaf")

docs, info, texts = {}, [], []
for e, (slug, _) in enumerate(ED):
    for s in range(1, 115):
        for r in sorted(load(f"data/{slug}/{s}.json"), key=lambda r: r["ayah"]):
            a, t = r["ayah"], re.sub(r"\[\[.*?\]\]", " ", r["text"], flags=re.S).strip()  # drop footnotes
            if not t or (s, a) not in simple: continue
            docs[f"{e}:{s}:{a}"] = simple[s, a] + "\n" + t
            info.append((e, s, a)); texts.append([uthmani[s, a], t])
eng = SearchEngine(docs)

def shard(t): return sum(map(ord, t)) % 128
def dump(name, obj):
    with open(f"public/idx/{name}.bin", "wb") as f:
        f.write(gzip.compress(json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode(), mtime=0))
shutil.rmtree("public/idx", ignore_errors=True); os.makedirs("public/idx")

chunk, size, buf = [], 0, []
for i, t in enumerate(texts):
    buf.append(t); size += len(t[0]) + len(t[1]); chunk.append(None)
    if size > 100000 or i == len(texts) - 1:
        n = len({c[0] for c in chunk if c})
        for j in range(i - len(buf) + 1, i + 1): chunk[j] = (n, j - (i - len(buf) + 1))
        dump(f"t{n}", buf); buf, size = [], 0

words = defaultdict(dict)
for text in docs.values():
    for w in eng.pre.tokenize(text):
        w = normalize_arabic(w)
        words[shard(w)].setdefault(w, None)
index = defaultdict(dict)
for term, p in eng.index.items():
    index[shard(term)][term] = [x for kv in p.items() for x in kv]
for n in range(128):
    dump(f"i{n}", index[n])
    dump(f"w{n}", {w: "".join(eng.pre.process(w)) for w in words[n]})

# relevance judgements: ayahs about each topic (all three tafsirs count)
Q = {"الصيام في رمضان": "2:183 2:184 2:185 2:187", "الوضوء والتيمم": "5:6 4:43",
     "تحريم الربا": "2:275 2:276 2:278 2:279 3:130", "كتابة الدين": "2:282 2:283",
     "بر الوالدين": "17:23 17:24 31:14 46:15 29:8", "تحريم الخمر والميسر": "2:219 5:90 5:91",
     "قسمة الميراث": "4:11 4:12 4:176", "آية الكرسي": "2:255",
     "أصحاب الكهف": " ".join(f"18:{a}" for a in range(9, 27)), "غض البصر": "24:30 24:31"}
qrels = {q: [f"{e}:{r}" for r in v.split() for e in range(3) if f"{e}:{r}" in docs] for q, v in Q.items()}
json.dump(qrels, open("qrels.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
ev = {m: evaluate(eng, qrels, m) for m in ("bm25", "tfidf")}
print(len(docs), len(eng.index), ev)

# evaluation page: average precision per query, and every preprocessing setting (step 10)
queries = [[q, *(evaluate(eng, {q: rel}, m)["MAP"] for m in ("bm25", "tfidf"))] for q, rel in qrels.items()]
settings = []
for stem in (True, False):
    for stop in (True, False):
        e = eng if stem and stop else SearchEngine(docs, stop_words=None if stop else set(), use_stemming=stem)
        settings += [[m, stem, stop, evaluate(e, qrels, m)] for m in ("bm25", "tfidf")]
settings.sort(key=lambda r: (r[3]["MAP"], r[3]["MRR"]), reverse=True)
dump("eval", {"overall": ev, "queries": queries, "settings": settings})
dump("meta", {"editions": [n for _, n in ED], "docs": [[*info[i], eng.token_len[i], round(eng.doc_lengths[i], 3), *chunk[i]] for i in range(len(info))],
              "terms": len(eng.index), "avgdl": eng.avgdl, "eval": ev, "examples": list(Q)[:6]})
