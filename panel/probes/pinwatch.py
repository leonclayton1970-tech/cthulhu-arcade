#!/usr/bin/python3
# Watch every free H3 GPIO on ports A, C, D, E, G as an input and print each level change.
# Skips PF (SD card), UART0, I2C0, the LED, the PG11 hog, the USB0 ID pin and all of port L (CPU voltage lives there).
import gpiod, time, sys
from gpiod.line import Direction
SKIP = {4, 5, 11, 12, 15} | set(range(160, 192)) | {203, 204}
PORTS = 'ABCDEFG'
def name(n): return f"P{PORTS[n // 32]}{n % 32}"
chip = gpiod.Chip('/dev/gpiochip0')
reqs = {}
for n in range(0, 224):
    if n in SKIP or n // 32 in (1, 5): continue
    try:
        reqs[n] = chip.request_lines(consumer='pinwatch', config={n: gpiod.LineSettings(direction=Direction.INPUT)})
    except OSError:
        pass
def snap(): return {n: r.get_value(n).value for n, r in reqs.items()}
last = snap()
print('watching', len(reqs), 'pins; high:', ' '.join(name(n) for n, v in last.items() if v), flush=True)
end = time.time() + float(sys.argv[1] if len(sys.argv) > 1 else 1200)
while time.time() < end:
    cur = snap()
    ch = [f"{name(n)}{'↑' if v else '↓'}" for n, v in cur.items() if v != last[n]]
    if ch: print(time.strftime('%H:%M:%S'), ' '.join(ch), flush=True)
    last = cur
    time.sleep(0.01)
print('pinwatch end', flush=True)
