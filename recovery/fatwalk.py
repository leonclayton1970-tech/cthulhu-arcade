# Read-only recursive FAT32 walk of a partition inside an image: prints path<TAB>size<TAB>first cluster for every file.
# Also offers extract(path) for scripts that import it. Never writes to the image.
import sys, struct
class Fat:
    def __init__(s, img, poff_bytes):
        s.f = open(img, 'rb'); s.poff = poff_bytes
        bs = s.rd(0, 512)
        bps, spc, res, nf = struct.unpack('<HBHB', bs[11:17])
        spf = struct.unpack('<I', bs[36:40])[0]; s.rootc = struct.unpack('<I', bs[44:48])[0]
        s.fat_off = res * bps; s.data_off = (res + nf * spf) * bps; s.csz = bps * spc
        s.f.seek(s.poff + s.fat_off); s.fat = s.f.read(spf * bps)
    def rd(s, o, n): s.f.seek(s.poff + o); return s.f.read(n)
    def nxt(s, c): return struct.unpack_from('<I', s.fat, 4 * c)[0] & 0x0fffffff
    def chain(s, c):
        out = []
        while 2 <= c < 0x0ffffff8 and len(out) < 10**7: out.append(c); c = s.nxt(c)
        return out
    def ls(s, c):
        ents = []; lfn = ''
        for cl in s.chain(c):
            blk = s.rd(s.data_off + (cl - 2) * s.csz, s.csz)
            for k in range(0, s.csz, 32):
                e = blk[k:k + 32]
                if e[0] == 0: return ents
                if e[0] == 0xe5: lfn = ''; continue
                if e[11] == 0x0f:
                    lfn = (e[1:11] + e[14:26] + e[28:32]).decode('utf-16le', 'ignore') + lfn; continue
                name = lfn.split('￿')[0].split('\0')[0] or (e[:8].decode('latin1').strip() + ('.' + e[8:11].decode('latin1').strip() if e[8:11].strip() else ''))
                lfn = ''
                if e[11] & 0x08: continue
                cl0 = (struct.unpack('<H', e[20:22])[0] << 16) | struct.unpack('<H', e[26:28])[0]
                ents.append((name, bool(e[11] & 0x10), cl0, struct.unpack('<I', e[28:32])[0]))
        return ents
    def walk(s, c=None, prefix=''):
        for name, isdir, cl, size in s.ls(s.rootc if c is None else c):
            if name in ('.', '..'): continue
            p = prefix + '/' + name
            if isdir: yield from s.walk(cl, p)
            else: yield p, size, cl
    def read(s, cl, size):
        out = bytearray()
        for c in s.chain(cl):
            out += s.rd(s.data_off + (c - 2) * s.csz, s.csz)
            if len(out) >= size: break
        return bytes(out[:size])
if __name__ == '__main__':
    fs = Fat(sys.argv[1], int(sys.argv[2]))
    for p, size, cl in fs.walk(): print(f'{p}\t{size}\t{cl}')
