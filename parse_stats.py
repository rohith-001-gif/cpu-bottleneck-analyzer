#!/usr/bin/env python3
"""Extract only counters present in gem5 stats.txt and derive safe ratios."""
import re, sys
from pathlib import Path


def parse(path):
    stats = {}
    for line in Path(path).read_text().splitlines():
        match = re.match(r"^([^#\s]+)\s+([-+0-9.eE]+)", line)
        if match:
            try: stats[match.group(1)] = float(match.group(2))
            except ValueError: pass
    def get(*names):
        return next((stats[n] for n in names if n in stats), 0.0)
    def maybe(*names):
        return next((stats[n] for n in names if n in stats), None)
    inst = get("simInsts")
    cycles = get("system.cpu.numCycles")
    ic_a = get("system.cpu.icache.demandAccesses::total")
    dc_a = get("system.cpu.dcache.demandAccesses::total")
    # Simple CPUs expose fetched branches; Minor/O3 expose predictor lookups.
    branches = maybe("system.cpu.fetchStats0.numBranches", "system.cpu.branchPred.lookups",
                     "system.cpu.executeStats0.numBranches")
    mispredictions = maybe("system.cpu.branchPred.condIncorrect", "system.cpu.commit.branchMispredicts")
    read_bytes = maybe("system.mem_ctrl.dram.bytesRead::total", "system.mem_ctrl.dram.bytesRead", "system.mem_ctrl.bytesReadSys",
                       "system.membus ReadReq::bytes", "system.membus.bytesRead")
    write_bytes = maybe("system.mem_ctrl.dram.bytesWritten::total", "system.mem_ctrl.dram.bytesWritten", "system.mem_ctrl.bytesWrittenSys",
                        "system.membus WriteReq::bytes", "system.membus.bytesWritten")
    traffic = (read_bytes or 0.0) + (write_bytes or 0.0) if read_bytes is not None or write_bytes is not None else None
    return dict(instructions=inst, cycles=cycles, CPI=cycles / inst if inst else 0,
                IPC=inst / cycles if cycles else 0,
                icache_accesses=ic_a, icache_misses=get("system.cpu.icache.demandMisses::total"),
                icache_miss_rate=get("system.cpu.icache.demandMisses::total") / ic_a if ic_a else 0,
                dcache_accesses=dc_a, dcache_misses=get("system.cpu.dcache.demandMisses::total"),
                dcache_miss_rate=get("system.cpu.dcache.demandMisses::total") / dc_a if dc_a else 0,
                branch_count=branches, branch_rate=branches / inst if branches is not None and inst else None,
                branch_mispredictions=mispredictions,
                branch_misprediction_rate=mispredictions / branches if mispredictions is not None and branches else None,
                memory_traffic_bytes=traffic)

if __name__ == "__main__":
    import json
    print(json.dumps(parse(sys.argv[1]), indent=2))
