# For each still-bad block: bitwise vote over all 37 reads, then try every combination of the most uncertain bits.
import json,zlib,sys,itertools,numpy as np
sys.path.insert(0,'.')
P2=24576*512; MiB=1<<20; REG=[(13,3),(62,2),(109,2),(39,1)]
raw=np.fromfile('rereads_30x8MiB.bin',dtype=np.uint8).reshape(30,-1)
def region_reads(card_off,length):
    base=0
    for s,c in REG:
        if s*MiB<=card_off and card_off+length<=(s+c)*MiB:
            a=base+card_off-s*MiB; return [bytes(raw[i,a:a+length]) for i in range(30)]
        base+=c*MiB
bl={b['off']:b for b in json.load(open('blockmap.json'))}
old=[open('p2_read%d.img'%i,'rb').read() for i in range(1,8)]
img=bytearray(open('p2_repaired2.img','rb').read())
MAXBITS=int(sys.argv[1]); THR=float(sys.argv[2])
def ok(buf,usize):
    try: return len(zlib.decompress(bytes(buf)))==usize
    except zlib.error: return False
for off in [1436077,2779456,2870657,2931813,2985079,3085553,102712311,102980502,103017904,103193788]:
    b=bl[off]; L=b['len']
    vers=region_reads(P2+off,L)+[o[off:off+L] for o in old]; n=len(vers)
    R=np.frombuffer(b''.join(vers),dtype=np.uint8).reshape(n,L); bits=np.unpackbits(R,axis=1); ones=bits.sum(0)
    frac=np.minimum(ones,n-ones)/n
    cur=bytearray(np.packbits((ones*2>n).astype(np.uint8)).tobytes())
    unc=[int(i) for i in np.argsort(-frac) if frac[i]>=THR]
    if len(unc)>MAXBITS: print(off,'uncertain bits',len(unc),'too many, skipped',flush=True); continue
    found=False
    for mask in range(1<<len(unc)):
        t=bytearray(cur)
        for j,i in enumerate(unc):
            if mask>>j&1: t[i//8]^=1<<(7-i%8)
        if ok(t,b['usize']): found=True; img[off:off+L]=t; break
    print(off,'uncertain bits',len(unc),'FIXED' if found else 'no combination passed',flush=True)
open('p2_repaired3.img','wb').write(img)
