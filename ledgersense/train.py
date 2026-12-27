"""Reproduce the Day 9 training, validation and masked-label experiment."""
import argparse
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
from time import perf_counter
import tracemalloc

import numpy as np
import sklearn
from scipy.sparse import hstack
from sklearn.cluster import MiniBatchKMeans
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import silhouette_score
from threadpoolctl import threadpool_limits

from .baseline import SAMPLE, SPLITS, audit, keyword, score
from .classifier import CLASSES, FEATURES, PIN, Model, decide, load
from .uk_source import FROZEN


def encode(data):
    return json.dumps(data, sort_keys=True, separators=(",",":"), allow_nan=False).encode()


def partitions():
    raw = SAMPLE.read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != FROZEN:
        raise ValueError("Frozen sample mismatch")
    rows = list(csv.DictReader(io.StringIO(raw.decode())))
    audit(rows)
    return tuple([r for r in rows if r["split"] == s] for s in SPLITS)


def train_text(rows):
    if not rows or any(r["split"] != "train" for r in rows):
        raise ValueError("Only training rows allowed")
    return [r["text"] for r in rows]


def fit(texts, labels):
    data = {"source":FROZEN, "classes":CLASSES, "format":1, "sklearn":sklearn.__version__}
    features = []
    for key, config in FEATURES.items():
        vec = TfidfVectorizer(**config)
        features.append(vec.fit_transform(texts))
        data[key] = {"vocab":{k:int(v) for k,v in vec.vocabulary_.items()}, "idf":vec.idf_.tolist()}
    x = hstack(features, format="csr")
    lr = LogisticRegression(alpha=.25, class_weight="balanced", random_state=42, max_iter=500)
    lr.fit(x, labels)
    if lr.classes_.tolist() != CLASSES or lr.n_iter_.max() >= 500:
        raise ValueError("Unexpected classes or non-convergence")
    data.update(weights=lr.coef_.tolist(), bias=lr.intercept_.tolist(), threshold=0, margin=0)
    np.testing.assert_allclose(Model(data).probabilities(texts), lr.predict_proba(x), atol=1e-10)
    return data


def cluster(texts, choices=(5, 8, 12)):
    x = TfidfVectorizer(analyzer="char_wb", ngram_range=(3,5)).fit_transform(texts)
    results = []
    for k in choices:
        km = MiniBatchKMeans(n_clusters=k, random_state=42, n_init=5, batch_size=128)
        groups = km.fit_predict(x)
        if len(np.unique(groups)) != k:
            continue
        distances = km.transform(x)
        summaries = []
        for i in range(k):
            indices = np.flatnonzero(groups == i)
            nearest = indices[np.argsort(distances[indices,i])[:3]]
            summaries.append(dict(size=len(indices), examples=[texts[j] for j in nearest]))
        results.append(dict(k=k, silhouette=float(silhouette_score(x,groups,metric="cosine")),
                            groups=summaries, assignments=groups.tolist()))
    best = max(results, key=lambda r:r["silhouette"])
    best["comparisons"] = {str(r["k"]):r["silhouette"] for r in results}
    return best


def tune(model, validation):
    texts = [r["text"] for r in validation]
    truth = [r["label"] for r in validation]
    probs = model.probabilities(texts)
    trials = []
    for threshold in (.45, .55, .65, .75, .85, .95):
        for margin in (.05, .15, .25):
            answers = [decide(t,p,threshold,margin,model.vectors[0].vocabulary_)[0]
                       for t,p in zip(texts,probs)]
            stats = score(truth, answers)
            trials.append(dict(threshold=threshold, margin=margin, macro_f1=stats["macro_f1"],
                               coverage=stats["coverage"], precision=stats["selective_accuracy"] or 0))
    best = max(trials, key=lambda t:(t["macro_f1"],t["precision"],t["margin"],t["threshold"]))
    return best, trials


def evaluate(model, train_labels, rows):
    texts = [r["text"] for r in rows]
    truth = [r["label"] for r in rows]
    dummy = DummyClassifier(strategy="most_frequent").fit([[0]]*len(train_labels), train_labels)
    probs = model.probabilities(texts)
    guesses = [decide(t,p,model.threshold,model.margin,model.vectors[0].vocabulary_)[0]
               for t,p in zip(texts,probs)]
    ranked = [[CLASSES[i] for i in np.argsort(p)[::-1][:3]] for p in probs]
    return dict(count=len(rows), majority=score(truth,dummy.predict([[0]]*len(rows)).tolist()),
                keywords=score(truth,[keyword(t) for t in texts]),
                raw_ml=score(truth,[r[0] if p.any() else "UNKNOWN" for p,r in zip(probs,ranked)]),
                guarded_ml=score(truth,guesses),
                raw_top3=sum(y in r and bool(p.any()) for y,r,p in zip(truth,ranked,probs))/len(rows))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true", help="evaluate only the pinned release")
    args = parser.parse_args()
    train, validation, test = partitions()
    texts = train_text(train)
    labels = [r["label"] for r in train]
    dest = Path("artifacts/day09")
    dest.mkdir(parents=True, exist_ok=True)
    if args.test:
        model = load()
        if model is None:
            raise ValueError("Missing or unverified frozen model")
        result = dict(sha256=PIN, order=CLASSES+["UNKNOWN"], test=evaluate(model,labels,test))
        # Keep the original experiment separate from the post-review input check.
        runtime = score([r["label"] for r in test], [model.predict(r["text"])[0] for r in test])
        (dest/"runtime.json").write_text(json.dumps(runtime, sort_keys=True, indent=2), encoding="utf8")
        path = dest/"test.json"
    else:
        tracemalloc.start()
        start = perf_counter()
        data = fit(texts,labels)
        seconds = perf_counter()-start
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        best, trials = tune(Model(data),validation)
        data.update(threshold=best["threshold"], margin=best["margin"])
        raw = encode(data)
        (dest/"uk09.json").write_bytes(raw)
        result = dict(sha256=sha256(raw).hexdigest(), fit_seconds=seconds, peak_python_bytes=peak,
                      train=len(texts), selected=best, grid=trials, order=CLASSES+["UNKNOWN"],
                      validation=evaluate(Model(data),labels,validation), masked=cluster(texts))
        path = dest/"validation.json"
    path.write_text(json.dumps(result, sort_keys=True, indent=2), encoding="utf8")
    print(path, result["sha256"])


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
