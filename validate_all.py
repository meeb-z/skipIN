
#!/usr/bin/env python3
import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"

ORIGINAL_FILES = {
    "cortex-m3": ROOT / "summary_m3_fixed.csv",
    "cortex-m4": ROOT / "summary.csv",
}

SIMULATOR = ROOT / "skipsim.py"
OUTPUT = ROOT / "validation_all.csv"


def load_summary(path):
    results = {}

    with open(path, newline="") as f:
        for row in csv.reader(f):
            if not row or len(row) < 7:
                continue

            func, compiler, core, level = row[:4]

            key = (func, compiler, core, level)
            results[key] = {
                "vulnerable": row[4],
                "total": row[5],
                "percentage": row[6],
            }

    return results


def main():
    original = {}

    for core, path in ORIGINAL_FILES.items():
        if not path.exists():
            sys.exit(f"Missing original summary: {path}")

        original.update(load_summary(path))

    objects = sorted(BUILD.glob("*.o"))

    if not objects:
        sys.exit("No object files found in build/")

    rows = []
    checked = 0
    matched = 0
    mismatched = 0
    errors = 0

    print(f"Found {len(objects)} object files.")
    print("Running updated simulator against original summaries...\n")

    for index, obj in enumerate(objects, 1):
        result = subprocess.run(
            [sys.executable, str(SIMULATOR), str(obj), "--summary"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )

        output = result.stdout.strip().splitlines()
        fields = output[-1].split(",") if output else []

        if result.returncode != 0 or len(fields) != 7:
            errors += 1
            rows.append([
                obj.name, "", "", "", "", "", "",
                "ERROR", result.stderr.strip() or result.stdout.strip()
            ])
            print(f"[{index}/{len(objects)}] ERROR: {obj.name}")
            continue

        func, compiler, core, level, new_v, new_t, new_pct = fields
        key = (func, compiler, core, level)

        if key not in original:
            errors += 1
            rows.append([
                obj.name, "", "", "", new_v, new_t, new_pct,
                "NO_ORIGINAL", ""
            ])
            print(f"[{index}/{len(objects)}] NO ORIGINAL: {obj.name}")
            continue

        old = original[key]
        checked += 1

        same = (
            new_v == old["vulnerable"]
            and new_t == old["total"]
            and new_pct == old["percentage"]
        )

        status = "MATCH" if same else "MISMATCH"

        if same:
            matched += 1
        else:
            mismatched += 1

        rows.append([
            obj.name,
            old["vulnerable"],
            old["total"],
            old["percentage"],
            new_v,
            new_t,
            new_pct,
            status,
            ""
        ])

        print(
            f"[{index}/{len(objects)}] {status}: "
            f"{func}/{compiler}/{core}/{level}"
        )

    with open(OUTPUT, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "object", "old_vulnerable", "old_total", "old_percentage",
            "new_vulnerable", "new_total", "new_percentage",
            "status", "details"
        ])
        writer.writerows(rows)

    print("\n========== VALIDATION SUMMARY ==========")
    print(f"Object files found: {len(objects)}")
    print(f"Compared:           {checked}")
    print(f"Matching:           {matched}")
    print(f"Mismatching:        {mismatched}")
    print(f"Errors:             {errors}")
    print(f"Report:             {OUTPUT}")

    if mismatched or errors:
        print("\nSome results need investigation.")
    else:
        print("\nAll compared results match the original summaries.")


if __name__ == "__main__":
    main()
