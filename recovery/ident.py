# Identify the damaged files: magic, SONAME/version strings, and how much of each bad block inflates before the error.
import sys,json,zlib,re; sys.path.insert(0,'.')
bl=json.load(open('blockmap.json')); img=open('p2_repaired5.img','rb').read()
def ok(b,u):
    try: return len(zlib.decompress(b))==u
    except zlib.error: return False
for ino in (43,819,821):
    bs=[b for b in bl if b['ino']==ino]; data=b''
    for b in bs[:3]: data+=zlib.decompress(img[b['off']:b['off']+b['len']]) if ok(img[b['off']:b['off']+b['len']],b['usize']) else b''
    s=sorted(set(m.decode() for m in re.findall(rb'[\x20-\x7e]{6,}',data)))
    print('ino',ino,'magic',data[:20].hex(),'blocks',len(bs))
    print('  strings',[x for x in s if re.search(r'\.so|retro|version|GLIBC_2|lib[a-z]+|core|mame|fba|neo',x,re.I)][:40])
    for k,b in enumerate(bs):
        raw=img[b['off']:b['off']+b['len']]
        if ok(raw,b['usize']): continue
        d=zlib.decompressobj(); got=b''
        for n in range(0,len(raw),64):
            try: got+=d.decompress(raw[n:n+64])
            except zlib.error as e: print('  block',k,'of',len(bs),'off',b['off'],'clen',b['len'],'error after input',n,'output good up to',len(got),'of',b['usize'],e); break
        else: print('  block',k,'off',b['off'],'no inflate error, output',len(got),'(fails on adler/size)')
