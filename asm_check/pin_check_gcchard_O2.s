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
	.file	"pin_check.c"
	.text
	.align	1
	.p2align 2,,3
	.global	pin_check
	.syntax unified
	.thumb
	.thumb_func
	.type	pin_check, %function
pin_check:
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	@ link register save eliminated.
	mov	r3, r0
	subs	r0, r0, r1
	mov	r2, r1
	clz	r0, r0
	subs	r3, r3, r2
	lsr	r0, r0, #5
	it	ne
	movne	r3, #1
	cmp	r3, r0
	beq	.L4
	bx	lr
.L4:
	.inst	0xdeff
	.size	pin_check, .-pin_check
	.ident	"GCC: (15:15.3.rel1-3) 15.3.1 20260627"
