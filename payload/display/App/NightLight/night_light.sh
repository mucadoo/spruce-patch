#!/bin/sh
# Applies night light when the clock says it is night (or mode is On).
# Display settings starts this once; it keeps running in the background.
trap '' HUP

APP=/mnt/SDCARD/App/NightLight
PIDFILE=/tmp/night-light-watchdog.pid
LOG=/mnt/SDCARD/Saves/spruce/night-light.log

if [ -f "$PIDFILE" ]; then
    old=$(cat "$PIDFILE" 2>/dev/null)
    if [ -n "$old" ] && [ -d "/proc/$old" ]; then
        exit 0
    fi
fi
echo $$ > "$PIDFILE"

if [ -x /mnt/SDCARD/spruce/flip/bin/python3.10 ]; then
    PY=/mnt/SDCARD/spruce/flip/bin/python3.10
elif [ -x /mnt/SDCARD/spruce/bin64/python/bin/python3 ]; then
    PY=/mnt/SDCARD/spruce/bin64/python/bin/python3
elif [ -x /mnt/SDCARD/spruce/bin/python/bin/python3 ]; then
    PY=/mnt/SDCARD/spruce/bin/python/bin/python3
else
    PY=python3
fi

SCRIPT="$APP/night_light.py"
[ -f "$SCRIPT" ] || exit 0

# Apply once at start (boot / menu launch).
"$PY" "$SCRIPT" sync >/dev/null 2>&1 || true

while true; do
    sleep 60
    "$PY" "$SCRIPT" sync >>"$LOG" 2>&1 || true
done
