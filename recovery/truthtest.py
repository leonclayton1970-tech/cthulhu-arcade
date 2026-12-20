# Ground-truth test: on chunks where the clean version did turn up a few times, how far is the majority of the
# failed reads from the truth, and are the wrong bits flaky (detectable) or stuck (invisible to voting)?
import sys; sys.path.insert(0,'.')
exec(open('recover.py').read().split("img=bytearray")[0])
n=0
for s,l in R2:
    allr=rows(s,l)
    for c in range(0,l,SEG):
        ch=allr[:,c:c+SEG]; cnt=collections.Counter(r.tobytes() for r in ch); v,k=cnt.most_common(1)[0]
        if not (2<=k<=40) or len(cnt)<50: continue
        good=np.frombuffer(v,dtype=np.uint8); bad=np.array([r for r in ch if r.tobytes()!=v])
        p=np.unpackbits(bad,axis=1).mean(0); tb=np.unpackbits(good).astype(bool)
        wrong=(p>0.5)!=tb; flaky=(p>0.02)&(p<0.98)
        per=[(np.unpackbits(r).astype(bool)!=tb).sum() for r in bad]
        print('chunk',s+c,'clean reads',k,'failed',len(bad),'| failed read errors min/median',min(per),int(np.median(per)),
              '| majority wrong bits',wrong.sum(),'of which stuck',(wrong&~flaky).sum(),'| flaky bits',flaky.sum())
        n+=1
        if n>=12: raise SystemExit
