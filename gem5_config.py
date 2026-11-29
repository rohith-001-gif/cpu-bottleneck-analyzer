import m5
from m5.objects import *

import sys
import os

# -----------------------------
# 1. Get workload from command line
# -----------------------------
binary = sys.argv[1]
cpu_type = sys.argv[2] if len(sys.argv) > 2 else "TimingSimpleCPU"

# -----------------------------
# 2. Create the system
# -----------------------------
system = System()

system.clk_domain = SrcClockDomain()
system.clk_domain.clock = "1GHz"
system.clk_domain.voltage_domain = VoltageDomain()

system.mem_mode = "atomic" if cpu_type == "AtomicSimpleCPU" else "timing"
system.mem_ranges = [AddrRange("512MB")]

# -----------------------------
# 3. Create RISC-V CPU
# -----------------------------
cpu_classes = {
    "AtomicSimpleCPU": RiscvAtomicSimpleCPU,
    "TimingSimpleCPU": RiscvTimingSimpleCPU,
    "MinorCPU": RiscvMinorCPU,
    "O3CPU": RiscvO3CPU,
}
if cpu_type not in cpu_classes:
    raise ValueError("Unsupported CPU model: " + cpu_type)
system.cpu = cpu_classes[cpu_type]()
system.cpu.createInterruptController()
# -----------------------------
# 4. Create L1 caches
# -----------------------------
system.cpu.icache = Cache()
system.cpu.icache.size = "16kB"
system.cpu.icache.assoc = 2
system.cpu.icache.tag_latency = 2
system.cpu.icache.data_latency = 2
system.cpu.icache.response_latency = 2
system.cpu.icache.mshrs = 4
system.cpu.icache.tgts_per_mshr = 20

system.cpu.dcache = Cache()
system.cpu.dcache.size = "64kB"
system.cpu.dcache.assoc = 2
system.cpu.dcache.tag_latency = 2
system.cpu.dcache.data_latency = 2
system.cpu.dcache.response_latency = 2
system.cpu.dcache.mshrs = 4
system.cpu.dcache.tgts_per_mshr = 20

# -----------------------------
# 5. Create memory bus
# -----------------------------
system.membus = SystemXBar()

system.cpu.icache.mem_side = system.membus.cpu_side_ports
system.cpu.dcache.mem_side = system.membus.cpu_side_ports

system.cpu.icache.cpu_side = system.cpu.icache_port
system.cpu.dcache.cpu_side = system.cpu.dcache_port

# -----------------------------
# 6. Create memory
# -----------------------------
system.mem_ctrl = MemCtrl()
system.mem_ctrl.dram = DDR3_1600_8x8()
system.mem_ctrl.dram.range = system.mem_ranges[0]
system.mem_ctrl.port = system.membus.mem_side_ports

system.system_port = system.membus.cpu_side_ports

# -----------------------------
# 7. Give CPU the workload
# -----------------------------
process = Process()
process.cmd = [binary]

system.workload = SEWorkload.init_compatible(binary)
system.cpu.workload = process
system.cpu.createThreads()

# -----------------------------
# 8. Start simulation
# -----------------------------
root = Root(full_system=False, system=system)

m5.instantiate()

print("Beginning simulation!")
exit_event = m5.simulate()

print(
    "Exiting @ tick %i because %s"
    % (m5.curTick(), exit_event.getCause())
)
