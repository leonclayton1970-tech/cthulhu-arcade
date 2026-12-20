#!/bin/sh
# Boot report for headless bring-up: written to the card so it can be read in another machine if the network fails.
OUT=/var/log/arcade-report.txt
{ echo "=== boot report $(date -Is) uptime $(cut -d' ' -f1 /proc/uptime)s"; uname -a
  echo "--- addresses"; ip -br addr; ip route
  echo "--- usb devices"; for d in /sys/bus/usb/devices/*; do [ -f "$d/idVendor" ] && echo "$(basename $d) $(cat $d/idVendor):$(cat $d/idProduct) $(cat $d/product 2>/dev/null)"; done
  echo "--- network links"; networkctl list --no-pager 2>&1
  echo "--- memory"; free -m; echo "--- cpu"; cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq 2>/dev/null; cat /sys/class/thermal/thermal_zone0/temp 2>/dev/null
  echo "--- display"; for c in /sys/class/drm/card*-*; do echo "$c $(cat $c/status 2>/dev/null) $(head -1 $c/modes 2>/dev/null)"; done
  echo "--- dmesg warnings"; dmesg --level=err,warn 2>&1 | tail -60
  echo "--- dmesg usb/net"; dmesg 2>&1 | grep -iE "usb|eth|r815|ax88|asix|cdc|link" | tail -60
} >> $OUT 2>&1
sync
