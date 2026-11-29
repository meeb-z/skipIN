#!/bin/bash
# Compile every .c file in src/ with GCC and Clang, 5 optimization levels, 2 cores.
set -e
SRC=src
OUT=build
mkdir -p "$OUT"
CORES="cortex-m3 cortex-m4"
LEVELS="O0 O1 O2 O3 Os"

for f in $SRC/*.c; do
  name=$(basename "$f" .c)
  for core in $CORES; do
    for lvl in $LEVELS; do
      arm-none-eabi-gcc -mcpu=$core -mthumb -$lvl -c "$f" -o "$OUT/${name}_gcc_${core}_${lvl}.o"
      clang --target=arm-none-eabi -mcpu=$core -mthumb -$lvl -c "$f" -o "$OUT/${name}_clang_${core}_${lvl}.o"
    done
  done
done
echo "Built $(ls $OUT/*.o | wc -l) object files in $OUT/"
