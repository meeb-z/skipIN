#!/usr/bin/env python3
"""
analyze.py - turns summary_m3.csv and results.csv into the tables for the paper.

Run after the sweep:   python3 analyze.py
Writes CSV tables and one chart into the folder  analysis_m3/
"""
import os, re
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

os.makedirs("analysis_m3", exist_ok=True)
LEVELS = ["O0", "O1", "O2", "O3", "Os"]
GROUPS = {
    "A comparison":   ["pin_check", "pin_4digit_loop", "password_early_exit", "compare_constant_time", "range_check"],
    "B flags":        ["auth_flag", "debug_allowed", "lock_state_ready", "admin_mode"],
    "C verification": ["boot_verify_ok", "verify_error_code", "signature_status", "two_stage_verify"],
    "D counters":     ["retry_counter", "loop_count_check", "lockout_check", "countdown_done"],
    "E multi-cond":   ["two_factor", "three_cond_and", "or_check", "short_circuit"],
    "F hand-hardened": ["double_check", "inverted_compare", "magic_success", "complement_check"],
}
group_of = {f: g for g, fs in GROUPS.items() for f in fs}


def show(title, df):
    print(f"\n=== {title}")
    print(df.to_string())


s = pd.read_csv("summary_m3_fixed.csv")
s = s[s.vulnerable != "SANITY_FAIL"].copy()
s["vulnerable"] = s.vulnerable.astype(int)
s["total"] = s.total.astype(int)
s["percent"] = 100 * s.vulnerable / s.total
s["group"] = s.function.map(group_of)
print(f"{len(s)} builds, {s.function.nunique()} functions")

# RQ1: compiler x optimization level (mean % of instruction slots that are vulnerable)
t1 = s.pivot_table(index="compiler", columns="level", values="percent", aggfunc="mean")[LEVELS].round(1)
show("RQ1: mean vulnerable % by compiler and level", t1)
t1.to_csv("analysis_m3/rq1_compiler_level.csv")

# vulnerable skip POINTS (absolute count) as well, since % depends on code size
t1b = s.pivot_table(index="compiler", columns="level", values="vulnerable", aggfunc="mean")[LEVELS].round(2)
show("RQ1: mean number of vulnerable skip points by compiler and level", t1b)
t1b.to_csv("analysis_m3/rq1_points.csv")

# by function group
t2 = s.pivot_table(index="group", columns="compiler", values="percent", aggfunc="mean").round(1)
show("Mean vulnerable % by function group and compiler", t2)
t2.to_csv("analysis_m3/by_group.csv")

# RQ3 (flags): GCC plain vs GCC hardened, per function and level
p = s.pivot_table(index=["function", "level"], columns="compiler", values="vulnerable")
p["points_saved"] = p["gcc"] - p["gcchard"]
print("\n=== RQ3: GCC plain vs hardened (vulnerable skip points, summed over 25 functions)")
agg = p.groupby("level")[["gcc", "gcchard"]].sum().loc[LEVELS]
agg["change"] = agg["gcchard"] - agg["gcc"]
print(agg.to_string())
agg.to_csv("analysis_m3/rq3_flags.csv")
worse = p[p["gcchard"] >= p["gcc"]].reset_index()[["function", "level", "gcc", "gcchard"]]
print(f"\nBuilds where hardening did NOT reduce vulnerable points: {len(worse)} of {len(p)}")
print(worse.head(15).to_string(index=False))
worse.to_csv("analysis_m3/rq3_not_improved.csv", index=False)

# RQ3 (source-level hardening): group F vs the plain pin_check, per compiler
f = s[s.function.isin(GROUPS["F hand-hardened"] + ["pin_check"]) & (s.compiler != "gcchard")]
t3 = f.pivot_table(index="function", columns=["compiler", "level"], values="vulnerable")
show("RQ3: hand-hardened functions vs pin_check (vulnerable points)", t3)
t3.to_csv("analysis_m3/rq3_hand_hardened.csv")

# chart
fig, ax = plt.subplots(figsize=(7, 4))
for comp in ["gcc", "gcchard", "clang"]:
    ax.plot(LEVELS, t1.loc[comp], marker="o", label=comp)
ax.set_xlabel("optimization level"); ax.set_ylabel("mean vulnerable skip slots (%)")
ax.set_title("Single-skip vulnerability by compiler and level (Cortex-M3)")
ax.legend(); ax.grid(alpha=.3); fig.tight_layout(); fig.savefig("analysis_m3/rq1_chart.png", dpi=150)
print("\nSaved tables and analysis_m3/rq1_chart.png in analysis_m3/")
