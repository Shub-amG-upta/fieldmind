# Board-side fuel-gauge logger (TA's method). Args: OUT_CSV STOP_FILE. One line per ~1 s (continuous logger, M9 energy note 1): uptime_s,current_uA,voltage_uV.
# Clock: /proc/uptime (the board's wall clock is wrong). Stops when STOP_FILE exists (no kill: see the probe script).
B=/sys/class/power_supply/battery
O=$1; S=$2
rm -f "$S"; : > "$O"
while [ ! -e "$S" ]; do
  read u _ < /proc/uptime; read i < $B/current_now; read v < $B/voltage_now
  echo "$u,$i,$v" >> "$O"
  sleep 1
done
