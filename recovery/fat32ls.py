# Minimal read-only FAT32 lister for a partition inside an image file: lists given directory paths (LFN aware).
import sys,struct
img,poff=sys.argv[1],int(sys.argv[2])*512; paths=sys.argv[3:]
f=open(img,'rb')
def rd(o,n): f.seek(poff+o); return f.read(n)
bs=rd(0,512); bps,spc,res,nf=struct.unpack('<HBHB',bs[11:17]); spf=struct.unpack('<I',bs[36:40])[0]; rootc=struct.unpack('<I',bs[44:48])[0]
fat_off=res*bps; data_off=(res+nf*spf)*bps; csz=bps*spc
def nxt(c): return struct.unpack('<I',rd(fat_off+4*c,4))[0]&0x0fffffff
def chain(c):
    out=[]
    while 2<=c<0x0ffffff8 and len(out)<10**7: out.append(c); c=nxt(c)
    return out
def ls(c):
    ents=[]; lfn=''
    for cl in chain(c):
        blk=rd(data_off+(cl-2)*csz,csz)
        for k in range(0,csz,32):
            e=blk[k:k+32]
            if e[0]==0: return ents
            if e[0]==0xe5: lfn=''; continue
            if e[11]==0x0f: lfn=e[1:11].decode('utf-16le','ignore')+e[14:26].decode('utf-16le','ignore')+e[28:32].decode('utf-16le','ignore')+lfn; continue
            name=(lfn.split('￿')[0].rstrip('\0') or (e[:8].decode('latin1').strip()+('.'+e[8:11].decode('latin1').strip() if e[8:11].strip() else '')))
            lfn=''
            if e[11]&0x08: continue
            cl0=(struct.unpack('<H',e[20:22])[0]<<16)|struct.unpack('<H',e[26:28])[0]; size=struct.unpack('<I',e[28:32])[0]
            ents.append((name,bool(e[11]&0x10),cl0,size))
    return ents
def walk(path):
    c=rootc
    for part in [p for p in path.split('/') if p]:
        m=[e for e in ls(c) if e[0].lower()==part.lower() and e[1]]
        if not m: return None
        c=m[0][2]
    return c
for p in paths:
    c=walk(p); print('==',p or '/')
    if c is None: print('  (not found)'); continue
    for name,isdir,cl,size in ls(c):
        if name in ('.','..'): continue
        print('  %s %12d %s'%('D' if isdir else 'F',size,name))
