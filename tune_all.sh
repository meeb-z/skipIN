#!/bin/bash
cd ~/skipIN
dis() { arm-none-eabi-objdump -d -j .text "$1" | sed -n '/Disassembly/,$p' | cut -f2-; }
mkdir -p tune_test; ok=0; bad=0; : > tune_test/mismatches.txt
for f in src/*.c; do
  name=$(basename "$f" .c)
  for lvl in O0 O1 O2 O3 Os; do
    for b in gcc gcchard; do
      if [ "$b" = gcchard ]; then X="-fharden-compares -fharden-conditional-branches"; else X=""; fi
      arm-none-eabi-gcc -mcpu=cortex-m4 -mtune=cortex-m3 -mthumb -$lvl $X -c "$f" -o tune_test/t1.o
      arm-none-eabi-gcc -mcpu=cortex-m3 -mtune=cortex-m4 -mthumb -$lvl $X -c "$f" -o tune_test/t2.o
      if [ "$(dis tune_test/t1.o)" = "$(dis build/${name}_${b}_cortex-m3_${lvl}.o)" ] && \
         [ "$(dis tune_test/t2.o)" = "$(dis build/${name}_${b}_cortex-m4_${lvl}.o)" ]; then
        ok=$((ok+1))
      else
        bad=$((bad+1)); echo "$name $b $lvl" >> tune_test/mismatches.txt
      fi
    done
  done
done
echo "checked: $((ok+bad))  matched both ways: $ok  mismatched: $bad"
