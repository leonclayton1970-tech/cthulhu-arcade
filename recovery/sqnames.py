# Map inode numbers to names by walking the directory table (vendor dir entries use the standard name layout).
import sys,struct; sys.path.insert(0,'.')
import sqmap
d,S=sqmap.load(sys.argv[1])
it=sqmap.meta(d,S['inode_t'],S['dir_t'])
# metadata block start offsets (compressed position -> uncompressed position) for inode and dir tables
def blockmap(start,end):
    p=start; u=0; m={}
    while p<end:
        h=struct.unpack('<H',d[p:p+2])[0]; ln=h&0x7fff; m[p-start]=u
        import zlib; u+=len(d[p+2:p+2+ln]) if h&0x8000 else len(zlib.decompress(d[p+2:p+2+ln])); p+=2+ln
    return m
im=blockmap(S['inode_t'],S['dir_t'])
dt=sqmap.meta(d,S['dir_t'],S['frag_t']-0)  # may include trailing non-dir metadata; harmless for lookups
# inode number at each uncompressed inode-table position
pos2ino={}; i=0
import math
bs=S['bs']
while i<len(it):
    t=struct.unpack('<H',it[i:i+2])[0]; ino=struct.unpack('<I',it[i+12:i+16])[0]; pos2ino[i]=ino; j=i+16
    if t==1: j+=16
    elif t==2:
        _,st,fr,off,sz=struct.unpack('<IIIII',it[j:j+20]); j+=20; nb=sz//bs if fr!=0xffffffff else math.ceil(sz/bs); j+=4*nb
    elif t==3: nl,ln=struct.unpack('<II',it[j:j+8]); j+=8+ln
    elif t in (4,5): j+=8
    elif t in (6,7): j+=4
    elif t==8:
        nl,fs,sbk,par,ic,off,xa=struct.unpack('<IIIIHHI',it[j:j+24]); j+=24
        for _ in range(ic): idx,s2,sz=struct.unpack('<III',it[j:j+12]); j+=12+sz+1
    elif t==9:
        st,sz,sp,nl,fr,off,xa=struct.unpack('<QQQIIII',it[j:j+40]); j+=40; nb=sz//bs if fr!=0xffffffff else math.ceil(sz/bs); j+=4*nb
    elif t==10: nl,ln=struct.unpack('<II',it[j:j+8]); j+=8+ln+4
    else: break
    i=j
# scan dir table for entries: header(count,start,inode) then entries(offset u16, inode_delta s16, type u16, size u16, name)
names={}; j=0
while j+12<len(dt):
    cnt,start,base=struct.unpack('<IIi',dt[j:j+12])
    if cnt>255 or start not in im: j+=1; continue
    k=j+12; ok=True; ents=[]
    for _ in range(cnt+1):
        if k+8>len(dt): ok=False; break
        off,dlt,t,sz=struct.unpack('<HhHH',dt[k:k+8]); nm=dt[k+8:k+9+sz]
        if t<1 or t>7 or not all(32<c<127 for c in nm): ok=False; break
        ents.append((im[start]+off,nm.decode(),t)); k+=9+sz
    if ok and ents:
        for p,nm,t in ents:
            if p in pos2ino: names.setdefault(pos2ino[p],nm)
        j=k
    else: j+=1
for want in map(int,sys.argv[2:]): print(want, names.get(want,'?'))
