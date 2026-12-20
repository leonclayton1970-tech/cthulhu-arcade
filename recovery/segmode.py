# ECC on the card either fixes a chunk completely or returns it with many errors, so the correct version of each
# chunk is the one that repeats byte-identical across reads. Take the most common exact version per card-aligned chunk.
import json,zlib,numpy as np,sys,collections
sys.path.insert(0,'.')
exec(open('coldcheck.py').read().split('for off in')[0])
SEG=int(sys.argv[1])
img=bytearray(open('p2_repaired3.img','rb').read())
for off in [1436077,2779456,2870657,2931813,2985079,3085553,102980502,103017904,103193788]:
    b=bl[off]; L=b['len']
    a0=((P2+off)//SEG)*SEG; a1=-(-(P2+off+L)//SEG)*SEG   # widen to whole chunks
    room=np.vstack([sl(raw,REG,a0,a1-a0)]+[o[a0-P2:a1-P2][None] for o in old]); c=sl(cold,CREG,a0,a1-a0)
    allr=np.vstack([room,c]); n=len(allr)
    out=bytearray(); weak=0; minrep=[]
    for s in range(0,a1-a0,SEG):
        cnt=collections.Counter(r[s:s+SEG].tobytes() for r in allr)
        v,k=cnt.most_common(1)[0]; out+=v; minrep.append(k)
        if k<2: weak+=1
    blk=out[P2+off-a0:P2+off-a0+L]
    good=ok(blk,b['usize'])
    if good: img[off:off+L]=blk
    print(off,'ino',b['ino'],'chunks',len(minrep),'chunks with no repeated version',weak,'lowest repeat count',min(minrep),'->','FIXED' if good else 'not yet')
open('p2_repaired4.img','wb').write(img)
