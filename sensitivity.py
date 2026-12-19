#!/usr/bin/env python3
"""
sensitivity.py - how much do the SkipIN results depend on the simulator's fixed choices?
Run from the repo root (where skipsim.py, functions.json, objects/ and summary.csv are).
Variants (Cortex-M4, 375 objects):
  base      : register/stack fill 0xA5A5A5A5, Z start 0 and 1   (must reproduce summary.csv)
  fill0     : fill 0x00000000
  fillFF    : fill 0xFFFFFFFF
  z0only    : only runs that start with Z=0   (from the base runs)
  z1only    : only runs that start with Z=1   (from the base runs)
Outputs: sensitivity_builds.csv, sensitivity_summary.csv, sensitivity_report.txt
Usage:   python3 sensitivity.py            (full run)
         python3 sensitivity.py --quick    (10 objects, to test)
"""
import glob, json, os, subprocess, sys, tempfile, csv
from multiprocessing import Pool
import pandas as pd
import skipsim as S

FILLS = {"A5A5A5A5": 0xA5A5A5A5, "00000000": 0x0, "FFFFFFFF": 0xFFFFFFFF}
META = json.load(open("functions.json"))


def text_of(obj):
    fd, tmp = tempfile.mkstemp(suffix=".bin"); os.close(fd)
    subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".text", obj, tmp], check=True)
    code = open(tmp, "rb").read(); os.remove(tmp)
    return code


def work(task):
    obj, fill = task
    S.FILL = FILLS[fill]
    func, comp, core, lvl = S.parse_name(obj)
    code = text_of(obj)
    wrong = [tuple(x) for x in META[func]["wrong"]]
    rec = {0: [set(), set()], 1: [set(), set()]}          # z -> [executed offsets, granted offsets]
    for a in wrong:
        for z in (0, 1):
            trace, _, _ = S.run(code, a, z, core)
            for i, (off, _t, _s) in enumerate(trace):
                _, out, _r0 = S.run(code, a, z, core, skip_index=i)
                rec[z][0].add(off)
                if out == "granted":
                    rec[z][1].add(off)
    return (func, comp, core, lvl, fill, {z: (sorted(v[0]), sorted(v[1])) for z, v in rec.items()})


def main():
    objs = sorted(glob.glob("objects/*_cortex-m4_*.o"))
    if "--quick" in sys.argv:
        objs = objs[:10]
    tasks = [(o, f) for o in objs for f in FILLS]
    print(f"{len(objs)} objects x {len(FILLS)} fills = {len(tasks)} runs, {os.cpu_count()} processes", flush=True)
    rows = []
    with Pool(os.cpu_count()) as p:
        for n, r in enumerate(p.imap_unordered(work, tasks, chunksize=1), 1):
            rows.append(r)
            if n % 25 == 0:
                print(f"  {n}/{len(tasks)}", flush=True)
    data = {}
    for func, comp, core, lvl, fill, rec in rows:
        data[(func, comp, lvl, fill)] = rec
    out = []
    def add(variant, fill, zs):
        for (func, comp, lvl, f), rec in data.items():
            if f != fill:
                continue
            ex = set().union(*[rec[z][0] for z in zs]); gr = set().union(*[rec[z][1] for z in zs])
            out.append(dict(variant=variant, function=func, compiler=comp, level=lvl,
                            vulnerable=len(gr), total=len(ex), offsets=" ".join(map(str, sorted(gr)))))
    add("base", "A5A5A5A5", (0, 1)); add("fill0", "00000000", (0, 1)); add("fillFF", "FFFFFFFF", (0, 1))
    add("z0only", "A5A5A5A5", (0,)); add("z1only", "A5A5A5A5", (1,))
    d = pd.DataFrame(out); d["pct"] = 100 * d.vulnerable / d.total
    d.to_csv("sensitivity_builds.csv", index=False)
    key = ["function", "compiler", "level"]
    base = d[d.variant == "base"].set_index(key)
    lines = []
    ref = pd.read_csv("summary.csv"); ref = ref[ref.core == "cortex-m4"].set_index(key)
    j = base.join(ref, rsuffix="_ref", how="inner")
    lines.append(f"Reproduction check vs summary.csv: {len(j)} builds compared, "
                 f"{int(((j.vulnerable != j.vulnerable_ref) | (j.total != j.total_ref)).sum())} differ (expected 0 on a full run)")
    summ = []
    for v in ["base", "fill0", "fillFF", "z0only", "z1only"]:
        x = d[d.variant == v].set_index(key)
        row = dict(variant=v, builds=len(x), vulnerable_total=int(x.vulnerable.sum()))
        for c in ["gcc", "gcchard", "clang"]:
            row[c] = int(x[x.index.get_level_values("compiler") == c].vulnerable.sum())
        row["mean_pct"] = round(x.pct.mean(), 2)
        b = base.reindex(x.index)
        row["builds_with_different_offset_set"] = int((x.offsets != b.offsets).sum())
        row["builds_with_different_count"] = int((x.vulnerable != b.vulnerable).sum())
        row["builds_with_different_total"] = int((x.total != b.total).sum())
        summ.append(row)
    s = pd.DataFrame(summ); s.to_csv("sensitivity_summary.csv", index=False)
    lines.append(s.to_string(index=False))
    # does the GCC-vs-hardened conclusion survive?
    for v in ["base", "fill0", "fillFF", "z0only", "z1only"]:
        x = d[d.variant == v]
        g = x[x.compiler == "gcc"].vulnerable.sum(); h = x[x.compiler == "gcchard"].vulnerable.sum()
        lines.append(f"{v}: GCC {g} -> hardened {h} ({100*(h-g)/g:+.1f}%)")
    open("sensitivity_report.txt", "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
