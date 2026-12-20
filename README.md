# Cthulhu Arcade

An open system for a two-player arcade cabinet whose memory card died, and the games written for it afterwards.

![The cabinet running Dungeonheart, one of the games written for it](docs/img/cabinet.jpg)

The cabinet is one of the many "Pandora" style consoles sold with thousands of games on a memory card. Its main board
is marked `LGH3 2409` and carries an Allwinner H3 processor. In November 2026 its card began to fail and the cabinet
showed a black screen. No image for this board could be found in public, so the choice was to bin it or to work out
the board and build a system for it. This repository is the second choice, written down so the next owner of this
board does not have to start from nothing.

## Where it started and where it ended

1. **A dead card.** The cabinet powered up, the fan turned, the monitor got a signal and stayed black. Two reads of
   the card's system partition differed by about 9,300 bytes, almost all of them single flipped bits. The flash was
   wearing out.
2. **The rescue.** Thirty-seven reads at room temperature, then reads with the card chilled in a fridge and once
   frozen overnight, recovered 3,663 of the 3,670 blocks of the system partition. Seven blocks never read clean in
   204 attempts, four of them inside the maker's menu program. The method, and why voting on bits cannot fix a
   failing card, is in [`recovery/`](recovery/).
3. **Our own system.** With the maker's software out of reach, the board was worked out from the outside instead:
   which pins the sticks and buttons sit on, where the sound goes, how the processor gets its voltage. An ordinary
   Linux system now boots on it, with a small driver for the control panel and a menu of its own. The board facts
   are in [`docs/board.md`](docs/board.md) and the recipe is in [`os/`](os/).

   ![The LGH3 2409 board inside the cabinet](docs/img/board.jpg)

   ![The menu's opening screen](docs/img/splash.png)

4. **Games written for it.** Two original games now run on the cabinet. The second is built as its own program for
   the cabinet's processor and emulates no console at all. See [Games](#games-made-for-this-cabinet).

## What is here

| Folder | What it holds |
|---|---|
| [`docs/board.md`](docs/board.md) | Everything learnt about the LGH3 2409 board, with how each fact was found |
| [`os/`](os/) | The recipe for the system: base image, boot loader settings, board overlay, service files |
| [`panel/`](panel/) | The control panel driver, and the probing tools that found the wiring |
| [`menu/`](menu/) | The menu program, its pictures and font, and the format of the games list |
| [`cores/`](cores/) | Scripts that build three emulators for this board from their public source |
| [`recovery/`](recovery/) | The tools and the method used to rescue data from the failing card |
| [`backup/`](backup/) | Taking a full image of the running cabinet's card over the network, and writing it back |
| [`tools/`](tools/) | A screen grabber and a frame timer, for testing without standing at the cabinet |

## What is not here

- **No games.** The system runs the games you own; [`menu/`](menu/) says where the files go. Nothing in this
  repository came from the card the cabinet was sold with.
- **No maker's software.** No firmware, no card image, no part of the original menu.
- **No ready-made image and no built emulators.** Several of the emulators may not be sold or bundled with games, so
  this is a recipe, not a download. Read each emulator's own licence before you build it.

## Honest limits

- This was done on one unit. Another board marked `LGH3 2409` may differ, and where a fact is a guess the notes say so.
- One pin on this board cuts the power when driven. It is named in `docs/board.md`. Read that before you probe.
- The board has no network of its own. Everything here was done over a USB Ethernet adapter.
- One of the two USB ports on our unit does not work, and the reason was not found.
- The scripts are the ones that were used, with addresses, names and paths taken out for this copy. They were checked
  for syntax after that, not run again. One was changed on purpose: `panel/probes/pullprobe.py` now leaves the
  power-cut pin alone.

## Games made for this cabinet

- **Cthulhu The Last Thought**, a new game for the Neo Geo written in assembly:
  https://github.com/leonclayton1970-tech/cthulhu-the-last-thought
- **Dungeonheart**, a twin-stick dungeon game in C that runs on the cabinet as its own program at 960 x 720, and on
  a PC in RetroArch: https://github.com/leonclayton1970-tech/dungeonheart

## How it was made

This is the work of one person and two AIs, in the evenings, on a cabinet at home.

- **Leon Clayton** owns the cabinet, decided what it should become, pressed every button when the wiring was being
  mapped, put the card in the freezer, took the photographs, and played everything.
- **Claude** (Anthropic's Claude Code) did the investigation and wrote the code here: the recovery tools, the board
  overlay, the panel driver, the menu and the test tools.
- **ChatGPT** made the two pictures the menu is built on, from prompts written for it.

## Licence

The code is under the MIT licence, see [`LICENSE`](LICENSE). The write-ups and the menu pictures are under
Creative Commons Attribution-NonCommercial 4.0, see [`LICENSE-ASSETS.md`](LICENSE-ASSETS.md). The menu font is IM Fell
English by Igino Marini under the SIL Open Font License; its licence sits beside it. The U-Boot configuration in
`os/uboot/` comes from Armbian and U-Boot and stays under their licence, the GNU General Public License version 2.
