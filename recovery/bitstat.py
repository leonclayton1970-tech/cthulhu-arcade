# Per-bit statistics for the chunks that never repeated: how many bits are ambiguous across all reads.
import sys; sys.path.insert(0,'.')
exec(open('recover.py').read().split("img=bytearray")[0])
import numpy as np
img=bytearray(open('p2_repaired5.img','rb').read())
todo=[o for o in sorted(bl) if not bl[o]['raw'] and not ok(img[o:o+bl[o]['len']],bl[o]['usize'])]
for off in todo:
    b=bl[off]; L=b['len']; a0=((P2+off)//SEG)*SEG; a1=-(-(P2+off+L)//SEG)*SEG
    allr=rows(a0,a1-a0)
    for s in range(0,a1-a0,SEG):
        ch=allr[:,s:s+SEG]
        if len(set(r.tobytes() for r in ch))<len(ch)-0: pass
        cnt=collections.Counter(r.tobytes() for r in ch)
        if cnt.most_common(1)[0][1]>=2: continue
        bits=np.unpackbits(ch,axis=1).astype(float); p=bits.mean(0)
        amb=((p>0.02)&(p<0.98)).sum(); close=((p>0.3)&(p<0.7)).sum()
        maj=(p>0.5); dist=[(np.unpackbits(r)!=maj).sum() for r in ch]
        print(off,'chunk@',a0+s,'card-in-block',(a0+s)-(P2+off),'bits flaky',amb,'near50%',close,'min/median dist to majority',min(dist),int(np.median(dist)))
