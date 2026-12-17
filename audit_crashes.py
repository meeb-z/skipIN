#!/usr/bin/env python3
"""
Replay historical crash rows without modifying the original result CSVs.

Run from the skipIN repository root:
    python3 audit_crashes.py

Requires the existing build/ object files and skipsim.py.
Creates audit_final/ with replay-corrected result copies, regenerated summaries,
analysis scripts, and per-row audit reports. Original files remain untouched.
"""
import csv
import os
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd
import skipsim

ROOT = Path.cwd()
OUT = ROOT / "audit_final"
BUILD = ROOT / "build"
FILES = [
    ("results.csv", "results.csv", "cortex-m4"),
    ("results_m3.csv", "results_m3.csv", "cortex-m3"),
]
REQUIRED = {
    "function", "compiler", "core", "level", "offset",
    "instruction", "inputs", "z_start", "outcome", "r0"
}

def parse_offset(value):
    return int(str(value), 0)

def parse_inputs(value):
    vals = tuple(int(x) for x in str(value).split())
    return vals

def obj_path(row):
    name = f"{row['function']}_{row['compiler']}_{row['core']}_{row['level']}.o"
    return BUILD / name

def audit_one(source_name, output_name, expected_core):
    source = ROOT / source_name
    if not source.exists():
        raise FileNotFoundError(source)
    with source.open(newline="") as f:
        reader = csv.DictReader(f)
        if not REQUIRED.issubset(set(reader.fieldnames or [])):
            raise ValueError(f"{source_name}: unexpected CSV columns {reader.fieldnames}")
        rows = list(reader)

    for row in rows:
        if row["core"] != expected_core:
            raise ValueError(f"{source_name}: unexpected core value {row['core']}")

    # Group all rows by execution context and offset. Including non-crash rows
    # lets us map repeated visits to the same instruction address unambiguously.
    groups = defaultdict(list)
    for idx, row in enumerate(rows):
        key = (
            row["function"], row["compiler"], row["core"], row["level"],
            row["inputs"], row["z_start"], row["offset"]
        )
        groups[key].append((idx, row))

    code_cache = {}
    trace_cache = {}
    audit_log = []
    unresolved = 0
    changed = 0

    for key, members in groups.items():
        crash_members = [(idx, row) for idx, row in members if row["outcome"] == "crash"]
        if not crash_members:
            continue

        first = members[0][1]
        obj = obj_path(first)
        if not obj.exists():
            unresolved += len(crash_members)
            for idx, row in crash_members:
                audit_log.append({
                    "source_row": idx + 2, "function": row["function"],
                    "compiler": row["compiler"], "core": row["core"],
                    "level": row["level"], "offset": row["offset"],
                    "inputs": row["inputs"], "z_start": row["z_start"],
                    "old_outcome": row["outcome"], "new_outcome": "UNRESOLVED",
                    "new_r0": "", "reason": f"missing object: {obj}"
                })
            continue

        obj_key = str(obj)
        if obj_key not in code_cache:
            code_cache[obj_key] = skipsim.load_text(str(obj))
        code = code_cache[obj_key]

        context_key = (
            obj_key, first["inputs"], first["z_start"]
        )
        if context_key not in trace_cache:
            args = parse_inputs(first["inputs"])
            z = int(first["z_start"])
            trace, baseline_outcome, baseline_r0 = skipsim.run(
                code, args, z, first["core"]
            )
            trace_cache[context_key] = (trace, baseline_outcome, baseline_r0)
        trace, baseline_outcome, baseline_r0 = trace_cache[context_key]

        off = parse_offset(first["offset"])
        candidate_indices = [i for i, item in enumerate(trace) if item[0] == off]

        # Every recorded row for this context/offset should correspond to one
        # visit in the baseline trace. Refuse to guess if this is not true.
        if len(candidate_indices) != len(members):
            unresolved += len(crash_members)
            reason = (
                f"trace/CSV occurrence mismatch: {len(candidate_indices)} "
                f"trace visits vs {len(members)} CSV rows; baseline={baseline_outcome}"
            )
            for idx, row in crash_members:
                audit_log.append({
                    "source_row": idx + 2, "function": row["function"],
                    "compiler": row["compiler"], "core": row["core"],
                    "level": row["level"], "offset": row["offset"],
                    "inputs": row["inputs"], "z_start": row["z_start"],
                    "old_outcome": row["outcome"], "new_outcome": "UNRESOLVED",
                    "new_r0": "", "reason": reason
                })
            continue

        for (idx, row), skip_index in zip(members, candidate_indices):
            if row["outcome"] != "crash":
                continue
            trace_off, trace_text, trace_size = trace[skip_index]
            if str(trace_text) != str(row["instruction"]):
                unresolved += 1
                audit_log.append({
                    "source_row": idx + 2, "function": row["function"],
                    "compiler": row["compiler"], "core": row["core"],
                    "level": row["level"], "offset": row["offset"],
                    "inputs": row["inputs"], "z_start": row["z_start"],
                    "old_outcome": row["outcome"], "new_outcome": "UNRESOLVED",
                    "new_r0": "", "reason": f"instruction mismatch: current={trace_text!r}"
                })
                continue

            args = parse_inputs(row["inputs"])
            z = int(row["z_start"])
            _, new_outcome, new_r0 = skipsim.run(
                code, args, z, row["core"], skip_index=skip_index
            )
            rows[idx]["outcome"] = new_outcome
            rows[idx]["r0"] = "" if new_r0 is None else str(new_r0)
            if new_outcome != "crash":
                changed += 1
            audit_log.append({
                "source_row": idx + 2, "function": row["function"],
                "compiler": row["compiler"], "core": row["core"],
                "level": row["level"], "offset": row["offset"],
                "inputs": row["inputs"], "z_start": row["z_start"],
                "old_outcome": "crash", "new_outcome": new_outcome,
                "new_r0": "" if new_r0 is None else new_r0,
                "reason": "replayed at matching instruction offset and trace occurrence"
            })

    OUT.mkdir(exist_ok=True)
    output_path = OUT / output_name
    with output_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    report_path = OUT / output_name.replace(".csv", "_crash_audit.csv")
    with report_path.open("w", newline="") as f:
        fields = [
            "source_row", "function", "compiler", "core", "level", "offset",
            "inputs", "z_start", "old_outcome", "new_outcome", "new_r0", "reason"
        ]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(audit_log)

    counts = Counter(row["outcome"] for row in rows)
    print(f"\n{source_name}: {len(rows)} rows")
    print("Final outcomes:", dict(counts))
    print(f"Crash rows replayed: {len(audit_log)}; changed from crash: {changed}; unresolved: {unresolved}")
    print(f"Corrected copy: {output_path}")
    print(f"Audit report:   {report_path}")
    return output_path, unresolved

def make_summary(results_path, summary_path, expected_core):
    df = pd.read_csv(results_path)
    df = df[df["core"] == expected_core].copy()
    grouped = df.groupby(["function", "compiler", "core", "level"], sort=True)
    records = []
    for (function, compiler, core, level), part in grouped:
        by_offset = part.groupby("offset")["outcome"].apply(lambda x: (x == "granted").any())
        total = int(by_offset.size)
        vulnerable = int(by_offset.sum())
        records.append({
            "function": function, "compiler": compiler, "core": core,
            "level": level, "vulnerable": vulnerable, "total": total,
            "percentage": round(100 * vulnerable / total, 2) if total else 0.0
        })
    out = pd.DataFrame(records)
    out.to_csv(summary_path, index=False)
    print(f"Wrote {summary_path}: {len(out)} configurations")

def main():
    if not (ROOT / "skipsim.py").exists():
        raise SystemExit("Run this script from the skipIN repository root (where skipsim.py is located).")
    if not BUILD.exists():
        raise SystemExit("build/ is missing. Build the object files before running the audit.")
    if OUT.exists():
        raise SystemExit("audit_final/ already exists. Rename it or move it before rerunning; nothing was overwritten.")

    results = {}
    total_unresolved = 0
    for src, dest, core in FILES:
        path, unresolved = audit_one(src, dest, core)
        results[core] = path
        total_unresolved += unresolved

    make_summary(results["cortex-m4"], OUT / "summary.csv", "cortex-m4")
    make_summary(results["cortex-m3"], OUT / "summary_m3_fixed.csv", "cortex-m3")

    # Copy analysis scripts so they operate only on the audited copies.
    for name in ["analyze.py", "analyze_m3.py", "patterns.py", "patterns_m3.py", "compare_cores.py"]:
        src = ROOT / name
        if src.exists():
            shutil.copy2(src, OUT / name)

    print("\nAudit preparation complete.")
    print("Next, run the analysis commands from inside audit_final/.")
    if total_unresolved:
        print(f"WARNING: {total_unresolved} rows remain unresolved. Do not use final statistics until resolved.")
        return 2
    print("No unresolved crash rows. Review audit reports before accepting the corrected datasets.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
