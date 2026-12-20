# Names and build strings for the damaged files, and whether the menu program also exists anywhere else on the card.
import sys,json,zlib,re,mmap
bl=json.load(open('blockmap.json')); img=open('p2_repaired5.img','rb').read()
def dec(b):
    try:
        z=zlib.decompress(img[b['off']:b['off']+b['len']]); return z if len(z)==b['usize'] else None
    except zlib.error: return None
pat=re.compile(rb'(FB ?Alpha|FinalBurn|MAME[ 0-9a-z.]*|Genesis Plus|Picodrive|PicoDrive|Snes9x|snes9x[0-9a-z_]*|PCSX[ A-Za-z]*|FCEUmm|Nestopia|Gambatte|mGBA|gpSP|Mednafen[ A-Za-z]*|Beetle[ A-Za-z]*|Stella|ProSystem|Handy|Virtual Jaguar|N64|Mupen[0-9A-Za-z+ ]*|Flycast|Reicast|PPSSPP|Dosbox|neocd|Neo ?Geo CD|Neo ?Geo|/home/[\x21-\x7e]{3,60}|/opt/[\x21-\x7e]{3,60}|GCC: \([\x20-\x7e]{3,60})')
fh=open('card.img','rb'); mm=mmap.mmap(fh.fileno(),0,access=mmap.ACCESS_READ)
for ino in (43,819,821):
    found=set(); probe=None
    for b in [x for x in bl if x['ino']==ino]:
        z=dec(b)
        if z is None: continue
        if probe is None and b is not [x for x in bl if x['ino']==ino][0]: probe=z[4096:4160]
        found.update(m.group(0) for m in pat.finditer(z))
    print('ino',ino,sorted(found,key=len)[:25])
    hits=[]; p=mm.find(probe)
    while p!=-1 and len(hits)<5: hits.append(p); p=mm.find(probe,p+1)
    print('  uncompressed copy elsewhere on card at byte offsets',hits)
