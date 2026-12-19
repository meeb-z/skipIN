# Cortex-M3 vs Cortex-M4 Instruction-Skip Vulnerability Comparison

## 1. Experimental scope

This study examines instruction-skip vulnerability in compiled security-check
functions for ARM Cortex-M3 and Cortex-M4 targets.

The experiment covers:

- 25 C security-check functions.
- Compilers: GCC, hardened GCC, and Clang.
- Optimization levels: O0, O1, O2, O3, and Os.
- Targets: Cortex-M3 and Cortex-M4.
- 375 build configurations per core, 750 object files in total.

The analysis uses compiled object files and a software instruction-skip
simulation. It is not a physical fault-injection experiment.

## 2. Simulator configuration and validation

The simulator was updated to select the Cortex-M3 or Cortex-M4 CPU model
explicitly in Unicorn Engine, rather than relying on its default CPU model.

The updated simulator was run against all 750 object files. Its summary
outputs were compared with the original summary datasets. The reported
vulnerable-instruction counts, total instruction counts, and percentages
matched.

A further raw-results validation examined the nine configurations whose
Cortex-M3 and Cortex-M4 summaries differed. For each configuration and core,
the vulnerable offsets and total unique instruction offsets were derived
from the raw results and compared with the summary data.

All 18 comparisons passed:
- Vulnerable offset counts matched in all 18 comparisons.
- Total instruction offset counts matched in all 18 comparisons.
- No mismatches were observed.

This establishes consistency between the raw results, offset analysis, and
summary datasets. It does not establish that Unicorn perfectly models
physical fault injection on real Cortex-M devices.

## 3. Overall core comparison

There were 375 paired configurations:

- 366 configurations (97.6%) had identical summary results.
- 9 configurations (2.4%) had at least one difference in vulnerable-point
  count or total instruction-point count.

All Clang configurations had identical summary results across the two cores.

The differences were found in GCC and hardened GCC configurations.

## 4. Configurations with differing summaries

| Function | Compiler | Level | M3 vulnerable/total | M4 vulnerable/total |
|---|---|---|---:|---:|
| debug_allowed | gcchard | O2 | 3/17 | 2/17 |
| debug_allowed | gcchard | O3 | 3/17 | 2/17 |
| lockout_check | gcchard | Os | 3/21 | 3/22 |
| pin_4digit_loop | gcc | O2 | 6/10 | 7/10 |
| range_check | gcchard | O2 | 2/25 | 2/24 |
| range_check | gcchard | O3 | 2/25 | 2/24 |
| retry_counter | gcchard | O2 | 2/21 | 1/21 |
| retry_counter | gcchard | O3 | 2/21 | 1/21 |
| retry_counter | gcchard | Os | 2/21 | 2/22 |

The vulnerable count is the number of unique instruction offsets at which at
least one tested input produced a successful bypass in the simulation. It is
not the number of successful input tests.

## 5. Assembly-level observations

The nine differing configurations were examined using disassembly diffs.

### debug_allowed — hardened GCC, O2 and O3

The two cores use different register allocations for intermediate values.
The Cortex-M3 sequence uses different registers for the CLZ result and
comparison value than the Cortex-M4 sequence. Instruction placement and
subsequent offsets therefore differ.

The raw results identify three vulnerable offsets on M3 and two on M4.

### retry_counter — hardened GCC, O2 and O3

The generated sequences use different registers for intermediate Boolean
values. The raw results identify an additional vulnerable conditional-move
offset on M3 that is not identified as vulnerable on M4.

The resulting counts are two vulnerable offsets on M3 and one on M4.

### retry_counter — hardened GCC, Os

The generated code differs in conditional-instruction grouping and subsequent
instruction offsets. Both cores have two vulnerable offsets, but their total
instruction-point counts differ.

### lockout_check — hardened GCC, Os

The disassembly shows differences in conditional-instruction grouping and
instruction placement. Both cores have three vulnerable offsets, while the
total instruction-point counts differ.

### pin_4digit_loop — GCC, O2

The first two instructions are reordered between the targets. The raw results
identify an additional vulnerable offset on M4, producing counts of six on
M3 and seven on M4.

### range_check — hardened GCC, O2 and O3

The generated sequences differ in instruction ordering and conditional
instruction grouping. Both cores have two vulnerable offsets, but the total
instruction-point counts differ.

## 6. Interpretation

The results show that compiling the same security-check source for different
Cortex-M targets can produce different instruction sequences and layouts.
Differences in register allocation, instruction ordering, and conditional
instruction formation can change which instruction offsets are identified
as vulnerable by the simulator.

The findings do not support a general claim that Cortex-M3 is more secure
than Cortex-M4, or vice versa. Most paired configurations produced identical
summary results, and the observed differences depend on the function,
compiler, and optimization level.

The appropriate interpretation is that target-specific code generation can
affect the simulated instruction-skip vulnerability profile of compiled
security checks.

The differences are caused by GCC's per-core default tuning. Building each
core's source with the CPU of one core and the tuning (-mtune) of the other
reproduced the other core's build in 250 of 250 GCC and hardened-GCC cases
(tune_all.sh, tune_all_result.txt). No Clang build differs between the cores.

## 7. Limitations

- The experiment uses software simulation rather than physical fault
  injection on hardware.
- Simulator results depend on the fidelity and configuration of the
  emulation environment.
- A simulated successful bypass is not, by itself, proof of an exploitable
  vulnerability on a physical device.
- The results apply to the tested functions, compiler versions, flags,
  optimization levels, and target configurations. They should not be
  generalized to all Cortex-M software or devices.

## 8. Reproducibility artifacts

The associated repository artifacts include the simulator, validation
scripts, raw and summary datasets, core-comparison outputs, assembly diffs,
and instruction-offset validation reports.

The validation files should be retained alongside the analysis scripts so
that the comparison can be independently reproduced.
