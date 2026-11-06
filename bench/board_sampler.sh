#!/system/bin/sh
# FieldMind board resource sampler (reports/bev_ideas.md, commit 11;
# fork-free rewrite and the M line: reports/monitor_board_resources.md).
# Runs ON THE BOARD, pushed by bench/board_sampler.py (sha256-checked).
#
#   sh board_sampler.sh OUT STOP [PERIOD_S]
#
# Appends one block per pass to OUT until the file STOP exists (the laptop
# creates a NEW stop file per episode; nothing is ever deleted). A pass takes
# its own time plus PERIOD_S (default 1) of sleep; the real period is measured
# from the T lines, never assumed.
#   T <uptime s> <idle s>                         /proc/uptime
#   C <cpu line of /proc/stat>                    aggregate jiffies
#   P <name> <pid> <port> <utime> <stime> <rss kB>   per server process
#   S <pid> <utime> <stime> <cutime> <cstime>     this sampler (its own cost)
#   F <policy> <kHz>                              cpufreq per cluster
#   Z <type> <temp>                               thermal zones
#   W <supply> <current_now> <voltage_now>        only if readable
#   M <MemTotal kB> <MemAvailable kB>             /proc/meminfo (board memory)
#
# Files are read with the shell's own `read`, not cat/cut/grep/basename: the
# first version started ~170 processes per pass (two per thermal zone) and
# its pass took 4.3-5.0 s instead of 1 s (measured over the 170 saved
# samples.txt files). Only pidof, the per-new-pid port lookup and sleep fork.
OUT="$1"
STOP="$2"
PERIOD="${3:-1}"
SYS="${SAMPLER_SYS:-/sys}"                # a fake tree in tests; /sys on the board
MEMINFO="${SAMPLER_MEMINFO:-/proc/meminfo}" # a fake file in tests
set -f                                   # no globbing when splitting /proc lines
SELF=$$
PORTS=" "                                # " pid:port pid:port " cache (port lookup forks)

port_of() {                              # $1 = pid; sets PORT
  case "$PORTS" in
    *" $1:"*) PORT=${PORTS#*" $1:"}; PORT=${PORT%%" "*}; return ;;
  esac
  PORT=$(tr '\0' ' ' < /proc/$1/cmdline | sed -n 's/.*--port \([0-9]*\).*/\1/p')
  PORT=${PORT:-?}
  PORTS="$PORTS$1:$PORT "
}

while [ ! -e "$STOP" ]; do
  {
    read -r l < /proc/uptime && echo "T $l"
    read -r l < /proc/stat && echo "C $l"
    for name in llama-server bev-decide; do
      for pid in $(pidof "$name"); do
        [ -r /proc/$pid/stat ] || continue
        read -r l < /proc/$pid/stat
        set -- $l
        shift 13
        ut=$1; st=$2
        rss=0
        while read -r k v rest; do
          [ "$k" = "VmRSS:" ] && { rss=$v; break; }
        done < /proc/$pid/status
        port_of "$pid"
        echo "P $name $pid $PORT $ut $st $rss"
      done
    done
    read -r l < /proc/$SELF/stat
    set -- $l
    shift 13
    echo "S $SELF $1 $2 $3 $4"
    set +f
    for f in $SYS/devices/system/cpu/cpufreq/policy*/scaling_cur_freq; do
      [ -r "$f" ] && read -r v < "$f" && { d=${f%/*}; echo "F ${d##*/} $v"; }
    done
    for z in $SYS/class/thermal/thermal_zone*; do
      [ -r "$z/temp" ] && read -r v < "$z/temp" && read -r t < "$z/type" && echo "Z $t $v"
    done
    for p in $SYS/class/power_supply/*; do
      [ -r "$p/current_now" ] && [ -r "$p/voltage_now" ] && read -r c < "$p/current_now" && \
        read -r v < "$p/voltage_now" && echo "W ${p##*/} $c $v"
    done
    set -f
    mt=; ma=
    while read -r k v rest; do
      case "$k" in
        MemTotal:) mt=$v ;;
        MemAvailable:) ma=$v; break ;;
      esac
    done < "$MEMINFO"
    echo "M ${mt:-0} ${ma:-0}"
  } 2>/dev/null >> "$OUT"
  sleep "$PERIOD"
done
