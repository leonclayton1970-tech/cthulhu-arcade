# Walk squashfs data blocks in lockstep across several reads; at each block take any read whose block passes its zlib checksum.
import zlib,sys
H=(0x01,0x5e,0x9c,0xda); END=154645504
reads=[open(p,'rb').read() for p in sys.argv[1:]]
def blk(d,p):
    if d[p]==0x78 and d[p+1] in H:
        o=zlib.decompressobj()
        try:
            o.decompress(d[p:p+140000])
            if o.eof: return len(d[p:p+140000])-len(o.unused_data)
        except zlib.error: pass
    return None
p=96; good=0; unresolved=[]; out=bytearray(reads[0])
while p<END:
    hits=[(i,blk(d,p)) for i,d in enumerate(reads)]; hits=[(i,n) for i,n in hits if n]
    if hits:
        i,n=hits[0]; out[p:p+n]=reads[i][p:p+n]; good+=1; p+=n; continue
    # no read has a valid block here: record and resync on the next position where any read has a valid block
    q=p+1
    while q<END and not any(blk(d,q) for d in reads if d[q]==0x78): q+=1
    unresolved.append((p,q-p)); p=q
print('blocks recovered',good,'unresolved regions',len(unresolved), unresolved[:20])
open(sys.argv[1]+'.merged','wb').write(out) if not unresolved else None
