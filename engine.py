"""Mini search engine (CS418 lab project).

Pipeline (same as the labs):
    load .txt  ->  tokenize (Sec 1)  ->  stop words (Sec 1)  ->  stemming (Sec 2)
    ->  inverted index with (doc: tf) postings (Sec 6)
    ->  Boolean search: AND / OR / AND NOT by merging postings (Sec 6)
    ->  ranked search: TF-IDF + cosine similarity (Sec 7)

TF weight : 1 + log10(tf)
IDF       : log10(N / df)
Weight    : w(t, d) = (1 + log10 tf) * log10(N / df)
Cosine    : q . d / (|q| * |d|)
"""

import json
import math
import os
import re
from collections import defaultdict

from nltk.stem import PorterStemmer, SnowballStemmer

ENGLISH_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "but", "by", "for", "from",
    "had", "has", "have", "he", "her", "his", "i", "in", "is", "it", "its", "of",
    "on", "or", "she", "that", "the", "their", "them", "they", "this", "to", "was",
    "we", "were", "what", "which", "who", "will", "with", "you", "your", "not",
    "so", "if", "then", "than", "there", "these", "those", "do", "does", "did",
}

ARABIC_STOP_WORDS = {
    "في", "من", "على", "الى", "إلى", "عن", "مع", "هذا", "هذه", "ذلك", "تلك", "هو",
    "هي", "هم", "نحن", "انا", "أنا", "انت", "أنت", "كان", "كانت", "يكون", "التي",
    "الذي", "الذين", "ان", "أن", "إن", "او", "أو", "ثم", "لا", "ما", "لم", "لن",
    "قد", "كل", "بعد", "قبل", "بين", "حتى", "عند", "هنا", "هناك", "و", "ب", "ل", "ك",
    "كما", "لكن", "ايضا", "أيضا", "فقط", "وقد", "منذ", "خلال",
}

ARABIC_DIACRITICS = re.compile("[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]")
TOKEN_RE = re.compile("[A-Za-z0-9]+|[\u0621-\u065f\u0670-\u06d3\u06d6-\u06ed]+")
ARABIC_RE = re.compile(r"[؀-ۿ]")


def normalize_arabic(word):
    word = ARABIC_DIACRITICS.sub("", word)
    word = re.sub("[إأآٱا]", "ا", word)
    word = word.replace("ى", "ي").replace("ة", "ه")
    return word


class Preprocessor:
    """Tokenize, remove stop words, stem. Handles English and Arabic."""

    def __init__(self, stop_words=None, use_stemming=True):
        if stop_words is None:
            stop_words = ENGLISH_STOP_WORDS | ARABIC_STOP_WORDS
        self.stop_words = {w.lower() for w in stop_words}
        self.stop_words |= {normalize_arabic(w) for w in self.stop_words}
        self.use_stemming = use_stemming
        self.en_stemmer = PorterStemmer()
        self.ar_stemmer = SnowballStemmer("arabic")

    def tokenize(self, text):
        return TOKEN_RE.findall(text)

    def process(self, text):
        terms = []
        for token in self.tokenize(text):
            if ARABIC_RE.search(token):
                token = normalize_arabic(token)
                if token in self.stop_words:
                    continue
                if self.use_stemming:
                    token = self.ar_stemmer.stem(token)
            else:
                token = token.lower()
                if token in self.stop_words:
                    continue
                if self.use_stemming:
                    token = self.en_stemmer.stem(token)
            if token:
                terms.append(token)
        return terms


def load_documents(source):
    """Load a collection. `source` is either
         - documents.json (list of {"id","url","title","text"}), made by crawl.py, or
         - a folder of .txt files.
    Returns (docs, meta): docs = {doc_id: text}, meta = {doc_id: {"title","url"}}."""
    docs, meta = {}, {}
    if os.path.isfile(source) and source.lower().endswith(".json"):
        with open(source, encoding="utf-8") as f:
            for i, d in enumerate(json.load(f)):
                doc_id = str(d.get("id", i))
                docs[doc_id] = d.get("text", "")
                meta[doc_id] = {"title": d.get("title") or doc_id, "url": d.get("url", "")}
        return docs, meta
    for name in sorted(os.listdir(source)):
        if name.lower().endswith(".txt"):
            with open(os.path.join(source, name), encoding="utf-8", errors="ignore") as f:
                docs[name] = f.read()
            meta[name] = {"title": os.path.splitext(name)[0], "url": ""}
    return docs, meta


# ---------------------------------------------------------------- postings
def or_postings(p1, p2):
    i = j = 0
    out = []
    while i < len(p1) and j < len(p2):
        if p1[i] == p2[j]:
            out.append(p1[i]); i += 1; j += 1
        elif p1[i] < p2[j]:
            out.append(p1[i]); i += 1
        else:
            out.append(p2[j]); j += 1
    out.extend(p1[i:])
    out.extend(p2[j:])
    return out


def and_postings(p1, p2):
    i = j = 0
    out = []
    while i < len(p1) and j < len(p2):
        if p1[i] == p2[j]:
            out.append(p1[i]); i += 1; j += 1
        elif p1[i] < p2[j]:
            i += 1
        else:
            j += 1
    return out


def and_not_postings(p1, p2):
    i = j = 0
    out = []
    while i < len(p1) and j < len(p2):
        if p1[i] == p2[j]:
            i += 1; j += 1
        elif p1[i] < p2[j]:
            out.append(p1[i]); i += 1
        else:
            j += 1
    out.extend(p1[i:])
    return out


class SearchEngine:
    def __init__(self, docs, stop_words=None, use_stemming=True, meta=None):
        """docs: {doc_id: text}; meta: {doc_id: {"title","url"}} (optional)"""
        self.docs = dict(docs)
        self.meta = meta or {}
        self.pre = Preprocessor(stop_words, use_stemming)
        self.doc_ids = list(self.docs)           # position in this list = internal id
        self.N = len(self.doc_ids)
        self.index = defaultdict(dict)           # term -> {internal_id: tf}
        self.token_len = [0] * self.N            # number of indexed terms per doc
        self._build_index()
        self.avgdl = (sum(self.token_len) / self.N) if self.N else 0.0
        self.idf = {t: math.log10(self.N / len(p)) for t, p in self.index.items()}
        self._build_doc_vectors()

    # ------------------------------------------------------------ indexing
    def _build_index(self):
        for i, doc_id in enumerate(self.doc_ids):
            terms = self.pre.process(self.docs[doc_id])
            self.token_len[i] = len(terms)
            for term in terms:
                self.index[term][i] = self.index[term].get(i, 0) + 1

    @staticmethod
    def tf_weight(tf):
        return 1 + math.log10(tf) if tf > 0 else 0.0

    def _build_doc_vectors(self):
        self.doc_vectors = [dict() for _ in range(self.N)]
        for term, postings in self.index.items():
            for i, tf in postings.items():
                self.doc_vectors[i][term] = self.tf_weight(tf) * self.idf[term]
        self.doc_lengths = [
            math.sqrt(sum(w * w for w in v.values())) for v in self.doc_vectors
        ]

    def postings(self, term):
        """Sorted list of internal doc ids for an already-processed term."""
        return sorted(self.index.get(term, {}))

    # ------------------------------------------------------------- Boolean
    def boolean_search(self, query):
        """Supports  a AND b,  a OR b,  a AND NOT b  (left to right).
        Terms with no operator between them are treated as AND."""
        raw = query.split()
        steps = []   # (operator, term)
        op = "AND"
        negate = False
        first = True
        for tok in raw:
            up = tok.upper()
            if up in ("AND", "OR"):
                op, negate = up, False
                continue
            if up == "NOT":
                negate = True
                continue
            terms = self.pre.process(tok)
            if not terms:
                continue
            steps.append((op, negate, terms[0]))
            op, negate = "AND", False

        result = None
        for op, negate, term in steps:
            plist = self.postings(term)
            if result is None:
                result = [] if negate else plist
                if negate:
                    result = and_not_postings(list(range(self.N)), plist)
                continue
            if negate:
                result = and_not_postings(result, plist)
            elif op == "OR":
                result = or_postings(result, plist)
            else:
                result = and_postings(result, plist)
        return [self.doc_ids[i] for i in (result or [])]

    # ------------------------------------------------------- ranked search
    def search(self, query, k=10, model="tfidf"):
        """model = "tfidf" (TF-IDF + cosine) or "bm25" (bonus).
        Returns [(doc_id, score)], best first."""
        if model == "bm25":
            return self.search_bm25(query, k)
        q_terms = self.pre.process(query)
        q_tf = defaultdict(int)
        for t in q_terms:
            if t in self.idf:
                q_tf[t] += 1
        if not q_tf:
            return []
        q_vec = {t: self.tf_weight(tf) * self.idf[t] for t, tf in q_tf.items()}
        q_len = math.sqrt(sum(w * w for w in q_vec.values()))

        scores = defaultdict(float)
        for t, qw in q_vec.items():
            for i, tf in self.index[t].items():
                scores[i] += qw * self.doc_vectors[i][t]

        ranked = []
        for i, dot in scores.items():
            denom = q_len * self.doc_lengths[i]
            if denom > 0 and dot > 0:
                ranked.append((self.doc_ids[i], dot / denom))
        ranked.sort(key=lambda x: (-x[1], x[0]))
        return ranked[:k]

    def search_bm25(self, query, k=10, k1=1.5, b=0.75):
        """Okapi BM25 (bonus step of the project)."""
        scores = defaultdict(float)
        for t in set(self.pre.process(query)):
            if t not in self.index:
                continue
            df = len(self.index[t])
            idf = math.log(1 + (self.N - df + 0.5) / (df + 0.5))
            for i, tf in self.index[t].items():
                norm = tf + k1 * (1 - b + b * self.token_len[i] / self.avgdl)
                scores[i] += idf * tf * (k1 + 1) / norm
        ranked = [(self.doc_ids[i], s) for i, s in scores.items() if s > 0]
        ranked.sort(key=lambda x: (-x[1], x[0]))
        return ranked[:k]

    def title(self, doc_id):
        return self.meta.get(doc_id, {}).get("title", doc_id)

    def url(self, doc_id):
        return self.meta.get(doc_id, {}).get("url", "")

    # ---------------------------------------------------------------- info
    def stats(self, top=10):
        n_postings = sum(len(p) for p in self.index.values())
        top_df = sorted(self.index.items(), key=lambda kv: -len(kv[1]))[:top]
        return {
            "docs": self.N,
            "terms": len(self.index),
            "postings": n_postings,
            "matrix_cells": self.N * len(self.index),
            "top_df": [(t, len(p)) for t, p in top_df],
        }

    def snippet(self, doc_id, query, width=160):
        """Short piece of the original text around the first query word."""
        text = " ".join(self.docs[doc_id].split())
        q_terms = set(self.pre.process(query))
        pos = 0
        for m in TOKEN_RE.finditer(text):
            if set(self.pre.process(m.group())) & q_terms:
                pos = m.start()
                break
        start = max(0, pos - width // 3)
        piece = text[start:start + width]
        return ("..." if start else "") + piece + ("..." if start + width < len(text) else "")
