# Repair squashfs blocks that fail in every read: bitwise vote over many reads, then a checksum-guided search
# over the most contested bits. A block counts as fixed only when zlib's adler32 check passes and the output length is right.
import json,zlib,sys,itertools,numpy as np
P2=24576*512                                   # card byte offset of the squashfs partition
MiB=1<<20; REG=[(13,3),(62,2),(109,2),(39,1)]  # (start MiB, MiB) per pass, as read
raw=np.fromfile('rereads_30x8MiB.bin',dtype=np.uint8).reshape(30,-1)
def region_reads(card_off,length):
    out=[]
    base=0
    for s,c in REG:
        if s*MiB<=card_off and card_off+length<=(s+c)*MiB:
            a=base+card_off-s*MiB; out=[bytes(raw[i,a:a+length]) for i in range(30)]; break
        base+=c*MiB
    return out
bl={b['off']:b for b in json.load(open('blockmap.json'))}
old=[open('p2_read%d.img'%i,'rb').read() for i in range(1,8)]
img=bytearray(open('p2_repaired.img','rb').read())
def ok(buf,usize):
    try: u=zlib.decompress(bytes(buf)); return usize is None or len(u)==usize
    except zlib.error: return False
def progress(buf):
    o=zlib.decompressobj(); n=0
    for c in range(0,len(buf),128):
        try: o.decompress(bytes(buf[c:c+128]))
        except zlib.error: return c
    return len(buf)+(0 if o.eof else -1)
bad=[int(x) for x in sys.argv[1:]]
for off in bad:
    b=bl[off]; L=b['len']
    vers=region_reads(P2+off,L)+[o[off:off+L] for o in old]
    hit=next((v for v in vers if ok(v,b['usize'])),None)
    how='single read'
    if hit is None:
        R=np.frombuffer(b''.join(vers),dtype=np.uint8).reshape(len(vers),L)
        bits=np.unpackbits(R,axis=1); ones=bits.sum(0); n=len(vers)
        vote=(ones*2>n).astype(np.uint8); cur=bytearray(np.packbits(vote).tobytes())
        frac=np.minimum(ones,n-ones)/n           # 0 = unanimous, 0.5 = coin flip
        cand=np.argsort(-frac); cand=cand[frac[cand]>0]
        how='vote'
        if not ok(cur,b['usize']):
            how='guided'
            # greedy: flip single contested bits that move the failure point forward, then try pairs of the most contested
            improved=True; best=progress(cur)
            while improved and not ok(cur,b['usize']):
                improved=False
                window=[i for i in cand if i//8<best+64][:400]
                for i in window:
                    cur[i//8]^=1<<(7-i%8); p=progress(cur)
                    if ok(cur,b['usize']): improved=True; break
                    if p>best: best=p; improved=True; break
                    cur[i//8]^=1<<(7-i%8)
            if not ok(cur,b['usize']):
                top=list(cand[:22])
                for k in (1,2,3):
                    found=False
                    for combo in itertools.combinations(top,k):
                        for i in combo: cur[i//8]^=1<<(7-i%8)
                        if ok(cur,b['usize']): found=True; break
                        for i in combo: cur[i//8]^=1<<(7-i%8)
                    if found: break
        hit=cur if ok(cur,b['usize']) else None
        if hit is None: how='UNFIXED (contested bits %d, coin-flip bits %d)'%(int((frac>0).sum()),int((frac>=0.4).sum()))
    if hit is not None: img[off:off+L]=hit
    print(off,'inode',b['ino'],'->',how,flush=True)
open('p2_repaired2.img','wb').write(img)
