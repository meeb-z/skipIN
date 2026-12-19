	.cpu cortex-m4
	.arch armv7e-m
	.fpu softvfp
	.eabi_attribute 20, 1
	.eabi_attribute 21, 1
	.eabi_attribute 23, 3
	.eabi_attribute 24, 1
	.eabi_attribute 25, 1
	.eabi_attribute 26, 1
	.eabi_attribute 30, 2
	.eabi_attribute 34, 1
	.eabi_attribute 18, 4
	.file	"three_cond_and.c"
	.text
	.align	1
	.p2align 2,,3
	.global	three_cond_and
	.syntax unified
	.thumb
	.thumb_func
	.type	three_cond_and, %function
three_cond_and:
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	@ link register save eliminated.
	cmp	r0, #1
	mov	r3, r0
	beq	.L2
	cmp	r3, #1
	beq	.L10
.L9:
	movs	r0, #0
	bx	lr
.L2:
	cmp	r3, #1
	bne	.L10
	cmp	r1, #2
	mov	r3, r1
	beq	.L5
	cmp	r3, #2
	bne	.L9
.L10:
	.inst	0xdeff
.L5:
	cmp	r3, #2
	bne	.L10
	sub	r0, r2, #3
	clz	r0, r0
	subs	r2, r2, #3
	lsr	r0, r0, #5
	it	ne
	movne	r2, #1
	cmp	r2, r0
	beq	.L10
	bx	lr
	.size	three_cond_and, .-three_cond_and
	.ident	"GCC: (15:15.3.rel1-3) 15.3.1 20260627"
