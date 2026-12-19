# Research Notes — Instruction-Skip Fault Susceptibility

## 1. Project Overview

This project investigates the susceptibility of compiled embedded security-checking functions to instruction-skip faults.

The experiments compare:
- Compilers: GCC, hardened GCC, and Clang.
- Optimization levels: O0, O1, O2, O3, and Os.
- Target architectures: ARM Cortex-M3 and Cortex-M4.
- Security-checking functions: 25 C functions.

The objective is to determine how compiler selection, optimization, and compiler hardening affect the number of potentially vulnerable instruction-skip points.

## 2. Crash Audit

A crash audit was performed to verify the reproducibility of previously recorded crash outcomes.

The audit script is `audit_crashes.py`. The audit results are stored in `audit_final/`.

### Audit results

| Metric | Cortex-M4 | Cortex-M3 |
|---|---:|---:|
| Total result rows | 46,476 | 46,476 |
| Historical crash cases replayed | 5,349 | 5,617 |
| Changed outcomes | 0 | 0 |
| Unresolved cases | 0 | 0 |

All previously recorded crash cases reproduced under the current simulator configuration. No crash cases required reclassification.

This audit establishes reproducibility within the implemented simulation environment. It does not establish physical fault-injection exploitability.

## 3. Validation

Additional validation was performed:

- Baseline validation: 7,920 out of 7,920 checks passed across 750 builds.
- Assembly-offset validation: 18 out of 18 checks passed.
- Crash replay: all historical crash cases reproduced without changed or unresolved outcomes.

These checks support the consistency of the experimental pipeline.

## 4. Main Findings

The analysis indicates that compiler configuration has a substantial effect on simulated instruction-skip susceptibility.

Key observations:

1. Clang showed relatively high mean vulnerable percentages at optimization levels O1–Os.
2. GCC showed different vulnerability patterns across optimization levels.
3. Hardened GCC generally reduced the aggregate number of vulnerable skip points compared with standard GCC.
4. Hardening did not improve every individual function and configuration.
5. Cortex-M3 and Cortex-M4 produced identical vulnerable-point summaries in 366 of 375 configurations; the compiled code differs in 56 builds (see section 12).

Hardening should therefore not be considered a universal solution to instruction-skip faults.

## 5. Directory Structure

- `audit_crashes.py`: script used to replay and audit previously recorded crash cases.
- `audit_final/`: the audited experimental data and analysis outputs.
  - `results.csv`: Cortex-M4 results.
  - `results_m3.csv`: Cortex-M3 results.
  - `results_crash_audit.csv`: Cortex-M4 crash-audit report.
  - `results_m3_crash_audit.csv`: Cortex-M3 crash-audit report.
  - `summary.csv`: Cortex-M4 configuration summaries.
  - `summary_m3_fixed.csv`: Cortex-M3 configuration summaries.
  - `analyze.py`: Cortex-M4 statistical analysis.
  - `analyze_m3.py`: Cortex-M3 statistical analysis.
  - `compare_cores.py`: Cortex-M3 and Cortex-M4 comparison.
  - `patterns.py`: Cortex-M4 vulnerable-instruction pattern analysis.
  - `patterns_m3.py`: Cortex-M3 vulnerable-instruction pattern analysis.
  - `analysis/`: Cortex-M4 generated tables and chart.
  - `analysis_m3/`: Cortex-M3 generated tables and chart.

## 6. Reproducing the Analysis

From the `audit_final` directory:

~~~bash
python3 analyze.py
python3 analyze_m3.py
python3 patterns.py
python3 patterns_m3.py
python3 compare_cores.py
~~~

To repeat the crash audit, run the audit script from the repository root:

~~~bash
python3 audit_crashes.py
~~~

## 7. Experimental Limitations

The results represent instruction-skip susceptibility under the implemented emulator and test conditions.

Important limitations:

- The experiments use emulation rather than physical fault injection.
- The tested inputs are fixed and do not represent exhaustive input coverage.
- Only instruction slots reached during baseline execution are considered.
- One instruction is skipped at a time.
- The results should not be interpreted as proof that a physical device can be compromised.

## 8. Research Status

The crash audit and analysis regeneration have been completed.

The audited results are retained for reproducibility and for use in the research paper.

Future work may include physical fault-injection experiments, broader input coverage, and evaluation on additional embedded processor architectures.

## 9. Logged Sweep and Simulator Patch

`skipsim.py` was patched (commit a8b6c5a) to record how each run ends: `end_pc` (offset where the run ended) and `end_kind` (`returned`, `left_function`, `trap_udf`, or `other_fault:<reason>`). The patch does not change simulation logic or outcomes.

The full 750-build sweep was rerun with the patched simulator:
- `results_logged_m4.csv`, `results_logged_m3.csv` (46,476 rows each)
- `summary_logged_m4.csv`, `summary_logged_m3.csv` (375 builds each)

Checks: outcome counts are identical to the original `results.csv` and `results_m3.csv`; vulnerable/total summaries are identical to `summary.csv` and `summary_m3_fixed.csv`; no SANITY_FAIL lines.

Provenance: `results.csv`, `results_m3.csv`, `audit_final/` came from the original simulator. `*_logged_*` files and `trap_check.csv` came from the patched simulator. Outcomes are identical between the two.

## 10. Crash Classification (documented)

| | Cortex-M4 | Cortex-M3 |
|---|---|---|
| Total crash rows | 5,349 | 5,617 |
| gcc: invalid memory write (`UC_ERR_WRITE_UNMAPPED`) | 264 | 264 |
| gcc: udf trap | 0 | 0 |
| gcchard: invalid memory write (`UC_ERR_WRITE_UNMAPPED`) | 264 | 264 |
| gcchard: CPU exception (`UC_ERR_EXCEPTION`) | 34 | 34 |
| gcchard: udf trap | 4,787 | 5,055 |
| clang: crashes | 0 | 0 |

(Counts taken from `end_kind` in `results_logged_m4.csv` and `results_logged_m3.csv`; corrected on 19 Dec 2026, an earlier version of this table merged the 264 + 34 as "298 unmapped-memory fault".)

- Invalid memory writes: 528 (264 in gcc and 264 in gcchard) come from skipping `add r7, sp, #0` at -O0.
- CPU exceptions: 34 come from skipping `push {r4, lr}` at -Os (gcchard only). The cause has not been investigated.
- Hardened builds contain a `udf #255` trap instruction (confirmed in the disassembly). This matches the GCC manual's description that the hardening flags trap when the redundant check mismatches.
- In hardened builds, 722 trap crashes per core come from skipping `bx lr`. Execution falls through into the trailing `udf`. In plain GCC the same skip is recorded as `escaped`. This is a code-layout effect, not a fault detected by the check. Trap crashes excluding these: 4,065 (M4) and 4,333 (M3).
- Crashes are never counted as vulnerable points.
- The frame-pointer crashes depend on the 0xA5A5A5A5 register fill; on real hardware `r7` would hold whatever the caller left.

## 11. Assembly Findings (Cortex-M4; pin_check, three_cond_and, inverted_compare, compare_constant_time, or_check; gcc/gcchard at -O0, -O1, -O2)

Documented (from `asm_check/`):
- pin_check at -O2: gcc and clang emit 4 branchless instructions (`subs`, `clz`, `lsrs`, `bx lr`). Hardened GCC emits 11 and computes the comparison twice, ending in `cmp r3, r0` and `beq` to the `udf` trap. The compare and branch skips are not vulnerable; skipping `clz` (8/12 granted) and `lsr.w` (6/12) still is.
- inverted_compare: at -O0 gcc keeps two separate comparisons (1 vulnerable point of 30); at -O1 they are merged into a single `cmp`/`ite` sequence (3 of 5 vulnerable).
- compare_constant_time: gcc and gcchard code is identical at -O0, -O1 and -O2 (straight-line bitwise code, nothing for the hardening flags to act on).
- or_check at -O2: gcc has 7 instruction slots and 2 vulnerable offsets; gcchard has 18 and 5. The hardening adds instructions that are themselves skippable.

Interpretation (not yet tested):
- Skipping a write to `r0` can leave the function argument in the return register, which is then counted as granted.
- The extra instructions in hardened builds are a plausible mechanism for the 12 pairs where hardening increased the vulnerable count; only or_check has been inspected.

## 12. Cortex-M3 versus Cortex-M4

Three levels of agreement (375 builds):
- Machine code identical: 319 of 375 (56 differ: 55 hardened GCC [-O2: 23, -O3: 23, -Os: 9], 1 plain GCC at -O2, 0 Clang).
- Crash counts identical: 332 of 375 (43 differ, all among the 56).
- Vulnerable/total summaries identical: 366 of 375 (9 differ).

Cause: GCC's per-core tuning. Compiling for M4 with `-mtune=cortex-m3` reproduces the M3 build, and compiling for M3 with `-mtune=cortex-m4` reproduces the M4 build. Verified for admin_mode (hardened -O2) and then for all 250 GCC builds with `tune_all.sh` (250 matched, 0 mismatched). The Unicorn M3 and M4 CPU models were not independently compared on identical code.

## 13. Additional Limitations

- A vulnerable point means a skip after which the function returns a non-zero value for a wrong input or Z-start; it does not prove the caller is deceived.
- Registers and stack start at 0xA5A5A5A5, and the Z flag starts at 0 and at 1. Sensitivity to these two choices was tested on Cortex-M4 (section 15); sensitivity to the wrong-input sets has not been tested.
- Hardening increases the number of instructions, so percentages fall partly because the denominator grows. Report counts, totals and percentages together.
- Results depend on the compiler version (arm-none-eabi-gcc 15.3.1, Clang 21.1.8; see `versions.txt`).
- Compiled objects and listings are in `objects/` and `assembly/`; hashes are in `build_hashes.txt`.

## 14. Open Items
- Investigate the 34 hardened -Os faults at `push {r4, lr}`.
- Inspect `double_check` and `complement_check` for merged redundancy.
- Check whether other functions with hardening increases follow the or_check pattern.
- Map vulnerable instructions to source lines.
- Test sensitivity to the wrong-input sets (register fill and Z-start are done, section 15).
- Find out why the register fill value changes the vulnerable offsets of some builds (section 15).
- Add a LICENSE file to the repository.
- Physical validation is future work.

## 15. Sensitivity Analysis (Cortex-M4, 375 builds)

Script: `sensitivity.py`. Outputs: `sensitivity_builds.csv` (per build and variant), `sensitivity_summary.csv`, `sensitivity_report.txt`, `sensitivity_log.txt`. Run from the repository root: `python3 sensitivity.py`.

The baseline variant reproduces `summary.csv` exactly (375 builds compared, 0 differ). Z-only variants are taken from the baseline runs by keeping only runs with that starting Z flag. Total instruction offsets (denominators) did not change in any variant.

| Variant | Vulnerable points | GCC | Hardened GCC | Clang | Builds with different offset set |
|---|---:|---:|---:|---:|---:|
| Baseline (fill 0xA5A5A5A5, Z = 0 and 1) | 1,472 | 537 | 357 | 578 | 0 |
| Fill 0x00000000 | 1,544 | 587 | 385 | 572 | 98 |
| Fill 0xFFFFFFFF | 1,493 | 544 | 364 | 585 | 21 |
| Z start 0 only | 1,388 | 473 | 357 | 558 | 84 |
| Z start 1 only | 1,468 | 533 | 357 | 578 | 4 |

GCC to hardened GCC change: -33.5% (baseline), -34.4% (fill 0), -33.1% (fill 0xFFFFFFFF), -24.5% (Z=0 only), -33.0% (Z=1 only).

- Totals move by up to 5.7% with the fill value or Z start; the effect of hardening stays within -24.5% to -34.4%.
- Hardened GCC totals do not depend on the Z start (357 in both Z-only variants). Plain GCC has 64 points that appear only when Z starts at 1.
- The cause of the fill-value effect has not been investigated.

## 16. Paper Status (19 Dec 2026)

- Authors: Muniba Azam and Moeez Javed (supervisor). Target: IEEE conference format, about 7-8 pages (no official limit given).
- Draft: `SkipIN IEEE Paper Draft.docx` (Word, two-column). Sections: Abstract, Introduction (with RQ1-RQ3), Related Work, Methodology, Results (RQ1, RQ2, RQ3, crashes, M3/M4, sensitivity), Discussion, Conclusion, 17 references.
- Research questions (from the proposal): RQ1 compiler and optimization level; RQ2 assembly patterns behind vulnerable skips; RQ3 hardening flags (reworded to GCC flags only).
- References were checked against publisher, DOI, arXiv or HAL records. Unverified items from an earlier Consensus search were left out.
- Novelty wording: "to the best of our knowledge, based on a non-systematic search". Run the planned searches on Scopus, IEEE Xplore and Google Scholar before submission and record the dates.
- Table III uses the function groups from `functions.sh` (A comparison 5, B flags 4, C verification 4, D counters 4, E multi-condition 4, F hand-hardened 4).
- Related prior work to position against: ARMORY (Hoffmann et al., IEEE TIFS 2021) studies -O1 to -Os on ARM-M with one GCC version; Bréjon et al. studied -O0 and -O2 on VerifyPIN. The contribution here is the 25-function corpus, GCC hardening flags, Clang, five levels, and M3/M4.
