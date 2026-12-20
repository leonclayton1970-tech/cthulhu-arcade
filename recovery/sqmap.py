# Parse a squashfs 4 (gzip) image's inode and fragment tables into an exact list of data blocks.
import struct,zlib,sys,math,json
def load(path):
    d=open(path,'rb').read()
    sb=struct.unpack('<IIIIIHHHHHHQqqqqqqq',d[:96])
    S=dict(zip('magic inodes mtime bs frags comp blog flags ids vmaj vmin root bytes_used id_t xattr_t inode_t dir_t frag_t exp_t'.split(),sb))
    return d,S
def meta(d,start,end):
    p=start; out=bytearray()
    while p<end:
        h=struct.unpack('<H',d[p:p+2])[0]; ln=h&0x7fff
        out+=d[p+2:p+2+ln] if h&0x8000 else zlib.decompress(d[p+2:p+2+ln]); p+=2+ln
    return bytes(out)
def blocks(path):
    d,S=load(path); bs=S['bs']
    it=meta(d,S['inode_t'],S['dir_t'])
    i=0; files=[]; n=0
    while i<len(it) and n<S['inodes']:
        t,mode,uid,gid,mt,ino=struct.unpack('<HHHHII',it[i:i+16]); i+=16; n+=1
        if t==1: i+=16
        elif t==2:
            extra,start,frag,off,size=struct.unpack("<IIIII",it[i:i+20]); i+=20  # vendor format: 4 extra bytes before blocks_start
            nb=size//bs if frag!=0xffffffff else math.ceil(size/bs)
            bl=struct.unpack('<%dI'%nb,it[i:i+4*nb]); i+=4*nb; files.append((ino,start,size,frag,bl))
        elif t==3: nl,ln=struct.unpack('<II',it[i:i+8]); i+=8+ln
        elif t in (4,5): i+=8
        elif t in (6,7): i+=4
        elif t==8:
            nl,fs,sbk,par,ic,off,xa=struct.unpack('<IIIIHHI',it[i:i+24]); i+=24
            for _ in range(ic): idx,st,sz=struct.unpack('<III',it[i:i+12]); i+=12+sz+1
        elif t==9:
            start,size,sparse,nl,frag,off,xa=struct.unpack('<QQQIIII',it[i:i+40]); i+=40
            nb=size//bs if frag!=0xffffffff else math.ceil(size/bs)
            bl=struct.unpack('<%dI'%nb,it[i:i+4*nb]); i+=4*nb; files.append((ino,start,size,frag,bl))
        elif t==10: nl,ln=struct.unpack('<II',it[i:i+8]); i+=8+ln+4
        elif t in (11,12): i+=12
        elif t in (13,14): i+=8
        else: raise SystemExit('unknown inode type %d at %d after %d inodes'%(t,i-16,n-1))
    out=[]
    for ino,start,size,frag,bl in files:
        p=start
        for k,w in enumerate(bl):
            ln=w&0xffffff; raw=bool(w&(1<<24))
            exp=bs if (k<len(bl)-1 or frag!=0xffffffff or size%bs==0) else size%bs
            if ln: out.append(dict(off=p,len=ln,raw=raw,usize=exp,ino=ino))
            p+=ln
    # fragment table
    nidx=math.ceil(S['frags']*16/8192)
    ptrs=struct.unpack('<%dQ'%nidx,d[S['frag_t']:S['frag_t']+8*nidx])
    ft=b''
    for q in ptrs:
        h=struct.unpack('<H',d[q:q+2])[0]; ln=h&0x7fff; ft+=d[q+2:q+2+ln] if h&0x8000 else zlib.decompress(d[q+2:q+2+ln])
    for f in range(S['frags']):
        st,sz,_=struct.unpack('<QII',ft[16*f:16*f+16]); ln=sz&0xffffff
        out.append(dict(off=st,len=ln,raw=bool(sz&(1<<24)),usize=None,ino='frag%d'%f))
    return S,n,i,len(it),sorted(out,key=lambda b:b['off'])
if __name__=='__main__':
    S,n,i,L,bl=blocks(sys.argv[1])
    print('inodes parsed',n,'of',S['inodes'],'consumed',i,'of',L,'bytes; blocks',len(bl),'raw',sum(b['raw'] for b in bl))
    # contiguity check
    p=96; gaps=0
    for b in bl:
        if b['off']!=p: gaps+=1
        p=max(p,b['off']+b['len'])
    print('data ends at',p,'inode table at',S['inode_t'],'discontinuities',gaps)
    json.dump(bl,open(sys.argv[2],'w'))
