#!/usr/bin/env python3

import argparse
import json
import os
import sys

import skipsim

from unicorn import UcError
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R0


def validate(code, args, z, core):
    # Existing instruction-stepped execution
    _, outcome, stepped_r0 = skipsim.run(code, args, z, core)

    # Independent full-speed execution
    uc = skipsim.make_cpu(code, args, z, core)
    returned = False
    fast_r0 = None

    try:
        uc.emu_start(
            skipsim.CODE_BASE | 1,
            skipsim.RET_ADDR,
            count=skipsim.MAX_STEPS
        )

        pc = uc.reg_read(UC_ARM_REG_PC) & ~1
        returned = (pc == skipsim.RET_ADDR)

        if returned:
            fast_r0 = uc.reg_read(UC_ARM_REG_R0)

    except UcError:
        returned = False

    passed = (
        outcome in ("granted", "denied")
        and returned
        and stepped_r0 == fast_r0
    )

    return passed, outcome, stepped_r0, returned, fast_r0


def main():
    parser = argparse.ArgumentParser(
        description="Independent full-speed baseline validation"
    )
    parser.add_argument("obj", help="Compiled object file")
    parser.add_argument(
        "--meta",
        default="functions.json",
        help="Test input metadata file"
    )
    args = parser.parse_args()

    func, compiler, core, level = skipsim.parse_name(args.obj)

    with open(args.meta) as f:
        metadata = json.load(f)

    if func not in metadata:
        sys.exit(f"ERROR: No test metadata found for {func}")

    code = skipsim.load_text(args.obj)
    wrong_inputs = metadata[func]["wrong"]

    total = 0
    failures = 0

    print(f"Object: {args.obj}")
    print(f"Function: {func}")
    print(f"Compiler: {compiler} | Core: {core} | Level: {level}")
    print()

    for values in wrong_inputs:
        for z in (0, 1):
            total += 1
            passed, outcome, stepped, returned, fast = validate(
                code, tuple(values), z, core
            )

            status = "PASS" if passed else "FAIL"

            print(
                f"{status}: input={values}, Z={z}, "
                f"outcome={outcome}, returned={returned}, "
                f"stepped_R0={stepped}, full_R0={fast}"
            )

            if not passed:
                failures += 1

    print()
    print(f"Checks: {total}")
    print(f"Passed: {total - failures}")
    print(f"Failed: {failures}")

    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
