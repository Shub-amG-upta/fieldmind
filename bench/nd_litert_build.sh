#!/bin/zsh
# M9-S66: build the Android nd_litert_runner. Usage: zsh bench/nd_litert_build.sh <dir with include/ and liblitert-lm.so>
# The v0.19.1 liblitert-lm.so has no DT_SONAME and its version definition is named after a Bazel output path, so a
# runner linked against it carries a version need (LITERT_LM_C_API_1.0 in "liblitert-lm.so") that Android's linker
# cannot match ("cannot find liblitert-lm.so from verneed[0]", board 18 Nov 06:05). The runner is therefore linked
# against an unversioned stub with the same symbol names and SONAME liblitert-lm.so; at run time the real library binds.
set -eu
D=${1:A}; SRC=${0:A:h}/nd_litert_runner.c
cp $SRC $D/nd_litert_runner.c
grep -o 'litert_lm_[a-z_]*(' $SRC | tr -d '(' | sort -u > $D/syms.txt
mkdir -p $D/stub; awk '{print "void "$1"(void){}"}' $D/syms.txt > $D/stub/stub.c
docker run --rm -v $D:/w -w /w c012b8174f41 bash -lc 'B=/opt/android-ndk-r29/toolchains/llvm/prebuilt/linux-x86_64/bin
$B/aarch64-linux-android31-clang -shared -fPIC -Wl,-soname,liblitert-lm.so -o stub/liblitert-lm.so stub/stub.c
$B/aarch64-linux-android31-clang -O2 -Wall -I include -o nd_litert_runner nd_litert_runner.c -Lstub -llitert-lm -Wl,-rpath,\$ORIGIN
for s in $(cat syms.txt); do $B/llvm-nm -D --defined-only liblitert-lm.so | grep -qw $s || { echo "missing $s"; exit 1; }; done'
shasum -a 256 $D/nd_litert_runner
