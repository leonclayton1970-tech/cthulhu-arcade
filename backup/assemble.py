#!/usr/bin/python3
"""Turn a capture (head.bin + p1.raw.zst from capture.sh) into a sparse raw partition file (checked with e2fsck),
then into one gzip-compressed card image with its SHA-256.

Run with the venv that has zstandard (https://python-zstandard.readthedocs.io/): .venv-backup/bin/python backup/assemble.py DIR OUT.img.gz
The image is head.bin (first 4 MiB: MBR and U-Boot) followed by partition 1, exactly as on the card up to the end
of the partition; the card's last ~323 MB after the partition is unused and not included.
"""
import hashlib, os, subprocess, sys
import zstandard

CHUNK = 1 << 20


def unpack(src, dst):
    """Decompress to a sparse file: all-zero chunks become holes, so 31 GB of mostly free space takes little disk."""
    zero = bytes(CHUNK)
    total = 0
    with open(src, 'rb') as f, open(dst, 'wb') as o:
        r = zstandard.ZstdDecompressor().stream_reader(f, read_size=1 << 22)
        while True:
            buf = bytearray()
            while len(buf) < CHUNK:
                b = r.read(CHUNK - len(buf))
                if not b:
                    break
                buf += b
            if not buf:
                break
            if buf == zero[:len(buf)]:
                o.seek(len(buf), 1)
            else:
                o.write(buf)
            total += len(buf)
        o.truncate(total)
    return total


def main():
    d, out = sys.argv[1], sys.argv[2]
    raw = os.path.join(d, 'p1.raw')
    n = unpack(os.path.join(d, 'p1.raw.zst'), raw)
    print('partition', n, 'bytes')
    fsck = subprocess.run(['/usr/sbin/e2fsck', '-fn', raw], capture_output=True, text=True)
    print(fsck.stdout.strip().splitlines()[-1] if fsck.stdout.strip() else '', '| e2fsck exit', fsck.returncode)
    if fsck.returncode != 0:
        print(fsck.stdout, fsck.stderr)
        sys.exit('filesystem check failed; image not made')
    head = os.path.join(d, 'head.bin')
    if os.path.getsize(head) != 8192 * 512:
        sys.exit('head.bin is not 4 MiB')
    h = hashlib.sha256()
    length = 0
    gz = subprocess.Popen(['pigz', '-1', '-c'], stdin=subprocess.PIPE, stdout=open(out + '.part', 'wb'))
    for path in (head, raw):
        with open(path, 'rb') as f:
            while True:
                b = f.read(1 << 22)
                if not b:
                    break
                h.update(b)
                gz.stdin.write(b)
                length += len(b)
    gz.stdin.close()
    if gz.wait() != 0:
        sys.exit('pigz failed')
    os.replace(out + '.part', out)
    digest = h.hexdigest()
    with open(os.path.join(d, 'image.sha256'), 'w') as f:
        f.write(f'{digest}  {length}\n')
    print('image', length, 'bytes, sha256', digest, '->', out, os.path.getsize(out), 'bytes compressed')


if __name__ == '__main__':
    main()
