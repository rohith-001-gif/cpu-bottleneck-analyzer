
.section .text
.globl _start
_start:
li t0, 3000
li t1, 0
li t2, 1
1: andi t3, t0, 1
 beqz t3, 2f
 add t1, t1, t2
 j 3f
2: sub t1, t1, t2
3: addi t0, t0, -1
 bnez t0, 1b

li a0, 0
li a7, 93
ecall
