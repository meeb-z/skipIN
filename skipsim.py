#!/usr/bin/env python3
"""
skipsim.py - single instruction-skip fault simulator for Cortex-M (Thumb-2) code.

For one compiled function (.o file) it:
  1. checks the function works without faults (correct inputs granted, wrong inputs denied),
  2. runs it with every WRONG input and records each instruction slot executed,
  3. re-runs it once per slot, skipping exactly that instruction,
  4. marks a skip VULNERABLE if the function returns non-zero (granted) for a wrong input.

The test inputs come from functions.json (looked up by the function name in the file name).

Usage:
  python3 skipsim.py build/pin_check_gcc_cortex-m4_O2.o
  python3 skipsim.py build/pin_check_gcc_cortex-m4_O2.o --summary        (one line only)
  python3 skipsim.py build/pin_check_gcc_cortex-m4_O2.o --inputs 1,2 3,4  (override wrong inputs)
  python3 skipsim.py build/pin_check_gcc_cortex-m4_O2.o --csv results.csv (save every run)
"""
import argparse, csv, json, os, re, subprocess, sys
from unicorn import Uc, UcError, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_SP,
                               UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_CPSR)
from unicorn.arm_const import (
    UC_CPU_ARM_CORTEX_M3,
    UC_CPU_ARM_CORTEX_M4
)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

CODE_BASE = 0x1000          # where the function is loaded
RET_ADDR  = 0x3000          # fake return address: reaching it = function returned
STACK_TOP = 0x20008000
FILL      = 0xA5A5A5A5      # value of unused registers and of the stack at start
MAX_STEPS = 2000
Z_FLAG    = 0x40000000      # bit 30 of CPSR
LAST_INFO = {"end_pc": "", "end_kind": ""}   # how the most recent run() ended (extra logging)

# used only if a function is not listed in functions.json
FALLBACK = {"args": 2, "correct": [[1234, 1234], [0, 0]],
            "wrong": [[0, 5], [5, 0], [1234, 4321], [4321, 1234], [1, 2], [2, 1]]}

md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)

# ---- IT-block support -------------------------------------------------------
# Thumb-2 uses "IT" instructions to make the next 1-4 instructions conditional.
# Unicorn runs a whole IT block as ONE step, so we handle IT blocks ourselves:
# every instruction inside the block becomes its own skippable step.
INV = {"eq": "ne", "ne": "eq", "hs": "lo", "cs": "cc", "lo": "hs", "cc": "cs", "mi": "pl",
       "pl": "mi", "vs": "vc", "vc": "vs", "hi": "ls", "ls": "hi", "ge": "lt", "lt": "ge",
       "gt": "le", "le": "gt", "al": "al"}
NO_FLAG_UPDATE_EXCEPTIONS = ("cmp", "cmn", "tst")


def cond_true(c, cpsr):
    n, z, cf, v = (cpsr >> 31) & 1, (cpsr >> 30) & 1, (cpsr >> 29) & 1, (cpsr >> 28) & 1
    return {"eq": z, "ne": not z, "hs": cf, "cs": cf, "lo": not cf, "cc": not cf, "mi": n,
            "pl": not n, "vs": v, "vc": not v, "hi": cf and not z, "ls": (not cf) or z,
            "ge": n == v, "lt": n != v, "gt": (not z) and n == v, "le": z or n != v, "al": True}[c]


def it_conditions(mnemonic, op_str):
    """'ite' + 'ne' -> ['ne', 'eq'] : condition of each instruction in the block."""
    first = op_str.strip()
    conds = [first]
    for ch in mnemonic[2:]:
        conds.append(first if ch == "t" else INV[first])
    return conds


def is_it(mnemonic):
    return mnemonic.startswith("it") and set(mnemonic[2:]) <= {"t", "e"} and len(mnemonic) <= 5


def load_text(obj):
    """Extract the raw machine code of the .text section from an object file."""
    tmp = "/tmp/skipsim_text.bin"
    subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".text", obj, tmp], check=True)
    return open(tmp, "rb").read()


def parse_name(path):
    """build/pin_check_gcchard_cortex-m4_O2.o -> (pin_check, gcchard, cortex-m4, O2)"""
    m = re.match(r"^(.*)_(gcc|gcchard|clang)_(cortex-m\d)_(O[0-3s])\.o$", os.path.basename(path))
    return m.groups() if m else (os.path.basename(path), "?", "?", "?")


def make_cpu(code, args, z, core):
    models = {
        "cortex-m3": UC_CPU_ARM_CORTEX_M3,
        "cortex-m4": UC_CPU_ARM_CORTEX_M4
    }

    if core not in models:
        raise ValueError(f"Unsupported CPU core: {core}")

    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB, cpu=models[core])
    uc.mem_map(0x1000, 0x4000)
    uc.mem_write(CODE_BASE, code)
    uc.mem_map(0x20000000, 0x10000)
    uc.mem_write(0x20000000, FILL.to_bytes(4, "little") * (0x10000 // 4))   # stack filled with pattern
    for reg in range(0, 13):                                                 # r0..r12 = pattern
        uc.reg_write(UC_ARM_REG_R0 + reg, FILL)
    for i, a in enumerate(args):                                             # arguments go in r0..r3
        uc.reg_write(UC_ARM_REG_R0 + i, a & 0xFFFFFFFF)
    uc.reg_write(UC_ARM_REG_SP, STACK_TOP)
    uc.reg_write(UC_ARM_REG_LR, RET_ADDR | 1)
    cpsr = uc.reg_read(UC_ARM_REG_CPSR) & 0x0FFFFFFF                         # clear N,Z,C,V
    uc.reg_write(UC_ARM_REG_CPSR, cpsr | (Z_FLAG if z else 0))
    return uc

def run(code, args, z, core, skip_index=None):
    """Run step by step. Returns (trace, outcome, r0).
    trace   = list of (offset, text, size), one entry per instruction slot,
              including each instruction inside an IT block
    outcome = granted / denied / crash / escaped / hang
    """
    global LAST_INFO
    LAST_INFO = {"end_pc": "", "end_kind": ""}
    uc = make_cpu(code, args, z, core)
    pc, trace, pending = CODE_BASE, [], []          # pending = conditions left in current IT block
    for _ in range(MAX_STEPS):
        if pc == RET_ADDR:
            r0 = uc.reg_read(UC_ARM_REG_R0)
            LAST_INFO = {"end_pc": "", "end_kind": "returned"}
            return trace, ("granted" if r0 != 0 else "denied"), r0
        if not (CODE_BASE <= pc < CODE_BASE + len(code)):
            LAST_INFO = {"end_pc": f"{pc - CODE_BASE:#06x}", "end_kind": "left_function"}
            return trace, "escaped", None            # ran outside the function
        ins = next(md.disasm(bytes(uc.mem_read(pc, 4)), pc))
        mn = ins.mnemonic
        cond = pending.pop(0) if pending else None   # IT-state advances for every slot, even a skipped one
        cpsr = uc.reg_read(UC_ARM_REG_CPSR)
        will_run = True if cond is None else bool(cond_true(cond, cpsr))
        label = f"{mn} {ins.op_str}".strip()
        if cond is not None:
            label = f"[{cond}] {label}" + ("" if will_run else " (condition false)")
        trace.append((pc - CODE_BASE, label, ins.size))

        if skip_index is not None and len(trace) - 1 == skip_index:
            pc += ins.size                           # FAULT: this slot does nothing
            uc.reg_write(UC_ARM_REG_PC, pc | 1)
            continue
        if cond is None and is_it(mn):               # a normal IT instruction: set up predication
            pending = it_conditions(mn, ins.op_str)
            pc += ins.size
            uc.reg_write(UC_ARM_REG_PC, pc | 1)
            continue
        if not will_run:                             # condition false: behaves like a NOP
            pc += ins.size
            uc.reg_write(UC_ARM_REG_PC, pc | 1)
            continue
        old_flags = cpsr & 0xF0000000
        try:
            uc.emu_start(pc | 1, 0, count=1)
        except UcError as e:
            LAST_INFO = {"end_pc": f"{pc - CODE_BASE:#06x}",
                         "end_kind": "trap_udf" if mn == "udf" else f"other_fault:{e}"}
            return trace, "crash", None
        # 16-bit ALU instructions set flags outside an IT block but NOT inside one
        if cond is not None and ins.size == 2 and mn.endswith("s") and mn not in NO_FLAG_UPDATE_EXCEPTIONS:
            uc.reg_write(UC_ARM_REG_CPSR, (uc.reg_read(UC_ARM_REG_CPSR) & 0x0FFFFFFF) | old_flags)
        pc = uc.reg_read(UC_ARM_REG_PC) & ~1
    return trace, "hang", None

def baseline_check(code, args, z, core):
    """Self-test: stepping must give the same r0 as a normal full-speed run."""
    _, outcome, r0 = run(code, args, z, core)
    uc = make_cpu(code, args, z, core)
    try:
        uc.emu_start(CODE_BASE | 1, RET_ADDR, count=MAX_STEPS)
        fast = uc.reg_read(UC_ARM_REG_R0)
    except UcError:
        fast = None
    return r0 == fast, r0, fast


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("obj", help="object file, e.g. build/pin_check_gcc_cortex-m4_O0.o")
    ap.add_argument("--meta", default="functions.json", help="test inputs file (default functions.json)")
    ap.add_argument("--inputs", nargs="*", help="override wrong inputs, e.g. 1,2 3,4 (args separated by commas)")
    ap.add_argument("--csv", help="append raw results to this CSV file")
    ap.add_argument("--summary", action="store_true", help="print one summary line only")
    args = ap.parse_args()

    func, comp, core, lvl = parse_name(args.obj)
    meta = json.load(open(args.meta)) if os.path.exists(args.meta) else {}
    spec = meta.get(func, FALLBACK)
    wrong = [tuple(x) for x in spec["wrong"]]
    if args.inputs:
        wrong = [tuple(int(v) for v in s.split(",")) for s in args.inputs]
    correct = [tuple(x) for x in spec["correct"]]
    code = load_text(args.obj)
    name = os.path.basename(args.obj)
    say = (lambda *a, **k: None) if args.summary else print
    say(f"File: {name}   ({len(code)} bytes of code)   function={func} compiler={comp} core={core} level={lvl}")

    # 1. Sanity checks
    problems = []
    for a in correct:
        for z in (0, 1):
            _, outcome, _ = run(code, a, z, core)
            if outcome != "granted":
                problems.append(f"SANITY FAIL: correct input {a} Z={z} gave {outcome}")
    for a in wrong:
        for z in (0, 1):
            _, outcome, _ = run(code, a, z, core)
            if outcome != "denied":
                problems.append(f"SANITY FAIL: wrong input {a} Z={z} gave {outcome} without any fault")
            same, x, y = baseline_check(code, a, z, core)
            if not same:
                problems.append(f"STEPPING MISMATCH {a} Z={z}: stepped r0={x}, full run r0={y}")
    if problems:
        if args.summary:
            print(f"{func},{comp},{core},{lvl},SANITY_FAIL,,")
        else:
            print("\n".join(problems[:6]))
            print("Fix the sanity problems before trusting the results.")
        sys.exit(1)
    say("Sanity checks passed (correct inputs granted, wrong inputs denied, stepping == full run).\n")

    # 2. Skip every instruction slot, for every wrong input and both Z flags
    rows, per_addr = [], {}
    for a in wrong:
        for z in (0, 1):
            trace, _, _ = run(code, a, z, core)
            for i, (off, text, size) in enumerate(trace):
                _, outcome, r0 = run(code, a, z, core,  skip_index=i)
                rows.append([func, comp, core, lvl, off, text, " ".join(str(v) for v in a), z, outcome, r0,
                             LAST_INFO["end_pc"], LAST_INFO["end_kind"]])
                d = per_addr.setdefault(off, {"text": text, "granted": [], "total": 0})
                d["total"] += 1
                if outcome == "granted":
                    d["granted"].append((a, z))

    # 3. Report
    n_vuln = sum(1 for d in per_addr.values() if d["granted"])
    n_total = len(per_addr)
    say(f"{'addr':>6}  {'instruction':<34} {'granted/runs':>12}  vulnerable?")
    for off in sorted(per_addr):
        d = per_addr[off]
        g = len(d["granted"])
        say(f"{off:#06x}  {d['text']:<34} {g:>5}/{d['total']:<6}  {'YES' if g else 'no'}")
    say(f"\nVulnerable skip points: {n_vuln} of {n_total} instructions ({100*n_vuln/n_total:.0f}%)")
    say("Vulnerable = granted for at least one wrong input / Z-flag start value.")
    if args.summary:
        print(f"{func},{comp},{core},{lvl},{n_vuln},{n_total},{100*n_vuln/n_total:.0f}")

    if args.csv:
        new = not os.path.exists(args.csv)
        with open(args.csv, "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["function", "compiler", "core", "level", "offset", "instruction",
                            "inputs", "z_start", "outcome", "r0", "end_pc", "end_kind"])
            w.writerows(rows)
        say(f"Raw results appended to {args.csv}")


if __name__ == "__main__":
    main()
