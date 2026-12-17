#!/usr/bin/env python3
"""
patterns.py - RQ2: which kinds of instructions are the vulnerable skip points?
Reads results_m3.csv (made with --csv) and classifies every vulnerable instruction.
Writes analysis_m3/rq2_patterns.csv and analysis_m3/rq2_examples.csv
"""
import os, re
import pandas as pd

os.makedirs("analysis_m3", exist_ok=True)
r = pd.read_csv("results_m3.csv")
g = r[r.outcome == "granted"]
# one row per vulnerable instruction (not per input)
v = g.drop_duplicates(["function", "compiler", "core", "level", "offset"]).copy()


def classify(text):
    in_it = text.startswith("[")
    t = re.sub(r"^\[\w+\]\s*", "", text)
    t = t.replace(" (condition false)", "")
    mn = t.split()[0]
    ops = t[len(mn):].strip()
    base = mn.split(".")[0]
    if re.fullmatch(r"b(eq|ne|hs|cs|lo|cc|mi|pl|vs|vc|hi|ls|ge|lt|gt|le)|cbz|cbnz", base):
        return "conditional branch"
    if re.fullmatch(r"it[te]{0,3}", base):
        return "IT instruction"
    if base in ("cmp", "cmn", "tst", "teq"):
        return "compare"
    if base == "bx" or base == "b":
        return "branch / return"
    if base in ("ldr", "ldrb", "ldrh", "str", "strb", "strh", "push", "pop", "ldm", "stm"):
        return "load / store / stack"
    if in_it:
        return "conditional instruction (in IT)"
    if base in ("mov", "movs", "mvn", "mvns", "movw", "movt"):
        return "move to register (r0)" if ops.startswith("r0") else "move to other register"
    return "arithmetic / logic"


v["pattern"] = v.instruction.map(classify)
tab = v.pivot_table(index="pattern", columns="compiler", values="offset", aggfunc="count", fill_value=0)
tab["total"] = tab.sum(axis=1)
tab = tab.sort_values("total", ascending=False)
print(f"{len(v)} vulnerable instructions found across {v.groupby(['function','compiler','level']).ngroups} builds\n")
print(tab.to_string())
tab.to_csv("analysis_m3/rq2_patterns.csv")

ex = v.groupby("pattern").head(3)[["pattern", "function", "compiler", "level", "offset", "instruction"]]
ex.to_csv("analysis_m3/rq2_examples.csv", index=False)
print("\nSaved analysis_m3/rq2_patterns.csv and analysis_m3/rq2_examples.csv (3 examples per pattern)")
