#!/usr/bin/env python3
"""Predict the bottleneck for a workload name in dataset.csv."""
import csv, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
if len(sys.argv)!=2: raise SystemExit("Usage: python3 predict.py WORKLOAD (e.g. memory_3000)")
rows=list(csv.DictReader((ROOT/"dataset.csv").open()))
row=next((r for r in reversed(rows) if r['workload']==sys.argv[1]), None)
if row is None: raise SystemExit(f"No recorded run named {sys.argv[1]}")
import json
model=json.loads((ROOT/"model.json").read_text())["tree"]
while "feature" in model:
    model = model["left"] if float(row[model["feature"]]) <= model["threshold"] else model["right"]
print("CPU Bottleneck Analysis\n-----------------------")
print(f"Workload: {row['workload']}\nCPI: {float(row['CPI']):.4f}\nIPC: {float(row['IPC']):.4f}\nI-cache miss rate: {float(row['icache_miss_rate']):.4f}\nD-cache miss rate: {float(row['dcache_miss_rate']):.4f}\nBranch rate: {float(row['branch_rate']):.4f}\nPredicted bottleneck: {model["prediction"]}")
