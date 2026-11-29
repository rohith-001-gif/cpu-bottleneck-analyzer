#!/usr/bin/env python3
"""Train a tiny, readable categorical decision tree with standard-library Python."""
import csv, json
from pathlib import Path
from collections import Counter
ROOT = Path(__file__).resolve().parent
FEATURES = ["CPI", "IPC", "icache_miss_rate", "dcache_miss_rate", "branch_rate"]


def entropy(labels):
    from math import log2
    n = len(labels)
    return -sum((c/n)*log2(c/n) for c in Counter(labels).values()) if n else 0


def build(rows, depth=0, max_depth=3):
    labels = [r["label"] for r in rows]
    majority = Counter(labels).most_common(1)[0][0]
    node = {"prediction": majority, "counts": dict(Counter(labels))}
    if len(set(labels)) < 2 or depth >= max_depth: return node
    best = None
    base = entropy(labels)
    for feature in FEATURES:
        values = sorted(set(float(r[feature]) for r in rows))
        for threshold in [(a+b)/2 for a,b in zip(values, values[1:])]:
            left = [r for r in rows if float(r[feature]) <= threshold]
            right = [r for r in rows if float(r[feature]) > threshold]
            gain = base - len(left)/len(rows)*entropy([r['label'] for r in left]) - len(right)/len(rows)*entropy([r['label'] for r in right])
            if best is None or gain > best[0]: best = (gain, feature, threshold, left, right)
    if best is None or best[0] <= 1e-12: return node
    _, feature, threshold, left, right = best
    node.update(feature=feature, threshold=threshold, left=build(left, depth+1, max_depth), right=build(right, depth+1, max_depth))
    return node


def predict(tree, row):
    while "feature" in tree:
        tree = tree["left"] if float(row[tree["feature"]]) <= tree["threshold"] else tree["right"]
    return tree["prediction"]

rows = list(csv.DictReader((ROOT/"dataset.csv").open()))
if not rows: raise SystemExit("dataset.csv has no simulations; run python3 run_all.py")
# Hold out each intensity level in turn; this tests unseen workload sizes.
actual, guessed = [], []
for intensity in sorted(set(r["workload"].rsplit("_",1)[-1] for r in rows)):
    train = [r for r in rows if not r["workload"].endswith("_"+intensity)]
    test = [r for r in rows if r["workload"].endswith("_"+intensity)]
    if not train: continue
    tree = build(train)
    for row in test: actual.append(row["label"]); guessed.append(predict(tree,row))
model = build(rows)
(ROOT/"model.json").write_text(json.dumps({"features": FEATURES, "tree": model}, indent=2))
labels = sorted(set(actual+guessed))
cm = {a:{g:sum(1 for x,y in zip(actual,guessed) if x==a and y==g) for g in labels} for a in labels}
correct = sum(x==y for x,y in zip(actual,guessed))
per_class = {}
for label in labels:
    tp = cm[label][label]
    fp = sum(cm[other][label] for other in labels if other != label)
    fn = sum(cm[label][other] for other in labels if other != label)
    precision = tp/(tp+fp) if tp+fp else 0
    recall = tp/(tp+fn) if tp+fn else 0
    per_class[label] = {"precision":precision, "recall":recall, "f1":2*precision*recall/(precision+recall) if precision+recall else 0}
report = {"evaluation":"leave-one-intensity-out", "training_rows":len(rows), "held_out_rows":len(actual), "accuracy":correct/len(actual) if actual else None, "per_class":per_class, "confusion_matrix":cm, "limitations":"Small controlled microbenchmark dataset; accuracy is exploratory, not evidence of generalization."}
(ROOT/"evaluation.json").write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
print("Decision tree:", json.dumps(model))
