#!/usr/bin/env python3
"""Build tiny freestanding RV64 microbenchmarks; no libc or vector extensions."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "workloads"
# Each class has three increasing work amounts for a small, genuine simulation dataset.
SAMPLES = (1000, 3000, 7000)


def source(kind, count):
    if kind == "compute":
        body = f'''li t0, {count}\nli t1, 1\nli t2, 7\n1: mul t1, t1, t2\n addi t1, t1, 3\n addi t0, t0, -1\n bnez t0, 1b\n'''
    elif kind == "branch":
        body = f'''li t0, {count}\nli t1, 0\nli t2, 1\n1: andi t3, t0, 1\n beqz t3, 2f\n add t1, t1, t2\n j 3f\n2: sub t1, t1, t2\n3: addi t0, t0, -1\n bnez t0, 1b\n'''
    else:
        # 32 KiB array is revisited repeatedly; this stresses L1D while remaining quick.
        body = f'''la t4, array\nli t0, {max(1, count // 1000)}\n1: mv t5, t4\nli t1, 512\n2: lw t2, 0(t5)\n addi t2, t2, 1\n sw t2, 0(t5)\n addi t5, t5, 8\n addi t1, t1, -1\n bnez t1, 2b\n addi t0, t0, -1\n bnez t0, 1b\n'''
    tail = '\n.section .bss\n.align 6\narray: .zero 32768\n' if kind == 'memory' else ''
    return f'''\n.section .text\n.globl _start\n_start:\n{body}\nli a0, 0\nli a7, 93\necall\n{tail}'''

for kind in ("compute", "memory", "branch"):
    for count in SAMPLES:
        name = f"{kind}_{count}"
        asm = OUT / f"{name}.S"
        binary = OUT / name
        asm.write_text(source(kind, count))
        subprocess.run(["riscv64-linux-gnu-gcc", "-nostdlib", "-static", "-march=rv64imac", "-mabi=lp64", "-Wl,-e,_start", str(asm), "-o", str(binary)], check=True)
        print(binary)
