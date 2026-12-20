# The LGH3 2409 board

What was learnt about the main board of one two-player "Pandora" style arcade cabinet, and how each fact was found.
Everything here comes from one unit. A line marked *assumption* was not proved.

## Read this first

**PL5 cuts the board's power.** Driving PL5 high switched the whole unit off, fan and lights included. It is
probably a power latch (*assumption*). Never drive it while probing. If you write a list of pins to test, take PL5
out of it before you run anything.

## What the board is

![The LGH3 2409 board](img/board.jpg)

The ribbon from the control panel comes in at the left, beside the column of four buffer chips. The card slot is
below them, and the processor is under the fan.

| Item | Value | How it is known |
|---|---|---|
| Marking | `LGH3 2409` | Silkscreen on the board |
| Processor | Allwinner H3, four Cortex-A7 cores | The maker's `script.bin`, and mainline Linux boots with the H3 device tree |
| Memory seen by Linux | 199 MB | `free -m` on the running system |
| Connectors | HDMI, VGA, two USB, DC jack, audio | Looking at the board |
| Network | None on the board | No Ethernet or Wi-Fi part fitted; a USB Ethernet adapter was used throughout |
| Control panel | 40-pin ribbon to four 74HC245 buffers | Probing, see below |
| Closest known board | Orange Pi PC | Its device tree boots this board once four things are changed |

The original card held three partitions: a 10 MB FAT partition with the kernel and `script.bin`, a 200 MB squashfs
system, and a FAT partition of about 29 GB for games. The squashfs is not standard: file inodes carry four extra
bytes, so `unsquashfs` cannot read it. `recovery/sqmap.py` can.

## What differs from an Orange Pi PC

These are the four changes that turn a stock Orange Pi PC system into one that runs this board properly. The first
is in the boot loader, the rest are in the overlay `os/dt/arcade.dts`.

1. **Memory timing.** The maker's `script.bin` sets the memory clock to 576 MHz with on-die termination off. The
   Orange Pi PC configuration in U-Boot uses a faster clock. U-Boot is built with the board's own two values, see
   `os/uboot/build.sh`.
2. **Processor voltage.** The Orange Pi PC has a voltage regulator chip on an I2C bus. This board has none. The
   voltage is switched by one pin, PL6, between 1.1 V and 1.3 V (`script.bin`, section `dvfs_table`). With the stock
   device tree the regulator never appears, the speed control never starts, and the processor sits at 408 MHz, the
   speed U-Boot leaves it at. Games ran at half speed with broken sound until this was found. The overlay switches
   the missing chip off and describes PL6 as a GPIO regulator, the way the Orange Pi One does. The processor then
   runs at 1296 MHz.
3. **USB.** The first USB controller is set to host mode, as `script.bin` has it.
4. **PG11 held high.** The maker's boot drives PA15 and PG11 high. PA15 is the board's status light. What PG11
   feeds is not known; the overlay holds it high to match.

## Sound

The speaker is fed from the **HDMI audio** signal, not from the processor's analogue output. A test tone played on
the HDMI sound device came out of the cabinet's own speaker. The same tone on the analogue output was silent with
every pin setting tried.

The maker's kernel confirms it: it contains an HDMI sound driver and no driver for the analogue output.

On the new system `os/files/asound.conf` makes HDMI the default sound device.

## Control panel

The sticks and buttons are not wired to one pin each. Four 74HC245 buffer chips share an eight-bit bus, and the
processor picks one chip at a time.

| Pins | Role |
|---|---|
| PE0 to PE7 | The shared data bus. A pressed control reads 0 |
| PE8 to PE11 | One enable line per buffer chip, active low. Only one may be low at a time |
| PA20 and PA21 | The coin switch. Both drop together |

In the map below, `B1.3` means "pull PE9 low (bank 1), read PE3".

| Control | Player 1 | Player 2 |
|---|---|---|
| Up | B0.3 | B1.6 |
| Down | B0.4 | B1.7 |
| Left | B0.5 | B2.0 |
| Right | B0.6 | B2.1 |
| Top row of buttons, left to right | B0.7, B1.0, B1.1 | B2.2, B2.3, B2.4 |
| Bottom row of buttons, left to right | B1.2, B1.3, B1.4 | B2.5, B2.6, B2.7 |
| Start | B0.2 | B1.5 |

Play/pause is B0.1. Reset is B0.0, and it also pulls PA2 low. Bank 3 has nothing wired. The volume knob is
analogue and the processor never sees it.

How it was found, with the tools in `panel/probes/`:

1. `pullprobe.py` read every pin three ways: no bias, pulled up, pulled down. PE0 to PE7 were being driven high by
   something. PE8 to PE15 floated.
2. `oeprobe.py` drove PE8 to PE11 low one at a time. Each one woke the bus, so they are the four enable lines.
3. `panelscan.py` scanned all four banks while every control was pressed in a known order, and logged what changed.

## Screen

HDMI works with the stock driver. The cabinet's own monitor shows 1024 x 768, and the menu pictures are that size.
The board's VGA socket is fed by a converter chip from the HDMI
signal (*assumption*, from the chip's likely part number).

One oddity: a program drawing through SDL's KMS path showed a black screen on this board, although the buffer was
on the display plane. It was not chased further. The menu draws into the Linux framebuffer `/dev/fb0` instead,
and RetroArch's own display path works.

## Things not solved

- One of the two USB ports is dead on this unit, with its power pin driven or not.
- The four unpopulated holes beside the DC jack are probably a serial console (*assumption*, never tried).
- PA10 and PL5 were first driven one after the other, and the power went. A later test of PA10 alone did nothing,
  which is how PL5 was identified.
