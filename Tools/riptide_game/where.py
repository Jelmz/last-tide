import sys; sys.argv=['x']; exec(open('/tmp/claude-0/s/971233067352/scratchpad/game/moves.py').read().split("for a in B[0].g['animations']")[0])
import pickle; P=pickle.load(open(D+'rt/low.pkl','rb'))['parts']; C=np.load(D+'rt/uv.npz'); own=np.concatenate([[i]*len(p['f']) for i,p in enumerate(P)]); F=B[4]
from collections import Counter
for nm,ts in (('tele',np.linspace(0,.63,9)),('slice',np.linspace(0,.6,9)),('die',np.linspace(0,1.1,9)),('vault',np.linspace(0,.83,9))):
    c=Counter(); w={}
    for t in ts:
        M=at(B[0],nm,t); v=skin(B[1],B[2],B[3],M,B[0].bind); l=np.linalg.norm(v[F]-v[np.roll(F,-1,1)],axis=2); l0=np.linalg.norm(B[1][F]-B[1][np.roll(F,-1,1)],axis=2); s=(l-l0).max(1)
        for i in np.where(s>.04)[0]: k=P[own[i]]['name']; c[k]+=1; w[k]=max(w.get(k,0),s[i])
    print(nm,[(k,n,round(float(w[k]),3)) for k,n in c.most_common(12)])
