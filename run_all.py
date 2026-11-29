#!/usr/bin/env python3
"""Run every built microbenchmark into a unique gem5 output directory."""
import argparse, csv, os, subprocess, sys
from datetime import datetime
from pathlib import Path
from parse_stats import parse

ROOT = Path(__file__).resolve().parent
GEM5 = Path(os.environ.get("GEM5_BIN", ROOT.parent / "build/RISCV/gem5.opt"))
CONFIG = ROOT / "gem5_config.py"
RESULTS = ROOT / "results"
DATA = ROOT / "dataset.csv"
FIELDS = ["workload", "CPI", "IPC", "icache_miss_rate", "dcache_miss_rate", "branch_rate", "branch_mispredictions", "branch_misprediction_rate", "memory_traffic_bytes", "instructions", "cycles", "icache_accesses", "icache_misses", "dcache_accesses", "dcache_misses", "branch_count", "label", "run_id", "cpu_model"]
parser = argparse.ArgumentParser()
parser.add_argument("--cpu", default="TimingSimpleCPU")
parser.add_argument("--workloads", nargs="*")
args = parser.parse_args()
cpu_type = args.cpu
if cpu_type not in {"AtomicSimpleCPU", "TimingSimpleCPU", "MinorCPU", "O3CPU"}:
    raise SystemExit("CPU must be AtomicSimpleCPU, TimingSimpleCPU, MinorCPU, or O3CPU")

if not (ROOT / "workloads/compute_1000").exists():
    subprocess.run([sys.executable, str(ROOT / "build_workloads.py")], check=True)
new_file = not DATA.exists()
if not new_file:
    with DATA.open(newline="") as old_file:
        old_rows = list(csv.DictReader(old_file))
        old_fields = list(old_rows[0]) if old_rows else []
    if old_fields != FIELDS:
        with DATA.open("w", newline="") as migrated:
            writer = csv.DictWriter(migrated, fieldnames=FIELDS)
            writer.writeheader()
            for old_row in old_rows:
                old_row.setdefault("cpu_model", "TimingSimpleCPU")
                if "branch_misprediction_rate" not in old_fields:
                    # Older parser wrote 0 for counters missing from stats.txt.
                    old_row["memory_traffic_bytes"] = ""
                writer.writerow({key: old_row.get(key, "") for key in FIELDS})
with DATA.open("a", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=FIELDS)
    if new_file: writer.writeheader()
    binaries = sorted(p for p in (ROOT / "workloads").iterdir() if p.is_file() and p.name.rsplit("_", 1)[-1].isdigit())
    if args.workloads:
        requested = set(args.workloads)
        known = {p.name for p in binaries}
        unknown = requested - known
        if unknown: raise SystemExit("Unknown workload(s): " + ", ".join(sorted(unknown)))
        binaries = [p for p in binaries if p.name in requested]
    for binary in binaries:
        name = binary.name
        label, intensity = name.rsplit("_", 1)
        run_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        out = RESULTS / name / run_id
        out.mkdir(parents=True)
        subprocess.run([str(GEM5), f"--outdir={out}", str(CONFIG), str(binary), cpu_type], check=True)
        row = parse(out / "stats.txt")
        row.update(workload=name, label=label.upper(), run_id=run_id, cpu_model=cpu_type)
        writer.writerow({key: row[key] for key in FIELDS})
        file.flush()
        print(f"{name}: CPI={row['CPI']:.4f} IPC={row['IPC']:.4f} D-miss={row['dcache_miss_rate']:.4f}")
