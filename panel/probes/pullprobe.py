#!/usr/bin/python3
# Non-driving probe: for each free pin, read it with no bias, with pull-up and with pull-down.
# A pin that follows both pulls has nothing driving it; one that ignores a pull is driven (or tied).
import gpiod, time
from gpiod.line import Direction, Bias
SKIP0 = {4, 5, 11, 12, 15} | set(range(160, 192)) | {203, 204}
SKIPL = {0, 1, 2, 3, 5, 6, 10}   # PL5 cuts the power on this board: never touch it
def probe(path, lines, namef):
    chip = gpiod.Chip(path); res = {}
    for n in lines:
        vals = []
        try:
            for b in (Bias.DISABLED, Bias.PULL_UP, Bias.PULL_DOWN):
                r = chip.request_lines(consumer='pullprobe', config={n: gpiod.LineSettings(direction=Direction.INPUT, bias=b)})
                time.sleep(0.02); vals.append(r.get_value(n).value); r.release()
            r = chip.request_lines(consumer='pullprobe', config={n: gpiod.LineSettings(direction=Direction.INPUT, bias=Bias.DISABLED)}); r.release()
        except OSError: continue
        res[namef(n)] = vals
    return res
P = 'ABCDEFG'
a = probe('/dev/gpiochip0', [n for n in range(224) if n not in SKIP0 and n // 32 not in (1, 5)], lambda n: f"P{P[n//32]}{n%32}")
b = probe('/dev/gpiochip1', [n for n in range(12) if n not in SKIPL], lambda n: f"PL{n}")
groups = {}
for k, v in {**a, **b}.items():
    tag = 'floating' if v[1] == 1 and v[2] == 0 else ('driven-high' if v[2] == 1 else ('driven-low' if v[1] == 0 else 'odd'))
    groups.setdefault(tag, []).append(f"{k}{''.join(map(str, v))}")
for t, l in groups.items(): print(t, len(l), ' '.join(l))
