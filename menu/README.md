# The menu

`launcher.py` is what the cabinet shows when it is switched on: an opening picture, then a list of categories, then
the games in one. The stick chooses, any button opens or plays, and Reset or stick left goes back. Reset inside a
game returns to the list in about two seconds, because the menu stays in memory while the game runs.

It draws straight into the Linux framebuffer, since the usual SDL display path showed a black screen on this board
(`docs/board.md`). It reads the two gamepads the panel driver makes, and any USB keyboard.

## Install

```
apt install python3-pygame python3-evdev
install -D -m 644 launcher.py /usr/local/lib/arcade/launcher.py
install -D -m 755 arcade-ui.sh /usr/local/lib/arcade/arcade-ui.sh
mkdir -p /usr/local/share/arcade/theme && cp theme/*.png theme/fonts/*.ttf /usr/local/share/arcade/theme/
cp games.json /home/arcade/games.json
```

Then enable `os/files/arcade-ui.service`.

## The games list

`games.json` in the menu user's home folder is a list of entries like this one:

```json
{"title": "Dungeonheart", "system": "Made for this cabinet", "year": "2026",
 "core": "dungeonheart", "rom": "/home/arcade/roms/dungeonheart/dungeonheart.dh",
 "categories": ["Your favourites"]}
```

`core` names an emulator in `/usr/local/lib/libretro/` without its `_libretro.so` ending, and `rom` is the full
path of the game file. A game appears under each category it lists, and under "Everything A to Z". The order of
categories is `CATEGORY_ORDER` near the top of `launcher.py`.

The list shipped here holds only the two games written for this cabinet. Add your own games by copying the files
you own to the board and adding an entry for each.

## The pictures

`theme/splash.png`, `menu.png` and `list.png` are the three screens, 1024 x 768, with the panels already drawn in.
The menu writes the heading, the list and the highlight bar over them. They were laid out from the two pictures in
`theme/src/`, which were made with ChatGPT from prompts written for this menu. If the pictures are missing the menu
falls back to a plain dark screen.

The font is IM Fell English by Igino Marini, under the SIL Open Font License. Its licence is in `theme/fonts/`.

To change the name on screen, edit `TITLE` in `launcher.py`. The name on the opening picture is part of the picture.
