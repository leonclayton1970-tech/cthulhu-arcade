# Compare the six cold reads with the 37 room-temperature reads for each still-bad block.
import json,zlib,numpy as np
P2=24576*512; MiB=1<<20
cold=np.fromfile('coldreads_6x5MiB.bin',dtype=np.uint8).reshape(6,-1)
CREG=[(13,3),(109,2)]
raw=np.fromfile('rereads_30x8MiB.bin',dtype=np.uint8).reshape(30,-1); REG=[(13,3),(62,2),(109,2),(39,1)]
def sl(arr,regs,card_off,L):
    base=0
    for s,c in regs:
        if s*MiB<=card_off and card_off+L<=(s+c)*MiB:
            a=base+card_off-s*MiB; return arr[:,a:a+L]
        base+=c*MiB
bl={b['off']:b for b in json.load(open('blockmap.json'))}
old=[np.frombuffer(open('p2_read%d.img'%i,'rb').read(),dtype=np.uint8) for i in range(1,8)]
def ok(buf,u):
    try: return len(zlib.decompress(bytes(buf)))==u
    except zlib.error: return False
for off in [1436077,2779456,2870657,2931813,2985079,3085553,102712311,102980502,103017904,103193788]:
    b=bl[off]; L=b['len']
    room=np.vstack([sl(raw,REG,P2+off,L)]+[o[off:off+L][None] for o in old])
    c=sl(cold,CREG,P2+off,L)
    rb=np.unpackbits(room,axis=1).mean(0); cb=np.unpackbits(c,axis=1).mean(0)
    rmaj=rb>0.5; cmaj=cb>0.5
    unstable_room=int(((rb>0)&(rb<1)).sum()); unstable_cold=int(((cb>0)&(cb<1)).sum())
    flipped=int((rmaj!=cmaj).sum())
    passes=sum(ok(r.tobytes(),b['usize']) for r in c)
    # combined vote, all 43 reads
    allr=np.vstack([room,c]); vote=np.packbits((np.unpackbits(allr,axis=1).mean(0)>0.5).astype(np.uint8))
    cvote=np.packbits(cmaj.astype(np.uint8))
    print(off,'ino',b['ino'],'unstable bits room',unstable_room,'cold',unstable_cold,'majority differs on',flipped,
          'cold reads passing',passes,'cold vote ok',ok(cvote.tobytes(),b['usize']),'all-43 vote ok',ok(vote.tobytes(),b['usize']))
