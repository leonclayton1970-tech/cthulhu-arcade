# Like segmode.py, but for chunks where no version repeats, try every combination of the observed versions.
import json,zlib,numpy as np,sys,collections,itertools
sys.path.insert(0,'.')
exec(open('coldcheck.py').read().split('for off in')[0])
SEG=512; MAXCOMB=int(sys.argv[1]); src=sys.argv[2]; dst=sys.argv[3]
img=bytearray(open(src,'rb').read())
extra=[np.fromfile(p,dtype=np.uint8).reshape(-1,5*MiB) for p in sys.argv[4:]]   # further cold read files, same 13:3,109:2 layout
todo=[o for o in [1436077,2779456,2870657,2931813,2985079,3085553,102712311,102980502,103017904,103193788] if not ok(img[o:o+bl[o]['len']],bl[o]['usize'])]
for off in todo:
    b=bl[off]; L=b['len']
    a0=((P2+off)//SEG)*SEG; a1=-(-(P2+off+L)//SEG)*SEG
    rows=[sl(raw,REG,a0,a1-a0)]+[o[a0-P2:a1-P2][None] for o in old]+[sl(cold,CREG,a0,a1-a0)]+[sl(e,CREG,a0,a1-a0) for e in extra]
    allr=np.vstack(rows)
    base=bytearray(); weak=[]
    for s in range(0,a1-a0,SEG):
        cnt=collections.Counter(r[s:s+SEG].tobytes() for r in allr)
        v,k=cnt.most_common(1)[0]; base+=v
        if k<2: weak.append((s,[x for x,_ in cnt.most_common()]))
    total=1
    for _,c in weak: total*=len(c)
    found=False
    if total<=MAXCOMB:
        for combo in itertools.product(*[c for _,c in weak]):
            t=bytearray(base)
            for (s,_),v in zip(weak,combo): t[s:s+SEG]=v
            blk=t[P2+off-a0:P2+off-a0+L]
            if ok(blk,b['usize']): img[off:off+L]=blk; found=True; break
    print(off,'ino',b['ino'],'reads',len(allr),'unrepeated chunks',len(weak),'combinations',total,'->','FIXED' if found else ('not found' if total<=MAXCOMB else 'too many'),flush=True)
open(dst,'wb').write(img)
