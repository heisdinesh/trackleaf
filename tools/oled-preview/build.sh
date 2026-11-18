#!/bin/sh
# Build the OLED preview with the real U8g2 C library from the Arduino libraries folder.
set -e
cd "$(dirname "$0")"
U8G2="${U8G2:-$HOME/Documents/Arduino/libraries/U8g2/src/clib}"
mkdir -p out build
for f in "$U8G2"/u8g2_*.c "$U8G2"/u8x8_*.c "$U8G2"/u8log*.c; do
  o="build/$(basename "$f" .c).o"
  [ "$o" -nt "$f" ] || cc -O1 -c -I"$U8G2" "$f" -o "$o"
done
c++ -std=c++17 -O1 -w -Istubs -I"$U8G2" preview.cpp build/*.o -o build/preview
./build/preview
"${PY:-python3}" render.py
