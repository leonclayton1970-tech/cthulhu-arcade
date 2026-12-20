# For every squashfs data/fragment block (exact map from sqmap.py), pick a read whose copy passes zlib's checksum.
import json,zlib,sys
bl=json.load(open('blockmap.json')); uniq={}
for b in bl: uniq.setdefault(b['off'],b)
reads=[open(p,'rb').read() for p in sys.argv[2:]]
out=bytearray(open(sys.argv[1],'rb').read())   # start from the voted image
def good(d,b):
    try:
        u=zlib.decompress(d[b['off']:b['off']+b['len']])
        return b['usize'] is None or len(u)==b['usize']
    except zlib.error: return False
fixed=0; bad=[]; raw=[]
for off,b in sorted(uniq.items()):
    if b['raw']: raw.append(b); continue
    if good(out,b): continue
    for d in reads:
        if good(d,b): out[off:off+b['len']]=d[off:off+b['len']]; fixed+=1; break
    else: bad.append(b)
print('unique blocks',len(uniq),'raw',len(raw),'fixed from another read',fixed,'still bad',len(bad))
for b in bad: print(' bad block at',b['off'],'len',b['len'],'inode',b['ino'])
for b in raw: print(' raw block at',b['off'],'len',b['len'],'inode',b['ino'])
open('p2_repaired.img','wb').write(out)
