
import pandas as pd
from pathlib import Path

# The nine configurations identified by the M3/M4 comparison.
configs = [
    ("debug_allowed", "gcchard", "O2"),
    ("debug_allowed", "gcchard", "O3"),
    ("lockout_check", "gcchard", "Os"),
    ("pin_4digit_loop", "gcc", "O2"),
    ("range_check", "gcchard", "O2"),
    ("range_check", "gcchard", "O3"),
    ("retry_counter", "gcchard", "O2"),
    ("retry_counter", "gcchard", "O3"),
    ("retry_counter", "gcchard", "Os"),
]

cores = {
    "cortex-m3": {
        "raw": "results_m3.csv",
        "summary": "summary_m3_fixed.csv",
    },
    "cortex-m4": {
        "raw": "results.csv",
        "summary": "summary.csv",
    },
}

report_rows = []
validation_rows = []

for core, files in cores.items():
    raw = pd.read_csv(files["raw"])
    summary = pd.read_csv(files["summary"])

    raw["outcome"] = raw["outcome"].astype(str).str.lower()
    raw["offset"] = pd.to_numeric(raw["offset"])

    for function, compiler, level in configs:
        selected = raw[
            (raw["function"] == function)
            & (raw["compiler"] == compiler)
            & (raw["core"] == core)
            & (raw["level"] == level)
        ].copy()

        summary_row = summary[
            (summary["function"] == function)
            & (summary["compiler"] == compiler)
            & (summary["core"] == core)
            & (summary["level"] == level)
        ]

        if selected.empty or summary_row.empty:
            print(f"WARNING: Missing data: {function}, {compiler}, {core}, {level}")
            continue

        expected_vulnerable = int(summary_row.iloc[0]["vulnerable"])
        expected_total = int(summary_row.iloc[0]["total"])

        vulnerable_offsets = []

        for offset, group in selected.groupby("offset"):
            granted = group[group["outcome"] == "granted"]
            denied = group[group["outcome"] == "denied"]

            # An offset is vulnerable if at least one test was granted.
            is_vulnerable = not granted.empty

            if is_vulnerable:
                vulnerable_offsets.append(int(offset))

                instructions = sorted(
                    group["instruction"].dropna().astype(str).unique()
                )

                input_values = sorted(
                    granted["inputs"].dropna().astype(str).unique()
                )

                report_rows.append({
                    "function": function,
                    "compiler": compiler,
                    "core": core,
                    "level": level,
                    "offset": int(offset),
                    "instruction": " | ".join(instructions),
                    "granted_tests": len(granted),
                    "denied_tests": len(denied),
                    "successful_inputs": " ; ".join(input_values),
                })

        raw_vulnerable = len(vulnerable_offsets)
        raw_total = selected["offset"].nunique()

        validation_rows.append({
            "function": function,
            "compiler": compiler,
            "core": core,
            "level": level,
            "raw_vulnerable_offsets": raw_vulnerable,
            "summary_vulnerable_offsets": expected_vulnerable,
            "raw_total_offsets": raw_total,
            "summary_total_offsets": expected_total,
            "vulnerable_match": raw_vulnerable == expected_vulnerable,
            "total_match": raw_total == expected_total,
            "vulnerable_offsets": ";".join(map(str, sorted(vulnerable_offsets))),
        })

# Save detailed vulnerable-offset report.
report_columns = [
    "function", "compiler", "core", "level",
    "offset", "instruction", "granted_tests",
    "denied_tests", "successful_inputs"
]

report = pd.DataFrame(report_rows, columns=report_columns)
report.to_csv("assembly_diffs/vulnerability_offset_report.csv", index=False)

# Save independent comparison against existing summaries.
validation = pd.DataFrame(validation_rows)
validation.to_csv(
    "assembly_diffs/vulnerability_offset_validation.csv",
    index=False
)

print("\n===== VULNERABLE OFFSET REPORT =====")
print(f"Vulnerable instruction offsets recorded: {len(report)}")
print("File: assembly_diffs/vulnerability_offset_report.csv")

print("\n===== VALIDATION AGAINST ORIGINAL SUMMARIES =====")
print(validation.to_string(index=False))

print("\n===== VALIDATION TOTALS =====")
print(f"Configurations checked: {len(validation)}")
print(f"Vulnerable-count matches: {validation['vulnerable_match'].sum()}")
print(f"Total-count matches: {validation['total_match'].sum()}")

if validation["vulnerable_match"].all() and validation["total_match"].all():
    print("\nSUCCESS: All raw offset counts match the original summaries.")
else:
    print("\nWARNING: Some raw offset counts do not match the summaries.")
    print("Investigate these configurations before using the report.")
