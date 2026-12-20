# The control panel driver

`arcade-panel.c` turns the cabinet's sticks and buttons into two ordinary Linux gamepads, called "Arcade Panel P1"
and "Arcade Panel P2". Any program that reads a gamepad then works without knowing about the board.

The wiring it relies on is in `docs/board.md`. In short, four buffer chips share eight data pins, and the driver
enables one chip at a time, reads the eight pins, and moves on. It scans every 2 ms, needs two matching scans
before it reports a change, and uses about 6% of one processor core. A first draft in Python used about 40%.

## Build and install

On the board, with `libgpiod-dev` installed (version 2 of the library):

```
gcc -O2 -Wall -o arcade-panel arcade-panel.c -lgpiod
install -m 755 arcade-panel /usr/local/sbin/
install -m 644 arcade-panel.service /etc/systemd/system/
systemctl enable --now arcade-panel
```

The buttons are numbered by position, not by game. `os/retroarch/autoconfig/` tells RetroArch which is which, and
the remap files in `os/retroarch/remaps/` put each system's main buttons on the bottom row.

## The probing tools

`probes/` holds the small programs that found the wiring on a running board, in the order they were used.

| Tool | What it answers |
|---|---|
| `pullprobe.py` | Which pins are driven by something, and which float |
| `oeprobe.py` | Which pins switch the buffer chips on |
| `panelscan.py` | Which bank and bit each stick direction and button is on. Press each control in a known order and read the log |
| `pinwatch.py` | Watches a set of pins and prints every change |
| `padtest.py` | Prints what the finished gamepads report, to check the driver |

Before you run any of them on your own board, read the warning about PL5 at the top of `docs/board.md`. These tools
drive pins. On this board one pin cuts the power, and on yours it may be a different one.
