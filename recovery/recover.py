# Chunk-mode recovery across every read collected so far. A chunk version counts as trusted when it repeats exactly;
# chunks with no repeat are searched over observed versions. A block is accepted only when zlib's check passes.
import json,zlib,numpy as np,sys,collections,itertools,glob
P2=24576*512; MiB=1<<20; SEG=512; MAXCOMB=int(sys.argv[1]) if len(sys.argv)>1 else 200000
bl={b['off']:b for b in json.load(open('blockmap.json'))}
def ok(buf,u):
    try: z=zlib.decompress(bytes(buf)); return u is None or len(z)==u
    except zlib.error: return False
# sources: (array of passes, list of (card_start,len) ranges in pass order)
srcs=[]
srcs.append((np.fromfile('rereads_30x8MiB.bin',dtype=np.uint8).reshape(30,-1),[(s*MiB,c*MiB) for s,c in [(13,3),(62,2),(109,2),(39,1)]]))
srcs.append((np.fromfile('coldreads_6x5MiB.bin',dtype=np.uint8).reshape(6,-1),[(s*MiB,c*MiB) for s,c in [(13,3),(109,2)]]))
R2=[(a,e-a) for a,e in json.load(open('cold2_ranges.json'))]
for f in sorted(glob.glob('cold2*.bin')):
    if f=='cold2_partial.bin': continue
    a=np.fromfile(f,dtype=np.uint8); srcs.append((a.reshape(-1,476160),R2))
olds=[np.frombuffer(open('p2_read%d.img'%i,'rb').read(),dtype=np.uint8) for i in range(1,8)]
def rows(a0,L):
    out=[]
    for arr,rg in srcs:
        base=0
        for s,l in rg:
            if s<=a0 and a0+L<=s+l: out.append(arr[:,base+a0-s:base+a0-s+L]); break
            base+=l
    out+=[o[a0-P2:a0-P2+L][None] for o in olds]
    return np.vstack(out)
img=bytearray(open('p2_repaired5.img','rb').read())
todo=[o for o in sorted(bl) if not bl[o]['raw'] and not ok(img[o:o+bl[o]['len']],bl[o]['usize'])]
print('blocks still bad before this pass',len(todo))
for off in todo:
    b=bl[off]; L=b['len']; a0=((P2+off)//SEG)*SEG; a1=-(-(P2+off+L)//SEG)*SEG
    allr=rows(a0,a1-a0); base=bytearray(); weak=[]
    for s in range(0,a1-a0,SEG):
        cnt=collections.Counter(r[s:s+SEG].tobytes() for r in allr); v,k=cnt.most_common(1)[0]; base+=v
        if k<2: weak.append((s,[x for x,_ in cnt.most_common()]))
    total=1
    for _,c in weak: total*=len(c)
    found=ok(base[P2+off-a0:P2+off-a0+L],b['usize'])
    if found: img[off:off+L]=base[P2+off-a0:P2+off-a0+L]
    elif total<=MAXCOMB:
        for combo in itertools.product(*[c for _,c in weak]):
            t=bytearray(base)
            for (s,_),v in zip(weak,combo): t[s:s+SEG]=v
            blk=t[P2+off-a0:P2+off-a0+L]
            if ok(blk,b['usize']): img[off:off+L]=blk; found=True; break
    print(off,'ino',b['ino'],'reads',len(allr),'unrepeated chunks',len(weak),'->','FIXED' if found else 'not yet',flush=True)
open('p2_repaired5.img','wb').write(img)
