
.section .text
.globl _start
_start:
li t0, 1000
li t1, 1
li t2, 7
1: mul t1, t1, t2
 addi t1, t1, 3
 addi t0, t0, -1
 bnez t0, 1b

li a0, 0
li a7, 93
ecall
