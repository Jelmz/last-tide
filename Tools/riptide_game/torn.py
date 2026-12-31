import sys; OA=sys.argv[:]; WHO,GL=sys.argv[1:3]; mv=sys.argv[3].split(','); sys.argv=['x',GL]; exec(open('/tmp/claude-0/s/971233067352/scratchpad/game/moves.py').read().split("e=np.unique")[0])
SW='sw' in OA
import pickle; from collections import Counter; P=pickle.load(open(D+WHO+'/low.pkl','rb'))['parts']; own=np.concatenate([[i]*len(p.get('lf',p['f'])) for i,p in enumerate(P)]); F=B[4]; print(len(own),len(F))
for nm in mv:
    c=Counter(); w={}; T=max(float(B[0].read(s['input']).max()) for a in B[0].g['animations'] if a['name']==nm for s in a['samplers'])
    for t in np.linspace(0,T,4 if SW else 9):
        v=skin(B[1],B[2],B[3],__import__('swing').swung(B[0],nm,t) if SW else at(B[0],nm,t),B[0].bind); l=np.linalg.norm(v[F]-v[np.roll(F,-1,1)],axis=2); l0=np.linalg.norm(B[1][F]-B[1][np.roll(F,-1,1)],axis=2); s=(l-l0).max(1)
        for i in np.where(s>.04)[0]: k=P[own[i]]['name'] if len(own)==len(F) else '?'; c[k]+=1; w[k]=max(w.get(k,0),s[i])
    print(nm,[(k,n,round(float(w[k]),3)) for k,n in c.most_common(9)])
