# Decode the sunxi script.bin (FEX) from the BOOT partition of card.img, read-only. Prints sections with gpio entries.
import struct,sys
f=open('card.img','rb'); f.seek(4096*512); boot=f.read(20480*512)
p=boot.find(b'product'+b'\0'*25); h=p-16
ns,=struct.unpack('<I',boot[h:h+4]); s=boot[h:]
w=lambda o: struct.unpack('<I',s[4*o:4*o+4])[0]
out=[]
for i in range(ns):
    e=16+i*40; name=s[e:e+32].split(b'\0')[0].decode(); cnt,off=struct.unpack('<II',s[e+32:e+40])
    lines=[]
    for j in range(cnt):
        q=off*4+j*40; en=s[q:q+32].split(b'\0')[0].decode(); eo,pat=struct.unpack('<II',s[q+32:q+40]); t=pat>>16; nw=pat&0xffff
        if t==1: v=w(eo)
        elif t==2: v=s[eo*4:eo*4+nw*4].split(b'\0')[0].decode(errors='replace')
        elif t==4:
            port,num,mul,pull,drv,dat=struct.unpack('<6i',s[eo*4:eo*4+24]); v='P%s%02d<%d><%d><%d><%d>'%(chr(64+port),num,mul,pull,drv,dat)
        else: v='?'
        lines.append('%s = %s'%(en,v))
    out.append((name,lines))
for n,l in out:
    print('[%s]'%n); [print('  '+x) for x in l]
