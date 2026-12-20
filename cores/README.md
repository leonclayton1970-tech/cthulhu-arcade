# Building emulators for this board

RetroArch runs each kind of game with a separate emulator it calls a core. Three were built from source for this
board. Each script runs inside a
`debian:trixie` container with the core's source checked out under `/w/src/`, and cross-compiles for the H3
(Cortex-A7, NEON, hard float) using the core's own `platform=rpi2` settings.

| Script | Core | Source | Licence, read on 20 Dec 2026 |
|---|---|---|---|
| `build-fbneo.sh` | FinalBurn Neo | https://github.com/libretro/FBNeo | Its own. May not be sold or used commercially |
| `build-mame2003plus.sh` | MAME 2003-Plus | https://github.com/libretro/mame2003-plus-libretro | Classic MAME licence. Non-commercial, and it may not be distributed with game files |
| `build-pcsx.sh` | PCSX ReARMed | https://github.com/libretro/pcsx_rearmed | GNU GPL version 2 |

Copy each built `.so` file to `/usr/local/lib/libretro/` on the board.

No built core is shipped here, on purpose. Read each licence in its own repository before you build or pass one on.

One trap worth knowing: PCSX ReARMed must be built with `HAVE_PHYSICAL_CDROM=0` for this board. With it on, the
core built in November 2026 failed to load with an undefined symbol.

The fourth core on the cabinet is Dungeonheart, which is a game and not an emulator. It is built from its own
repository, linked from the top-level README.
