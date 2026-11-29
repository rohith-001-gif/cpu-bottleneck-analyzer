
.section .text
.globl _start
_start:
la t4, array
li t0, 3
1: mv t5, t4
li t1, 512
2: lw t2, 0(t5)
 addi t2, t2, 1
 sw t2, 0(t5)
 addi t5, t5, 8
 addi t1, t1, -1
 bnez t1, 2b
 addi t0, t0, -1
 bnez t0, 1b

li a0, 0
li a7, 93
ecall

.section .bss
.align 6
array: .zero 32768
