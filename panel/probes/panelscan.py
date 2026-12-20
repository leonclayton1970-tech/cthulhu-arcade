#!/usr/bin/python3
# Scan the control panel: PE0..PE7 is a shared data bus from four 74HC245 buffers whose active-low
# enables are PE8..PE11. Enable one bank at a time, read the bus, print each change. Also watch the
# directly-wired pins that idle high (PA1 PA2 PA20 PA21 PC3 PC6 PC7 on chip 0; PL4 PL8 PL9 on chip 1).
import gpiod, time, sys
from gpiod.line import Direction, Value
E = lambda i: 128 + i
c0 = gpiod.Chip('/dev/gpiochip0'); c1 = gpiod.Chip('/dev/gpiochip1')
bus = c0.request_lines(consumer='panel-bus', config={tuple(E(i) for i in range(8)): gpiod.LineSettings(direction=Direction.INPUT)})
oe = c0.request_lines(consumer='panel-oe', config={tuple(E(i) for i in range(8, 12)): gpiod.LineSettings(direction=Direction.OUTPUT, output_value=Value.ACTIVE)})
D0 = {'PA1': 1, 'PA2': 2, 'PA20': 20, 'PA21': 21, 'PC3': 67, 'PC6': 70, 'PC7': 71}
D1 = {'PL4': 4, 'PL8': 8, 'PL9': 9}
d0 = c0.request_lines(consumer='panel-direct', config={tuple(D0.values()): gpiod.LineSettings(direction=Direction.INPUT)})
d1 = c1.request_lines(consumer='panel-direct', config={tuple(D1.values()): gpiod.LineSettings(direction=Direction.INPUT)})
def scan():
    st = {}
    for b in range(4):
        oe.set_value(E(8 + b), Value.INACTIVE); time.sleep(0.0005)
        v = bus.get_values()
        oe.set_value(E(8 + b), Value.ACTIVE)
        for i, x in enumerate(v): st[f'B{b}.{i}'] = 1 if x == Value.ACTIVE else 0
    for k, n in D0.items(): st[k] = 1 if d0.get_value(n) == Value.ACTIVE else 0
    for k, n in D1.items(): st[k] = 1 if d1.get_value(n) == Value.ACTIVE else 0
    return st
last = scan()
print('idle low:', ' '.join(k for k, v in last.items() if v == 0) or 'none', flush=True)
end = time.time() + float(sys.argv[1] if len(sys.argv) > 1 else 1200)
while time.time() < end:
    cur = scan()
    ch = [f"{k}{'↑' if v else '↓'}" for k, v in cur.items() if v != last[k]]
    if ch: print(time.strftime('%H:%M:%S'), ' '.join(ch), flush=True)
    last = cur; time.sleep(0.01)
print('panelscan end', flush=True)
