# Map the menu program's damaged blocks onto its ELF sections.
import json,zlib,struct
bl=json.load(open('blockmap.json')); img=open('p2_repaired5.img','rb').read()
bs=[b for b in bl if b['ino']==43]; BS=131072
firstbad={1436077:30291,2779456:69312,2870657:17023,2931813:5019}
f=bytearray(); bad=[]
for k,b in enumerate(bs):
    raw=img[b['off']:b['off']+b['len']]
    try: z=zlib.decompress(raw); assert len(z)==b['usize']; f+=z
    except Exception:
        d=zlib.decompressobj(); pre=d.decompress(raw[:firstbad[b['off']]])
        bad.append((k*BS+len(pre),(k+1)*BS)); f+=pre+b'\0'*(BS-len(pre))
print('file size',len(f))
e_shoff,=struct.unpack('<I',f[32:36]); e_shentsize,e_shnum,e_shstrndx=struct.unpack('<HHH',f[46:52])
sh=[struct.unpack('<IIIIIIIIII',f[e_shoff+i*40:e_shoff+i*40+40]) for i in range(e_shnum)]
strtab=sh[e_shstrndx]; so=strtab[4]
name=lambda o: f[so+o:f.index(b'\0',so+o)].decode()
for lo,hi in bad:
    hit=[(name(s[0]),hex(s[4]),s[5]) for s in sh if s[4]<hi and s[4]+s[5]>lo and s[1]!=8]
    print('damaged file bytes %d..%d (%d KB)'%(lo,hi,(hi-lo)//1024),'sections',hit)
for s in sh: print('  ',name(s[0]),'off',s[4],'size',s[5])
