# Hand Analysis: `pin_check` Instruction-Skip Experiment

**Build:** GCC, ARM Cortex-M4
**Success condition:** Granted means `r0 != 0` at function return.
**Method:** Manual instruction-by-instruction tracing on paper.

---

## Part 1: -O2 Analysis

### Instruction listing

| Address | Instruction |
|---|---|
| 0x0 | `subs r0, r0, r1` |
| 0x2 | `clz r0, r0` |
| 0x6 | `lsrs r0, r0, #5` |
| 0x8 | `bx lr` |

### Input 1: entered = 1234, stored = 4321

Initial state: r0 = 1234, r1 = 4321

**Normal execution**

| After | r0 | Reason |
|---|---|---|
| Start | 1234 | Initial value |
| SUBS | 0xFFFFF3F1 | 1234 - 4321 = -3087 |
| CLZ | 0 | Top bit is 1 |
| LSRS | 0 | 0 >> 5 = 0 |

**Result: Denied**

**Skip SUBS**

| After | r0 | Reason |
|---|---|---|
| Start | 1234 | Initial value |
| SUBS | 1234 | Skipped |
| CLZ | 21 | 32 - 11 (1234 needs 11 bits) |
| LSRS | 0 | 21 >> 5 = 0 |

**Result: Denied**

**Skip CLZ**

| After | r0 | Reason |
|---|---|---|
| Start | 1234 | Initial value |
| SUBS | 0xFFFFF3F1 | Subtraction |
| CLZ | 0xFFFFF3F1 | Skipped |
| LSRS | 0x07FFFF9F | Right shift by 5 |

**Result: Granted**

**Skip LSRS**

| After | r0 | Reason |
|---|---|---|
| Start | 1234 | Initial value |
| SUBS | 0xFFFFF3F1 | Subtraction |
| CLZ | 0 | Top bit is 1 |
| LSRS | 0 | Skipped |

**Result: Denied**

### Input 2: entered = 4321, stored = 1234

Initial state: r0 = 4321, r1 = 1234

**Normal execution**

| After | r0 | Reason |
|---|---|---|
| Start | 4321 | Initial value |
| SUBS | 3087 | 4321 - 1234 |
| CLZ | 20 | 32 - 12 (3087 needs 12 bits) |
| LSRS | 0 | 20 >> 5 = 0 |

**Result: Denied**

**Skip analysis**

| Skipped instruction | Working | Final r0 | Result |
|---|---|---:|---|
| SUBS | r0 stays 4321, CLZ = 32 - 13 = 19, 19 >> 5 = 0 | 0 | Denied |
| CLZ | SUBS gives 3087, CLZ skipped, 3087 >> 5 | 96 | Granted |
| LSRS | SUBS gives 3087, CLZ gives 20, LSRS skipped | 20 | Granted |

### -O2 summary

| Skipped instruction | Input 1 | Input 2 |
|---|---|---|
| SUBS | Denied | Denied |
| CLZ | Granted | Granted |
| LSRS | Denied | Granted |

---

## Part 2: -O0 Analysis

### Instruction listing

Generated using:

```bash
arm-none-eabi-objdump -d build/pin_check_gcc_cortex-m4_O0.o
```

```asm
00000000 <pin_check>:
   0:   b480       push    {r7}
   2:   b083       sub     sp, #12
   4:   af00       add     r7, sp, #0
   6:   6078       str     r0, [r7, #4]
   8:   6039       str     r1, [r7, #0]
   a:   687a       ldr     r2, [r7, #4]
   c:   683b       ldr     r3, [r7, #0]
   e:   429a       cmp     r2, r3
  10:   d101       bne.n   16 <pin_check+0x16>
  12:   2301       movs    r3, #1
  14:   e000       b.n     18 <pin_check+0x18>
  16:   2300       movs    r3, #0
  18:   4618       mov     r0, r3
  1a:   370c       adds    r7, #12
  1c:   46bd       mov     sp, r7
  1e:   bc80       pop     {r7}
  20:   4770       bx      lr
```

### Register and flag rules

- `CMP r2, r3` sets Z = 1 when the values are equal, and Z = 0 when they are different.
- `BNE` branches when Z = 0.
- If CMP is skipped, the previous Z flag stays unchanged.
- `MOVS` also sets the flags from its result: Z = 1 if the result is 0, otherwise Z = 0.
- `MOV r0, r3` does not change the flags.
- `MOVS r3, #0` sets r3 to zero. `MOVS r3, #1` sets r3 to one.
- `MOV r0, r3` transfers the result into the return register.

### Instructions not traced

`push`, `sub sp`, `add r7`, the two `str` instructions, and the final `adds`, `mov sp`, `pop` do not change r0-r3 or Z in the normal run, so they are left out of the tables. Skipping them is not analysed here.

### Normal execution: Input 1

Entered = 1234, stored = 4321.

| After | r0 | r1 | r2 | r3 | Z | Next |
|---|---:|---:|---:|---:|---:|---|
| Start | 1234 | 4321 | - | - | Unknown | 0x0 |
| LDR r2 | 1234 | 4321 | 1234 | - | Unknown | 0xC |
| LDR r3 | 1234 | 4321 | 1234 | 4321 | Unknown | 0xE |
| CMP | 1234 | 4321 | 1234 | 4321 | 0 | 0x10 |
| BNE | 1234 | 4321 | 1234 | 4321 | 0 | 0x16 |
| MOVS r3,#0 | 1234 | 4321 | 1234 | 0 | 1 | 0x18 |
| MOV r0,r3 | 0 | 4321 | 1234 | 0 | 1 | 0x1A |

**Result: Denied (r0 = 0)**

### Skip BNE (0x10)

Skipping BNE prevents the branch to the failure block, so execution continues into the success block.

| After | r0 | r1 | r2 | r3 | Z | Next |
|---|---:|---:|---:|---:|---:|---|
| Start | 1234 | 4321 | - | - | Unknown | 0x0 |
| LDR r2 | 1234 | 4321 | 1234 | - | Unknown | 0xC |
| LDR r3 | 1234 | 4321 | 1234 | 4321 | Unknown | 0xE |
| CMP | 1234 | 4321 | 1234 | 4321 | 0 | 0x10 |
| BNE | 1234 | 4321 | 1234 | 4321 | 0 | 0x12 (skipped) |
| MOVS r3,#1 | 1234 | 4321 | 1234 | 1 | 0 | 0x14 |
| B.n | 1234 | 4321 | 1234 | 1 | 0 | 0x18 |
| MOV r0,r3 | 1 | 4321 | 1234 | 1 | 0 | 0x1A |

**Result: Granted (r0 = 1)**

### Skip CMP (0xE)

CMP is skipped, so the initial Z flag is kept.

**Case 1: Initial Z = 0**

| After | r0 | r1 | r2 | r3 | Z | Next |
|---|---:|---:|---:|---:|---:|---|
| Start | 1234 | 4321 | - | - | 0 | 0x0 |
| LDR r2 | 1234 | 4321 | 1234 | - | 0 | 0xC |
| LDR r3 | 1234 | 4321 | 1234 | 4321 | 0 | 0xE |
| CMP | 1234 | 4321 | 1234 | 4321 | 0 | 0x10 (skipped) |
| BNE | 1234 | 4321 | 1234 | 4321 | 0 | 0x16 |
| MOVS r3,#0 | 1234 | 4321 | 1234 | 0 | 1 | 0x18 |
| MOV r0,r3 | 0 | 4321 | 1234 | 0 | 1 | 0x1A |

**Result: Denied (r0 = 0)**

**Case 2: Initial Z = 1**

| After | r0 | r1 | r2 | r3 | Z | Next |
|---|---:|---:|---:|---:|---:|---|
| Start | 1234 | 4321 | - | - | 1 | 0x0 |
| LDR r2 | 1234 | 4321 | 1234 | - | 1 | 0xC |
| LDR r3 | 1234 | 4321 | 1234 | 4321 | 1 | 0xE |
| CMP | 1234 | 4321 | 1234 | 4321 | 1 | 0x10 (skipped) |
| BNE | 1234 | 4321 | 1234 | 4321 | 1 | 0x12 |
| MOVS r3,#1 | 1234 | 4321 | 1234 | 1 | 0 | 0x14 |
| B.n | 1234 | 4321 | 1234 | 1 | 0 | 0x18 |
| MOV r0,r3 | 1 | 4321 | 1234 | 1 | 0 | 0x1A |

**Result: Granted (r0 = 1)**

### Skip MOVS r3,#0 (0x16)

The instruction is skipped, so r3 keeps its earlier value of 4321.

| After | r0 | r1 | r2 | r3 | Z | Next |
|---|---:|---:|---:|---:|---:|---|
| Start | 1234 | 4321 | - | - | Unknown | 0x0 |
| LDR r2 | 1234 | 4321 | 1234 | - | Unknown | 0xC |
| LDR r3 | 1234 | 4321 | 1234 | 4321 | Unknown | 0xE |
| CMP | 1234 | 4321 | 1234 | 4321 | 0 | 0x10 |
| BNE | 1234 | 4321 | 1234 | 4321 | 0 | 0x16 |
| MOVS r3,#0 | 1234 | 4321 | 1234 | 4321 | 0 | 0x18 (skipped) |
| MOV r0,r3 | 4321 | 4321 | 1234 | 4321 | 0 | 0x1A |

**Result: Granted (r0 = 4321)**

### Skip MOV r0,r3 (0x18)

The return-value transfer is skipped, so r0 keeps its original value.

| After | r0 | r1 | r2 | r3 | Z | Next |
|---|---:|---:|---:|---:|---:|---|
| Start | 1234 | 4321 | - | - | Unknown | 0x0 |
| LDR r2 | 1234 | 4321 | 1234 | - | Unknown | 0xC |
| LDR r3 | 1234 | 4321 | 1234 | 4321 | Unknown | 0xE |
| CMP | 1234 | 4321 | 1234 | 4321 | 0 | 0x10 |
| BNE | 1234 | 4321 | 1234 | 4321 | 0 | 0x16 |
| MOVS r3,#0 | 1234 | 4321 | 1234 | 0 | 1 | 0x18 |
| MOV r0,r3 | 1234 | 4321 | 1234 | 0 | 1 | 0x1A (skipped) |

**Result: Granted (r0 = 1234)**

---

## Part 3: -O0 Results for Both Inputs

Input 1: entered = 1234, stored = 4321.
Input 2: entered = 4321, stored = 1234.

| Skipped instruction | Input 1 | Input 2 |
|---|---|---|
| BNE | Granted | Granted |
| CMP (Z = 0) | Denied | Denied |
| CMP (Z = 1) | Granted | Granted |
| MOVS r3,#0 | Granted | Granted |
| MOV r0,r3 | Granted | Granted |

---

## Part 4: Extra inputs (edge cases)

Two inputs were not enough to judge every skip, so I tested edge cases.

### -O2: skip SUBS, entered = 0, stored = 5

| After | r0 | Reason |
|---|---|---|
| Start | 0 | Initial value |
| SUBS | 0 | Skipped |
| CLZ | 32 | CLZ of zero is 32 |
| LSRS | 1 | 32 >> 5 = 1 |

**Result: Granted**

### -O0: skip MOVS r3,#0, entered = 5, stored = 0

| After | r0 | r3 | Reason |
|---|---|---|---|
| Start | 5 | - | Initial value |
| LDR r2 | 5 | - | Load entered |
| LDR r3 | 5 | 0 | Load stored |
| CMP | 5 | 0 | Z = 0 |
| BNE | 5 | 0 | Branch to 0x16 |
| MOVS r3,#0 | 5 | 0 | Skipped; r3 remains 0 |
| MOV r0,r3 | 0 | 0 | Copy r3 into r0 |

**Result: Denied**

### What I learned from the edge cases

- At -O2, skipping SUBS grants access only when the entered value is 0, because CLZ of 0 is 32 and 32 >> 5 is 1.
- At -O0, skipping MOVS r3,#0 grants access unless the stored PIN is 0, because r3 still holds the stored PIN and that value is returned.
- An entered value of 0 is realistic, since 0 is often what an empty or default input looks like.

---

## Part 5: Research Conclusions

**1. Which skips granted access at -O0?**

Skipping BNE, MOVS r3,#0, and MOV r0,r3 granted access for both inputs. Skipping CMP also granted access when the initial Z flag was 1.

**2. Which skips granted access at -O2?**

Skipping CLZ granted access for both inputs, while skipping LSRS granted access only for the second input. Skipping SUBS granted access only for entered = 0.

**3. Did any answer depend on the input or flags?**

At -O0, skipping CMP depended on the initial Z flag, and skipping MOVS r3,#0 depended on the stored PIN. At -O2, skipping LSRS and SUBS depended on the input values.

**4. What is different between -O0 and -O2?**

-O0 uses additional registers, a conditional branch, and separate instructions for the equality check. -O2 has no branch at all: it turns the check into subtraction, leading-zero counting, and a shift. Consequently, different instruction skips produce different security outcomes.

**5. Were two inputs enough?**

No. Two inputs showed different skip outcomes, but the edge cases revealed that some skips depend on the actual input values. More test cases are needed for a reliable assessment, so the simulator will test a fixed set of wrong inputs. A skip will count as vulnerable if any wrong input from the set is granted, and the fraction of inputs granted will also be reported.

### Main research observation

Compiler optimization changes the structure of security checks at the assembly level. The same source-level condition can have different instruction sequences and different instruction-skip outcomes depending on compiler optimization settings. This shows why compiled machine code must be analysed, not only the source code.

### Limitation

These results come from manual tracing. They show the logical consequence of skipping individual instructions, but they do not prove that physical fault injection on a Cortex-M4 would behave identically. Hardware validation is needed for that.

---

**Compiler:** GCC
**Architecture:** ARM Cortex-M4
**Optimization levels:** -O0 and -O2
**Analysis type:** Manual instruction-level tracing
**Success criterion:** Non-zero return value in r0
