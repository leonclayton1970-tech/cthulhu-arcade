# Test tools

Two small programs that made it possible to test the cabinet from another room.

## drmgrab

Saves what the HDMI screen is showing to a PNG file, so a picture can be checked over the network. It reads the
buffer on the active display plane. It needs root.

```
gcc -O2 -Wall -o drmgrab drmgrab.c $(pkg-config --cflags --libs libdrm libpng)
./drmgrab /tmp/screen.png
```

## lrbench

Times a libretro core running one game with no front end, no picture and no sound. It loads the core, runs some
warm-up frames, then times a number of frames and prints the frames per second. This is how each emulator and game
was checked for speed on the board before anyone played it.

```
gcc -O2 -Wall -I/usr/include/libretro-common -o lrbench lrbench.c -ldl
./lrbench /usr/local/lib/libretro/dungeonheart_libretro.so dungeonheart.dh 600 3000
```

A core that reaches well over 60 here has room to spare. One that sits near 60 may drop frames once picture and
sound are added.
