#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# Generate an import library from an export-only dummy DLL.
awk 'NR>2 {print ".globl _"$1"\n_"$1": ret"}' kernel.def > "$tmp/stub.s"
as --32 "$tmp/stub.s" -o "$tmp/stub.elf"
objcopy -O pe-i386 "$tmp/stub.elf" "$tmp/stub.o"
ld -mi386pe --dll --out-implib "$tmp/kernel.a" kernel.def "$tmp/stub.o" -o "$tmp/stub.dll"
gcc -Wall -Wextra -Werror -m32 -Os -fno-ident -fshort-wchar -mstackrealign -fleading-underscore -ffreestanding -fno-pic -fno-stack-protector -fno-asynchronous-unwind-tables -c loader.c -o "$tmp/core.elf"
ld -mi386pe --dll --no-insert-timestamp --strip-all --subsystem windows:6.0 --dynamicbase --nxcompat -e _DllMain exports.def "$tmp/core.elf" "$tmp/kernel.a" -o ../SplitForever.dll
