"""Accent-insensitive local candidate retrieval; real LLM reranking is in agent.py."""
import json
import re
import math
import unicodedata
from collections import Counter
from pathlib import Path

CATALOG = json.loads((Path(__file__).parent / "catalog.json").read_text(encoding="utf-8"))
BY_ID = {x["id"]: x for x in CATALOG}
BY_PATH = {x["path"]: x for x in CATALOG}
STOP = set("toi ban co cho can cua ve va la mot nhung nao gi duoc voi muon hay nhu the nao khi thi trong de den lay cho xem mo tim tat ca please i want to the a an can you me is are for of in on with how what where who help fpt o dau than".split())

def normalize(s):
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")

def tokens(s):
    return [x for x in re.findall(r"[a-z0-9]+", normalize(s)) if x not in STOP]

DOCS = [Counter(tokens(" ".join([d["title"]]*3 + [d["keywords"]]*2 + [d["summary"], d["body"], " ".join(d.get("aliases",[]))]))) for d in CATALOG]
DF = Counter(t for doc in DOCS for t in doc)
AVG = sum(sum(d.values()) for d in DOCS) / len(DOCS)

def rank(query, limit=10):
    terms = set(tokens(query))
    if not re.search(r"\bAI\b", query) and not any(x in normalize(query) for x in ("ung dung ai","cong nghe ai","giai phap ai","data ai","tri tue nhan tao","artificial intelligence")):
        terms.discard("ai")
    ranked = []
    for doc, bag in zip(CATALOG, DOCS):
        score = 0.
        for term in terms:
            tf = bag[term]
            if tf:
                idf = math.log(1 + (len(DOCS) - DF[term] + .5) / (DF[term] + .5))
                score += idf * tf * 2.2 / (tf + 1.2 * (.25 + .75 * sum(bag.values()) / AVG))
        if score > 0:
            ranked.append((doc, score))
    ordered=sorted(ranked, key=lambda x: -x[1])
    return [(d,s) for d,s in ordered if s>=max(0.8,ordered[0][1]*0.20)][:limit] if ordered else []

def schema(doc, origin=""):
    # Stable local deep links. Source is separate from the demo page URL.
    data = {"@context":"https://schema.org", "@type":doc["type"], "identifier":doc["id"],
            "name":doc["title"], "description":doc["summary"], "url":origin + doc["path"]}
    if doc["type"] == "Article":
        data["headline"] = doc["title"]
    if doc["source"]:
        data["isBasedOn"] = doc["source"]
    if doc["type"] == "JobPosting":
        data["title"] = doc["title"]
        data["hiringOrganization"] = {"@type":"Organization","name":"Nexora Digital (demo)"}
    return data

def result(doc, origin="", position=1):
    return {"id":doc["id"], "name":doc["title"], "description":doc["summary"],
            "url":origin+doc["path"], "path":doc["path"], "category":doc["category"],
            "source":doc["source"], "rank":position, "features":doc.get("features",[]), "kind":doc.get("kind"), "schema_object":schema(doc, origin)}
