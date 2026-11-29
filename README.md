# Machine Learning-Based CPU Microarchitectural Bottleneck Prediction Using gem5

## Objective and architecture

This MVP runs controlled RISC-V programs in gem5 23.0.0.1, collects real microarchitectural counters, derives CSV features, and trains a small interpretable decision tree. The modeled system is a 1 GHz `RiscvTimingSimpleCPU`, 16 KiB 2-way L1 instruction cache, 64 KiB 2-way L1 data cache, system crossbar, and DDR3_1600_8x8 memory over a 512 MiB address range. The existing configuration retains the required CPU interrupt controller.

## Workloads and labels

`build_workloads.py` builds freestanding RV64IMAC assembly binaries without libc, avoiding the RVV instructions found in the earlier statically linked C programs. Compute performs integer arithmetic, memory repeatedly reads and writes a 32 KiB array, and branch exercises conditional control flow. Each has three operation counts. Labels COMPUTE, MEMORY, and BRANCH denote the intended dominant resource stressed by each controlled microbenchmark; labels are not an independently measured causal diagnosis. Pipeline is omitted because this simple CPU configuration does not provide a defensible pipeline-stall classification.

## Features and model

`parse_stats.py` reads gem5's `stats.txt`. CPI, IPC, instruction/data cache accesses, misses, miss rates, fetched branch count, and branch count per simulated instruction are derived from counters. A memory traffic counter is exported only if this gem5 build provides an applicable counter; otherwise it is zero and should be treated as unavailable. The CSV rows are tied to separate actual gem5 runs. `train_model.py` builds a shallow Gini/entropy-split decision tree in plain Python, so the project runs without scikit-learn. Evaluation holds out each workload intensity in turn. The small controlled dataset means this is an educational demonstration; its score is exploratory and does not establish generalization. No calibrated probabilities are claimed.

## Run the complete pipeline

Install/build gem5 with the RISC-V target and install `riscv64-linux-gnu-gcc`. The runner looks for `../build/RISCV/gem5.opt` by default; set `GEM5_BIN` if your gem5 executable is elsewhere. For example:

```sh
export GEM5_BIN=/path/to/gem5/build/RISCV/gem5.opt
python3 build_workloads.py
python3 run_all.py
python3 train_model.py
python3 make_plots.py
python3 predict.py memory_3000
```

There are **9 unique workload variants**: 3 classes × 3 sizes. Each time `run_all.py` runs a sweep, it simulates those same 9 variants, appends 9 new measurement rows to `dataset.csv`, and creates a new output folder for every simulation under `results/`. The CSV can contain multiple measurements per variant after repeated sweeps; check its current row count rather than assuming each row is a different workload. Each result folder contains gem5 configuration and stats files. To train after appending runs, run `train_model.py` again.

## Browser dashboard

Run `python3 app.py` from this directory and open `http://127.0.0.1:8765`. The landing page has two workflows: **Analyze one CPU** and **Compare two CPUs**. Both let you select workload variants. The comparison runs the same selected variants on both CPUs and displays CPI, IPC, cycles, instructions, cache accesses/misses/rates, branch counts/rates, branch-misprediction counts/rates when available, and memory traffic when gem5 exposes it. Lower CPI determines the per-workload performance winner; counters that disagree are shown as trade-offs, without inventing one universal score.

All CPU models share the same 1 GHz clock, L1 I-cache (16 KiB), L1 D-cache (64 KiB), crossbar and DDR3-1600 memory system. The selected CPU class changes in gem5. AtomicSimpleCPU uses atomic memory mode; TimingSimpleCPU, MinorCPU and O3CPU use timing mode. CPU-model defaults are retained. The results are comparisons inside this modeled system, not predictions about physical processors. Analysis suggestions are evidence-based next experiments, not causal diagnoses. The dashboard reuses built workload binaries; rebuilding them requires `riscv64-linux-gnu-gcc`. Dataset rows record CPU model and the newly supported counters; older CSV columns are migrated automatically when a run is saved. Stop the server with Ctrl+C. If port 8765 is already occupied, use `GEM5_APP_PORT=8766 python3 app.py`.

## Outputs and limitations

`dataset.csv` contains one row for every measured simulation and the intended class labels. `model.json` is the readable decision tree; `evaluation.json` contains the held-out confusion matrix and accuracy. `plots/cpi.svg` and `plots/dcache_miss_rate.svg` show one latest measured result for each of the 9 variants, so reruns do not crowd the labels. Branch count is gem5's fetched branch counter, not a branch-misprediction counter (the configured predictor is Null). Bus traffic is recorded only if exposed by the selected build. This MVP uses one CPU/cache/memory setup and simple synthetic microbenchmarks; future work can add richer workloads, predictors, pipeline models, and statistically larger configuration sweeps.

## Two-minute explanation

“We designed small assembly workloads that stress arithmetic, data memory, or conditional branches. gem5 runs them on a RISC-V timing CPU with L1 caches and DDR3 memory. It records instruction, cycle, cache, and branch counters. A Python parser turns those real counters into CPI, IPC, and miss rates. We train a small decision tree and hold out different workload sizes during evaluation. The classes describe the resource each controlled benchmark was designed to stress, so the result demonstrates a classification workflow rather than proving the cause of every slowdown.”

