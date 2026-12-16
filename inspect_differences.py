
import csv
import subprocess
from pathlib import Path
from difflib import unified_diff

BUILD = Path("build")
OUT = Path("assembly_diffs")
OUT.mkdir(exist_ok=True)

with open("core_comparison_by_function.csv", newline="") as f:
    rows = list(csv.DictReader(f))

different = [
    r for r in rows
    if (
        r["vulnerable_cortex-m3"] != r["vulnerable_cortex-m4"]
        or r["total_cortex-m3"] != r["total_cortex-m4"]
    )
]

for r in different:
    func = r["function"]
    compiler = r["compiler"]
    level = r["level"]

    results = {}

    for core in ("cortex-m3", "cortex-m4"):
        obj = BUILD / f"{func}_{compiler}_{core}_{level}.o"

        if not obj.exists():
            results[core] = [f"MISSING: {obj}"]
            continue

        result = subprocess.run(
            ["arm-none-eabi-objdump", "-d", str(obj)],
            capture_output=True,
            text=True,
            check=True
        )
        results[core] = result.stdout.splitlines()

    diff = list(unified_diff(
        results["cortex-m3"],
        results["cortex-m4"],
        fromfile="Cortex-M3",
        tofile="Cortex-M4",
        lineterm=""
    ))

    filename = OUT / f"{func}_{compiler}_{level}.diff"
    filename.write_text(
        "\n".join(diff) if diff else "No disassembly differences found.\n"
    )

    print(
        f"{func:20} {compiler:8} {level:3} "
        f"M3={r['vulnerable_cortex-m3']}/{r['total_cortex-m3']} "
        f"M4={r['vulnerable_cortex-m4']}/{r['total_cortex-m4']} "
        f"diff_lines={len(diff)}"
    )

print(f"\nSaved {len(different)} assembly comparisons in {OUT}/")
