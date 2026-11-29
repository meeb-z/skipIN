# Hand Analysis: `pin_check` Instruction-Skip Experiment

**Build:** GCC, ARM Cortex-M4  
**Success condition:** Granted means `r0 != 0` at function return.  
**Method:** Manual instruction-by-instruction tracing.

---

## Part 1: -O2 Analysis

### Instruction Listing

| Address | Instruction |
|---|---|
| 0x0 | `subs r0, r0, r1` |
| 0x2 | `clz r0, r0` |
| 0x6 | `lsrs r0, r0, #5` |
| 0x8 | `bx lr` |

### Input 1: entered = 1234, stored = 4321

Initial state:
- r0 = 1234
- r1 = 4321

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
| CLZ | 21 | 32 - 11 |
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

Normal execution:
- SUBS: 4321 - 1234 = 3087
- CLZ: 32 - 12 = 20
- LSRS: 20 >> 5 = 0

**Result: Denied**

**Skip analysis**

| Skipped instruction | Final r0 | Result |
|---|---:|---|
| SUBS | 0 | Denied |
| CLZ | 96 | Granted |
| LSRS | 20 | Granted |

### -O2 Summary

| Skipped instruction | Input 1 | Input 2 |
|---|---|---|
| SUBS | Denied | Denied |
| CLZ | Granted | Granted |
| LSRS | Denied | Granted |

---

## Part 2: -O0 Analysis

### Instruction Listing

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

### Important Register and Flag Rules

- `CMP r2, r3` sets Z = 1 when the values are equal.
- `CMP r2, r3` sets Z = 0 when the values are different.
- `BNE` branches when Z = 0.
- If CMP is skipped, the previous Z flag remains unchanged.
- `MOVS r3, #0` sets r3 to zero.
- `MOVS r3, #1` sets r3 to one.
- `MOV r0, r3` transfers the result into the return register.

### Normal Execution: Input 1

Entered = 1234, stored = 4321.

| After | r0 | r1 | r2 | r3 | Z | Next |
|---|---:|---:|---:|---:|---:|---|
| Start | 1234 | 4321 | - | - | Unknown | 0x0 |
| LDR r2 | 1234 | 4321 | 1234 | - | Unknown | 0xC |
| LDR r3 | 1234 | 4321 | 1234 | 4321 | Unknown | 0xE |
| CMP | 1234 | 4321 | 1234 | 4321 | 0 | 0x10 |
| BNE | 1234 | 4321 | 1234 | 4321 | 0 | 0x16 |
| MOVS r3,#0 | 1234 | 4321 | 1234 | 0 | 0 | 0x18 |
| MOV r0,r3 | 0 | 4321 | 1234 | 0 | 0 | 0x1A |

**Result: Denied (r0 = 0)**

### Skip BNE (0x10)

Skipping BNE prevents the branch to the failure block. Execution continues to the success block.

| After | r0 | r1 | r2 | r3 | Z | Next |
|---|---:|---:|---:|---:|---:|---|
| Start | 1234 | 4321 | - | - | Unknown | 0x0 |
| LDR r2 | 1234 | 4321 | 1234 | - | Unknown | 0xC |
| LDR r3 | 1234 | 4321 | 1234 | 4321 | Unknown | 0xE |
| CMP | 1234 | 4321 | 1234 | 4321 | 0 | 0x10 |
| BNE | 1234 | 4321 | 1234 | 4321 | 0 | 0x12 (skipped) |
| MOVS r3,#1 | 1234 | 4321 | 1234 | 1 | 1 | 0x14 |
| B.n | 1234 | 4321 | 1234 | 1 | 1 | 0x18 |
| MOV r0,r3 | 1 | 4321 | 1234 | 1 | 1 | 0x1A |

**Result: Granted (r0 = 1)**

### Skip CMP (0xE)

CMP is skipped, so the initial Z flag is preserved.

**Case 1: Initial Z = 0**

| After | r0 | r1 | r2 | r3 | Z | Next |
|---|---:|---:|---:|---:|---:|---|
| Start | 1234 | 4321 | - | - | 0 | 0x0 |
| LDR r2 | 1234 | 4321 | 1234 | - | 0 | 0xC |
| LDR r3 | 1234 | 4321 | 1234 | 4321 | 0 | 0xE |
| CMP | 1234 | 4321 | 1234 | 4321 | 0 | 0x10 (skipped) |
| BNE | 1234 | 4321 | 1234 | 4321 | 0 | 0x16 |
| MOVS r3,#0 | 1234 | 4321 | 1234 | 0 | 0 | 0x18 |
| MOV r0,r3 | 0 | 4321 | 1234 | 0 | 0 | 0x1A |

**Result: Denied (r0 = 0)**

**Case 2: Initial Z = 1**

| After | r0 | r1 | r2 | r3 | Z | Next |
|---|---:|---:|---:|---:|---:|---|
| Start | 1234 | 4321 | - | - | 1 | 0x0 |
| LDR r2 | 1234 | 4321 | 1234 | - | 1 | 0xC |
| LDR r3 | 1234 | 4321 | 1234 | 4321 | 1 | 0xE |
| CMP | 1234 | 4321 | 1234 | 4321 | 1 | 0x10 (skipped) |
| BNE | 1234 | 4321 | 1234 | 4321 | 1 | 0x12 |
| MOVS r3,#1 | 1234 | 4321 | 1234 | 1 | 1 | 0x14 |
| B.n | 1234 | 4321 | 1234 | 1 | 1 | 0x18 |
| MOV r0,r3 | 1 | 4321 | 1234 | 1 | 1 | 0x1A |

**Result: Granted (r0 = 1)**

### Skip MOVS r3,#0 (0x16)

The instruction is skipped, so r3 retains its previous value of 4321.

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

The return-value transfer is skipped, so r0 retains its original value.

| After | r0 | r1 | r2 | r3 | Z | Next |
|---|---:|---:|---:|---:|---:|---|
| Start | 1234 | 4321 | - | - | Unknown | 0x0 |
| LDR r2 | 1234 | 4321 | 1234 | - | Unknown | 0xC |
| LDR r3 | 1234 | 4321 | 1234 | 4321 | Unknown | 0xE |
| CMP | 1234 | 4321 | 1234 | 4321 | 0 | 0x10 |
| BNE | 1234 | 4321 | 1234 | 4321 | 0 | 0x16 |
| MOVS r3,#0 | 1234 | 4321 | 1234 | 0 | 0 | 0x18 |
| MOV r0,r3 | 1234 | 4321 | 1234 | 0 | 0 | 0x1A (skipped) |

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

## Part 4: Final Comparison

### -O2 Results

| Skipped instruction | Input 1 | Input 2 |
|---|---|---|
| SUBS | Denied | Denied |
| CLZ | Granted | Granted |
| LSRS | Denied | Granted |

### -O0 Results

| Skipped instruction | Input 1 | Input 2 |
|---|---|---|
| BNE | Granted | Granted |
| CMP (Z = 0) | Denied | Denied |
| CMP (Z = 1) | Granted | Granted |
| MOVS r3,#0 | Granted | Granted |
| MOV r0,r3 | Granted | Granted |

---

## Part 5: Research Conclusions

**1. Which skips granted access at -O0?**

Skipping BNE, MOVS r3,#0, and MOV r0,r3 granted access for both inputs. Skipping CMP also granted access when the initial Z flag was 1.

**2. Which skips granted access at -O2?**

Skipping CLZ granted access for both inputs, while skipping LSRS granted access only for the second input.

**3. Did any answer depend on the input or flags?**

At -O0, skipping CMP depended on the initial Z flag. At -O2, skipping LSRS depended on the input values.

**4. What is different between -O0 and -O2?**

-O0 uses additional registers, conditional branching, and separate instructions for the equality check. -O2 simplifies the check into subtraction, leading-zero counting, and shifting. Consequently, different instruction skips produce different security outcomes.

### Main Research Observation

Compiler optimization changes the structure of security checks at the assembly level. The same source-level security condition can have different instruction sequences and different instruction-skip outcomes depending on compiler optimization settings.

This demonstrates the importance of analyzing compiled machine code rather than relying only on source-code inspection.

### Experimental Limitation

These results are based on manual instruction-skip simulation. They demonstrate the logical consequences of skipping individual instructions but do not establish that physical fault injection on a Cortex-M4 will necessarily produce identical behavior. Hardware validation is required for that conclusion.

---

**Compiler:** GCC  
**Architecture:** ARM Cortex-M4  
**Optimization levels:** -O0 and -O2  
**Analysis type:** Manual instruction-level tracing  
**Success criterion:** Non-zero return value in r0
