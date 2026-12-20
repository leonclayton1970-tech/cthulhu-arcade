#!/usr/bin/python3
# Print events from the two Arcade Panel gamepads, one line per press or stick move.
import evdev, select, time, sys
devs = [evdev.InputDevice(p) for p in evdev.list_devices()]
pads = {d.fd: d for d in devs if d.name.startswith('Arcade Panel')}
print('listening on', ', '.join(d.name for d in pads.values()), flush=True)
end = time.time() + float(sys.argv[1] if len(sys.argv) > 1 else 600)
while time.time() < end:
    r, _, _ = select.select(list(pads), [], [], 1)
    for fd in r:
        for ev in pads[fd].read():
            if ev.type == evdev.ecodes.EV_KEY and ev.value == 1:
                n = evdev.ecodes.BTN.get(ev.code, ev.code); n = n if isinstance(n, str) else '/'.join(n)
                print(pads[fd].name[-2:], n, flush=True)
            elif ev.type == evdev.ecodes.EV_ABS and ev.value != 0:
                print(pads[fd].name[-2:], {0: 'X', 1: 'Y'}[ev.code], ev.value, flush=True)
