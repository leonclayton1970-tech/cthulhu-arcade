# Backing up the running card

Once the cabinet worked, the first job was a second card, so a failing card could never again mean starting over.
These three scripts copy the cabinet's card without taking it out, then write the copy to a spare card and check it.

| Script | Runs on | What it does |
|---|---|---|
| `capture.sh` | A Linux PC | Stops the menu, makes the cabinet's filesystem read-only, copies the boot area and the used blocks of the partition over SSH, then puts everything back, also when it fails. Set `CABINET` to the cabinet's address |
| `assemble.py` | A Linux PC | Checks the copy with `e2fsck` and joins it into one compressed card image with its SHA-256 |
| `write-card.ps1` | Windows, as administrator | Writes the image to a card in a USB reader, then reads the card back and compares |

`write-card.ps1` is written for one card reader and one card size, and refuses anything else. That is deliberate: a
raw disk write to the wrong disk number destroys it. Change the model name and size in its guards to your own
reader and card before you use it, and read it through first.

A backup image holds everything on the card, games included, so it is for your own shelf and not for sharing.
