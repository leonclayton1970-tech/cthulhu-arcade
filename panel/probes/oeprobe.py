#!/usr/bin/python3
# Drive PE8..PE15 (nothing else drives them) and watch PE0..PE7 with pull-downs to find each buffer's enable line.
import gpiod, time
from gpiod.line import Direction, Bias, Value
E = lambda i: 128 + i
chip = gpiod.Chip('/dev/gpiochip0')
bus = chip.request_lines(consumer='oeprobe-bus', config={tuple(E(i) for i in range(8)): gpiod.LineSettings(direction=Direction.INPUT, bias=Bias.PULL_DOWN)})
ctl = chip.request_lines(consumer='oeprobe-ctl', config={tuple(E(i) for i in range(8, 16)): gpiod.LineSettings(direction=Direction.OUTPUT, output_value=Value.ACTIVE)})
def rd():
    time.sleep(0.03); v = bus.get_values(); return ''.join('1' if x == Value.ACTIVE else '0' for x in v)
print('all ctl high  bus PE0-7 =', rd())
for i in range(8, 16):
    ctl.set_value(E(i), Value.INACTIVE); print(f'PE{i} low       bus PE0-7 =', rd()); ctl.set_value(E(i), Value.ACTIVE)
ctl.set_values({E(i): Value.INACTIVE for i in range(8, 16)}); print('all ctl low   bus PE0-7 =', rd())
ctl.release(); bus.release()
