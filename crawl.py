"""Step 1: gather the collection and save it to documents.json (requests).

    python crawl.py

Downloads 342 pages (3 tafsirs x 114 suras) plus the Quran text into data/, then writes
documents.json: one document per ayah per tafsir. Files already in data/ are not downloaded again.
build_index.py and evaluate.py work on the same data.
"""
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor

import requests

BASE = "https://raw.githubusercontent.com"
ED = [("ar-tafsir-muyassar", "التفسير الميسر"), ("ar-tafseer-al-saddi", "تفسير السعدي"),
      ("ar-tafsir-ibn-kathir", "تفسير ابن كثير")]
QURAN = ["ara-quransimple", "ara-quranuthmanihaf"]


def fetch(job):
    url, path = job
    if os.path.exists(path) and os.path.getsize(path):
        return
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=40)
            r.raise_for_status()
            with open(path, "wb") as f:
                f.write(r.content)
            return
        except requests.RequestException:
            if attempt == 2:
                raise


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main():
    jobs = [(f"{BASE}/fawazahmed0/quran-api/1/editions/{q}.json", f"data/{q}.json") for q in QURAN]
    os.makedirs("data", exist_ok=True)
    for slug, _ in ED:
        os.makedirs(f"data/{slug}", exist_ok=True)
        jobs += [(f"{BASE}/spa5k/tafsir_api/main/tafsir/{slug}/{s}.json", f"data/{slug}/{s}.json")
                 for s in range(1, 115)]
    print(f"Downloading {len(jobs)} files...")
    with ThreadPoolExecutor(16) as pool:
        list(pool.map(fetch, jobs))

    simple = {(v["chapter"], v["verse"]): v["text"] for v in load(f"data/{QURAN[0]}.json")["quran"]}
    docs = []
    for e, (slug, name) in enumerate(ED):
        for s in range(1, 115):
            for r in sorted(load(f"data/{slug}/{s}.json"), key=lambda r: r["ayah"]):
                a = r["ayah"]
                text = re.sub(r"\[\[.*?\]\]", " ", r["text"], flags=re.S).strip()  # drop footnotes
                if text and (s, a) in simple:
                    docs.append({"id": f"{e}:{s}:{a}", "title": f"{name} - سورة {s}، آية {a}",
                                 "url": f"https://quran.com/{s}/{a}", "text": simple[s, a] + "\n" + text})
    with open("documents.json", "w", encoding="utf-8") as f:
        json.dump(docs, f, ensure_ascii=False)
    print(f"Saved {len(docs)} documents to documents.json")


if __name__ == "__main__":
    main()
