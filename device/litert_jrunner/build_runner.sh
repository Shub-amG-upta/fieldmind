#!/bin/zsh
# Build the LiteRT-LM Java runner (NdLiteRtNpu) into an app_process jar. Recipe checked 22 Nov: with the 21 Nov source it
# reproduces runner.jar's classes.dex byte for byte (javac 21.0.13 -> D8 --release --min-api 30, inputs below).
#   zsh device/litert_jrunner/build_runner.sh <source.java> <out.jar>      (needs ~/nd-litert-npu/jrunner from setup)
set -eu
SRC=${1:?source}; OUTJ=${2:?out.jar}; JR=${ND_JRUNNER:-$HOME/nd-litert-npu/jrunner}; J=$JR/jdk21c/Contents/Home/bin
W=$(mktemp -d); mkdir -p $W/cls $W/dex $W/jar/META-INF
CP="$JR/android.jar:$JR/../aar/c0171/classes.jar:$(ls $JR/deps/*.jar | tr '\n' ':')"
$J/javac -cp "$CP" -d $W/cls $SRC
$J/java -cp $JR/r8.jar com.android.tools.r8.D8 --release --min-api 30 --lib $JR/android.jar --output $W/dex $W/cls/*.class $JR/deps/*.jar
cp $W/dex/classes.dex $W/jar/; unzip -o -q -p $JR/runner.jar META-INF/MANIFEST.MF > $W/jar/META-INF/MANIFEST.MF
(cd $W/jar && $J/jar cfm $OUTJ:A META-INF/MANIFEST.MF classes.dex)
echo "built $OUTJ: classes.dex $(stat -f %z $W/dex/classes.dex) bytes, sha256 $(shasum -a 256 $OUTJ | cut -c1-64)"
