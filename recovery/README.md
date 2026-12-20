# Rescuing data from a failing memory card

The tools used on the cabinet's original card, and what was learnt. The card was a 32 GB microSD made in 2024.
It was only ever read, with the kernel's read-only flag set, and never mounted.

## What the fault looked like

Two reads of the same 200 MB partition differed by 9,346 bytes, almost all of them single flipped bits, clustered
in 4 KB pages. Every read was wrong in a different place. The partition was a squashfs, where each block is
compressed with zlib and carries a checksum, so every block could be tested on its own: it either inflates to the
right length with the right checksum or it does not. That test is what made the rest possible.

## The method

1. **Read it many times.** Take a full image once, then read the weak regions again and again. Thirty-seven reads
   at room temperature were used here.
2. **Map the blocks.** `sqmap.py` reads the squashfs tables and lists every data block with its place and length.
   This card's squashfs is not standard, so the usual tools refuse it. `sqnames.py` gives each block its file name.
3. **Pick a good copy of each block.** `sqmerge.py` and `sqrepair.py` take, for each block, any read whose copy
   passes its checksum. This alone recovered 3,659 of 3,670 blocks.
4. **Work in the card's own units.** The card's error correction works on small chunks. A 512-byte chunk came back
   either exactly right or with about 160 wrong bits, nothing in between. So the right version of a chunk is the one
   that repeats byte for byte across reads, not the bitwise majority. `segmode.py` and `recover.py` do this, and
   `segsearch.py` tries combinations where nothing repeats.
5. **Chill the card.** After twenty minutes in a fridge in a sealed bag, chunks that had never read clean in 37
   warm reads came back clean in 2 of 6 cold reads. `coldwatch.sh` waits for the card to be put back in and reads
   only the ranges still needed, many times, before it warms up. A night in a freezer added nothing more.

## Where it stopped

Seven blocks out of 3,670 never read clean in 204 attempts. Each has one to four stuck 512-byte sectors.

`truthtest.py` shows why more reads would not help. On chunks that did eventually read clean, the failed reads were
compared with the truth: the majority of the failed reads was still 73 to 97 bits wrong, and 51 to 82 of those bits
were wrong the same way on every read. A vote cannot see a bit that is always wrong. Trying bit flips against the
checksum (`bitsearch.py`, `weakfix.py`, `exhaust.py`) reaches a few bits, not eighty.

So the lesson is plain. **Voting on bits does not repair a failing flash card. Only a clean read from the card's
own error correction does, and cold makes clean reads more likely.** Read early, read often, and stop writing to
the card the moment it misbehaves.

Four of the seven blocks were inside the maker's menu program, in its code. That is why the cabinet got a new
system instead of its old one back.

## The tools

| Tool | Job |
|---|---|
| `sqmap.py`, `sqnames.py` | List every block of the squashfs and the file it belongs to |
| `sqcheck.py` | Test every block of one read |
| `sqmerge.py`, `sqrepair.py` | Build a repaired image from the good copies across reads |
| `vote.py`, `weakfix.py`, `exhaust.py`, `bitsearch.py`, `bitstat.py` | Bitwise voting and checksum-guided search. Kept to show what does not work, and for cards that fail differently |
| `segmode.py`, `segsearch.py`, `recover.py` | Chunk-level recovery, the approach that worked |
| `coldwatch.sh`, `coldcheck.py`, `singlesec.sh` | Cold reads, comparing cold with warm, and reading single sectors |
| `truthtest.py` | Measures how wrong the failed reads are on chunks whose truth is known |
| `elfmap.py`, `ident.py`, `ident2.py` | Work out which files and which parts of them the bad blocks fall in |
| `fexdump.py` | Decodes the maker's `script.bin`, the file that describes the board's pins and settings |
| `fat32ls.py`, `fatwalk.py` | List a FAT32 partition inside an image without mounting it |

These are working tools from two long evenings, not a product. Offsets, file names and the regions to read are
written into them for this card, and several build on each other by reading `recover.py`. Read one before you run
it, and expect to change the numbers at the top for your card.

The two shell scripts read the card in a second Linux machine. Set `READER` to that machine's `user@host`.
