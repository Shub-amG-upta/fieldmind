#!/bin/zsh
# ST-1 note G2b: rerun the phone's CPU arm with logcat captured; run_st1_sm8550.sh skips its finished arms.
cd "${0:A:h}/../.."
O=results/nd/st1_sm8550
adb -s 8b898790 logcat -c
zsh results/nd/run_st1_sm8550.sh sm8550
adb -s 8b898790 logcat -d > $O/CPU.logcat.txt 2>&1
grep -i -E 'lowmemorykiller|lmkd|killing|kill.*llama|llama-server|oom|thermal' $O/CPU.logcat.txt | tail -40 > $O/CPU.logcat_grep.txt
echo "$(date '+%F %T') G2b: logcat saved ($(wc -l < $O/CPU.logcat.txt) lines; $(wc -l < $O/CPU.logcat_grep.txt) matching)" >> $O/st1.log
