# The system

A recipe, not an image. It turns a stock Armbian image for the Orange Pi PC into a system that boots on the
LGH3 2409 board. `docs/board.md` explains why each change is needed.

## What it is built from

| Part | Version used | Where it comes from |
|---|---|---|
| Base image | Armbian community build 26.11.0-trunk.137, Orange Pi PC, Debian Trixie, minimal, kernel 6.18.64 | https://www.armbian.com/orange-pi-pc/ |
| Boot loader | U-Boot v2026.07 | https://github.com/u-boot/u-boot |
| Front end | RetroArch 1.20.0, the Debian Trixie package | `apt install retroarch` |
| Board overlay | `dt/arcade.dts` | This repository |

## The steps

1. **Build U-Boot.** `uboot/build.sh` runs inside a `debian:trixie` container. It takes Armbian's Orange Pi PC
   configuration (`uboot/armbian.config`) and changes two lines: the memory clock becomes 576 MHz and on-die
   termination is switched off. The result is `u-boot-sunxi-with-spl.bin`.
2. **Compile the overlay.** `dtc -@ -I dts -O dtb -o arcade.dtbo dt/arcade.dts`
3. **Put the files into the image.** No root access and no emulation were used. The root filesystem was cut out of
   the Armbian image and edited with `debugfs -w -f debugfs.cmds`, which writes each file in `files/` to its place
   and sets its owner and mode. `debugfs.cmds` expects to be run from this folder and expects your own public SSH key
   in a file called `authorized_keys` beside it. No key is shipped here.
4. **Write U-Boot into the image** at 8 KiB from the start, the place every Allwinner board reads it from:
   `dd if=u-boot-sunxi-with-spl.bin of=image.img bs=1024 seek=8 conv=notrunc`
   (https://linux-sunxi.org/Bootable_SD_card).
5. **Write the image to a new card.** `flashcard.sh` does it on a second Linux machine with a card slot, and checks
   the card afterwards by reading it back. It refuses to write to the old failing card: you give it that card's
   CID in `OLD_CID`, and the address of the machine with the slot in `READER`.
6. **First boot.** Plug a USB Ethernet adapter into the working USB port. `files/arcade-report.sh` writes a report
   of addresses, USB devices, memory and kernel warnings to the card on every boot, so if the network does not come
   up you can read what happened by putting the card in another machine.
7. **On the running board**, as root: create a user called `arcade`, install RetroArch, build and install the panel
   driver (`panel/`), install the menu (`menu/`), then copy in the rest of `files/` and `retroarch/`.

## The files

| File | Goes to | What it does |
|---|---|---|
| `files/armbianEnv.txt` | `/boot/` | Loads the overlay and keeps the boot quiet. Change `rootdev` to your image's own UUID |
| `dt/arcade.dts` | `/boot/overlay-user/arcade.dtbo` once compiled | The board's differences from an Orange Pi PC |
| `files/asound.conf` | `/etc/` | Sound goes out over HDMI, which is what feeds the speaker |
| `files/cpufrequtils` | `/etc/default/` | Holds the processor at full speed |
| `files/arcade-ui.service` | `/etc/systemd/system/` | Starts the menu on the screen at boot |
| `files/arcade-report.sh` and `.service` | `/usr/local/sbin/`, `/etc/systemd/system/` | The boot report |
| `files/hosts`, `hostname`, `issue`, `armbian-ramlog` | `/etc/`, `/etc/default/` | Name of the machine, login banner, log settings |
| `retroarch/retroarch.cfg` | `~/.config/retroarch/` | RetroArch settings that held 60 frames a second on this board |
| `retroarch/autoconfig/` | `~/.config/retroarch/autoconfig/` | Tells RetroArch what each panel button is |
| `retroarch/remaps/`, `retroarch/config/` | `~/.config/retroarch/config/` | Button layouts and options for each emulator |

## Emulators

RetroArch runs each kind of game with a separate emulator it calls a core. Debian packages some of them. Three
were built from source for this board, see `cores/`. None is shipped here, and each has its own licence. Several
forbid selling them or bundling them with games.

## Licence note

`uboot/armbian.config` is Armbian's configuration for U-Boot and stays under the GNU General Public License
version 2, like U-Boot itself. If you pass on a U-Boot you built from it, that licence asks you to offer the source.
