import zlib,sys,collections
def check(path):
    d=open(path,'rb').read(); end=154645504; p=96; H=(0x01,0x5e,0x9c,0xda); prev=True; ok=0; bad=[]
    while p<end:
        n=None
        if d[p]==0x78 and d[p+1] in H:
            o=zlib.decompressobj()
            try:
                o.decompress(d[p:p+140000])
                if o.eof: n=len(d[p:p+140000])-len(o.unused_data)
            except zlib.error: pass
        if n: ok+=1; p+=n; prev=True; continue
        if prev: bad.append(p)
        prev=False; q=p+1
        while q<end and not (d[q]==0x78 and d[q+1] in H): q+=1
        p=q
    return d,ok,bad
a,oka,ba=check(sys.argv[1]); b,okb,bb=check(sys.argv[2])
print('read1 ok blocks',oka,'boundary failures',len(ba)); print('read2 ok blocks',okb,'boundary failures',len(bb))
x=collections.Counter(); n=0
for i,(u,v) in enumerate(zip(a,b)):
    if u!=v: n+=1; x[bin(u^v).count('1')]+=1
print('differing bytes',n,'bits flipped per byte',dict(x))
xb=collections.Counter()
for i,(u,v) in enumerate(zip(a,b)):
    if u!=v: xb[u^v]+=1
print('commonest xor values',[(hex(k),v) for k,v in xb.most_common(8)])
