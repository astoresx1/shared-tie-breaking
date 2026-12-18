"""Rebuild the cutoff blocks from the four official BEIR archives. Python 3.12."""
import argparse, hashlib, json, urllib.request, zipfile
from pathlib import Path
from collections import defaultdict
import numpy as np
from sklearn.feature_extraction.text import CountVectorizer, TfidfTransformer

URL = "https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/"
SHA = {
    "scifact":  "536e14446a0ba56ed1398ab1055f39fe852686ecad24a6306c80c490fa8e0165",
    "nfcorpus": "efe5be03f8c5b86a5870102d0599d227c8c6e2484328e68c6522560385671b0b",
    "arguana":  "cfdf79adce27a401b3cd3ea267903134dbfab2c6afeb95d7fe5724a00bf7557b",
    "scidocs":  "96640201687767c9b1fcc5af7a80b90fb325b37fa25329c2586c25edcfa17ef1"}
BITS = (0, 8, 6, 4)
CUTOFF = (1, 10, 100)
ROOT = Path(__file__).resolve().parent

def read(name, folder, download):
    file = folder / (name + ".zip")
    if not file.exists() and download:
        folder.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(URL + file.name, file)
    if hashlib.sha256(file.read_bytes()).hexdigest() != SHA[name]:
        raise ValueError("Archive SHA-256 mismatch: " + name)
    with zipfile.ZipFile(file) as z:
        def records(kind):
            for line in z.open(name + "/" + kind + ".jsonl"):
                d = json.loads(line)
                yield d["_id"], (d.get("title") or "") + " " + d["text"]
        docs = dict(records("corpus"))
        queries = dict(records("queries"))
        rel = defaultdict(set)
        rows = list(z.open(name + "/qrels/test.tsv"))[1:]
        for row in rows:
            q, d, label = row.decode().split()
            if int(label) > 0:
                rel[q].add(d)
    ids = sorted(docs)
    qs = sorted(rel)
    print(name, "docs", len(ids), "queries", len(qs), "positives", sum(map(len,rel.values())),
          "self excluded", sum(q in docs for q in qs),
          "missing positive pairs", sum(d not in docs for q in qs for d in rel[q]), flush=True)
    assert all(q not in rel[q] for q in qs)
    return ids, qs, docs, queries, rel

def matrices(ids, qs, docs, queries):
    vec = CountVectorizer(token_pattern=r"(?u)\b\w+\b", dtype=np.float64)
    data = vec.fit_transform(docs[d] for d in ids).tocsr()
    qdata = vec.transform(queries[q] for q in qs).tocsr()
    data.sort_indices()
    qdata.sort_indices()
    qt = qdata.copy()
    qt.data.fill(1.0)
    nd = data.shape[0]
    df = np.bincount(data.indices, minlength=data.shape[1])
    idf = np.log1p((nd - df + 0.5) / (df + 0.5))
    lens = data.sum(axis=1).A1
    for b in (0.75, 0.70, 0.50):
        weights = data.copy()
        denom = np.repeat(1.2 * (1 - b + b * lens / lens.mean()), np.diff(data.indptr))
        weights.data = idf[data.indices] * (2.2 * data.data / (data.data + denom))
        yield qt, weights.T.tocsr()
    tf = TfidfTransformer(norm="l2", smooth_idf=True, sublinear_tf=True)
    weights = tf.fit_transform(data)
    yield tf.transform(qdata), weights.T.tocsr()

def block(s, k, rel, support=None):
    if support is not None:
        if support.sum() <= k:
            return [int(support[rel].sum()), 0, [], 0]
        s = np.where(support, s, -1.)
    t = np.partition(s, len(s) - k)[-k]
    equal = np.flatnonzero(s == t)
    need = k - int(np.count_nonzero(s > t))
    assert 1 <= need <= len(equal)
    fixed = int(np.count_nonzero(s[rel] > t))
    positives = int(np.count_nonzero(s[rel] == t))
    split = len(equal) if need < len(equal) else 0
    # If this block's contribution is constant, fold it into the fixed count.
    if not split or positives in (0, len(equal)):
        return [fixed + min(positives, need), 0, [], split]
    return [fixed, need, equal.tolist(), split]

def generate(name, out, folder, download, positive=False):
    ids, qs, docs, queries, rel = read(name, folder, download)
    index = {d:i for i,d in enumerate(ids)}
    models = list(matrices(ids, qs, docs, queries))
    suffix = "_positive" if positive else ""
    with (out / (name + suffix + ".jsonl")).open("w", encoding="utf-8", newline="\n") as f:
        for start in range(0,len(qs),64):
            batch = [(q[start:start+64] @ d).toarray() for q,d in models]
            for j, q in enumerate(qs[start:start+64]):
                pos = sorted(index[d] for d in rel[q] if d in index)
                scores = np.array([s[j] for s in batch])
                if q in index:
                    scores[:,index[q]] = -1.
                mx = np.maximum(scores.max(axis=1, keepdims=True), 1e-300)
                for bits in BITS:
                    if bits:
                        ss = np.floor((scores / mx) * (2**bits - 1) + .5)
                        if q in index:
                            ss[:,index[q]] = -1.
                    else:
                        ss = scores
                    for k in CUTOFF:
                        four = [block(s,k,pos,raw>0 if positive else None)
                                for s,raw in zip(ss,scores)]
                        relevant = sorted(set(pos) & {d for row in four for d in row[2]})
                        row = [start+j, bits, k, len(rel[q]), relevant, four]
                        f.write(json.dumps(row, separators=(",",":")) + "\n")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=ROOT/"data")
    parser.add_argument("--out", type=Path, default=ROOT/"blocks")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--positive", action="store_true", help="remove raw zero scores before ranking")
    parser.add_argument("--only", choices=list(SHA))
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    for name in SHA:
        if not args.only or name == args.only:
            generate(name, args.out, args.data, args.download, args.positive)
