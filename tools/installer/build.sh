#!/bin/sh
set -eu
cd "$(dirname "$0")"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
imports(){
    lib=$1
    shift
    printf 'LIBRARY %s.dll\nEXPORTS\n' "$lib" > "$t/$lib.def"
    printf '%s\n' "$@" >> "$t/$lib.def"
    awk 'NR>2 {print ".globl _"$1"\n_"$1": ret"}' "$t/$lib.def" | as --32 -o "$t/stub.elf"
    objcopy -O pe-i386 "$t/stub.elf" "$t/stub.o"
    ld -mi386pe --dll --out-implib "$t/$lib.a" "$t/$lib.def" "$t/stub.o" -o "$t/$lib.dll"
}
imports KERNEL32 GetEnvironmentVariableW GetModuleFileNameW CreateProcessW WaitForSingleObject GetExitCodeProcess CloseHandle ExitProcess
imports USER32 MessageBoxW
gcc -Wall -Wextra -Werror -m32 -Os -fno-ident -fshort-wchar -mstackrealign -fleading-underscore -ffreestanding -fno-pic -fno-stack-protector -fno-asynchronous-unwind-tables -c start.c -o "$t/start.elf"
ld -mi386pe --no-insert-timestamp --strip-all --subsystem windows:6.0 --dynamicbase --nxcompat -e _start "$t/start.elf" "$t/KERNEL32.a" "$t/USER32.a" -o "$1"
