# Bit-level recovery: start from the per-bit majority over every read, then try flipping the least certain
# bits (fewest flips first). A candidate is accepted only if zlib inflates it and the adler32 and size match.
import sys,itertools,multiprocessing as mp; sys.path.insert(0,'.')
exec(open('recover.py').read().split("img=bytearray")[0])
TOPN=int(sys.argv[1]) if len(sys.argv)>1 else 40; KMAX=int(sys.argv[2]) if len(sys.argv)>2 else 4
only=[int(x) for x in sys.argv[3:]]
img=bytearray(open('p2_repaired5.img','rb').read())
G={}
def work(args):
    k,first=args; base,cand,u=G['base'],G['cand'],G['u']
    for rest in itertools.combinations(range(first+1,len(cand)),k-1):
        t=bytearray(base)
        for i in (first,)+rest: t[cand[i]>>3]^=0x80>>(cand[i]&7)
        if ok(t,u): return (first,)+rest
    return None
def init(b,c,u): G.update(base=b,cand=c,u=u)
if __name__=='__main__':
    todo=[o for o in sorted(bl) if not bl[o]['raw'] and not ok(img[o:o+bl[o]['len']],bl[o]['usize'])]
    if only: todo=[o for o in todo if o in only]
    for off in todo:
        b=bl[off]; L=b['len']; a0=((P2+off)//SEG)*SEG; a1=-(-(P2+off+L)//SEG)*SEG
        allr=rows(a0,a1-a0); base=bytearray(img[off:off+L]); scores=[]
        for s in range(0,a1-a0,SEG):
            ch=allr[:,s:s+SEG]; cnt=collections.Counter(r.tobytes() for r in ch)
            if cnt.most_common(1)[0][1]>=2: continue
            p=np.unpackbits(ch,axis=1).mean(0); maj=np.packbits(p>0.5).tobytes()
            for j in range(SEG):
                bo=a0+s+j-(P2+off)
                if 0<=bo<L: base[bo]=maj[j]
            for bit in np.nonzero((p>0.02)&(p<0.98))[0]:
                bo=a0+s+bit//8-(P2+off)
                if 0<=bo<L: scores.append((abs(p[bit]-0.5),bo*8+bit%8))
        scores.sort(); cand=[x for _,x in scores[:TOPN]]
        found=None
        if ok(base,b['usize']): found=()
        else:
            with mp.Pool(30,init,(bytes(base),cand,b['usize'])) as pool:
                for k in range(1,KMAX+1):
                    for r in pool.imap_unordered(work,[(k,f) for f in range(len(cand)-k+1)]):
                        if r is not None: found=r; pool.terminate(); break
                    if found is not None: break
                    print(off,'k',k,'no hit',flush=True)
        if found is not None:
            for i in found: base[cand[i]>>3]^=0x80>>(cand[i]&7)
            img[off:off+L]=base
            open('p2_repaired5.img','wb').write(img)
        print(off,'ino',b['ino'],'candidate bits',len(cand),'of',len(scores),'->','FIXED flips %s'%(len(found),) if found is not None else 'not yet',flush=True)
