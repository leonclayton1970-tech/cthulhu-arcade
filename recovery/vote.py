# Bitwise majority vote across N reads of the same region; reports how contested each bit position was.
import numpy as np, sys
paths=sys.argv[2:]; out=sys.argv[1]
R=np.stack([np.fromfile(p,dtype=np.uint8) for p in paths]); n=len(paths)
bits=np.unpackbits(R,axis=1)                  # n x (8*len)
ones=bits.sum(axis=0,dtype=np.int16)
maj=(ones*2>n).astype(np.uint8)
tie=(ones*2==n)
dis=(ones!=0)&(ones!=n)
print('reads',n,'bytes',R.shape[1],'bits disputed',int(dis.sum()),'ties',int(tie.sum()))
hist=np.bincount(np.minimum(ones[dis],n-ones[dis]),minlength=n//2+1); print('minority size histogram',hist.tolist())
np.packbits(maj).tofile(out)
# how many reads deviate from the vote, per read
for p,row in zip(paths,R): print(p,'bytes differing from vote',int((row!=np.packbits(maj)).sum()))
