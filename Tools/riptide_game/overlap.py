# do any two pieces share a spot on the paint sheet?
import sys,pickle,numpy as np; from collections import Counter
from PIL import Image,ImageDraw
for W in sys.argv[1:]:
    P=pickle.load(open('/tmp/claude-0/s/971233067352/scratchpad/game/%s/low.pkl'%W,'rb'))['parts']; U=np.load('/tmp/claude-0/s/971233067352/scratchpad/game/%s/uv.npz'%W)['uv'].reshape(-1,3,2); own=np.concatenate([[i]*len(p['f']) for i,p in enumerate(P)])
    if len(own)!=len(U): print(W,'sheet and shape differ',len(own),len(U)); continue
    S=2048; hits=np.zeros(S*S,'u1'); ow=np.full(S*S,-1); c=Counter(); same=0; over=0
    a,b,d=U[:,0]*S,U[:,1]*S,U[:,2]*S; lo=np.floor(np.minimum(np.minimum(a,b),d)-.5).astype(int); hi=np.ceil(np.maximum(np.maximum(a,b),d)-.5).astype(int); D=(b[:,0]-a[:,0])*(d[:,1]-a[:,1])-(b[:,1]-a[:,1])*(d[:,0]-a[:,0])
    for i in range(len(U)):
        if abs(D[i])<1e-9: continue
        x,y=np.meshgrid(np.arange(lo[i,0],hi[i,0]+1),np.arange(lo[i,1],hi[i,1]+1)); X,Y=x.ravel()+.5,y.ravel()+.5
        u=((b[i,0]-X)*(d[i,1]-Y)-(b[i,1]-Y)*(d[i,0]-X))/D[i]; v=((d[i,0]-X)*(a[i,1]-Y)-(d[i,1]-Y)*(a[i,0]-X))/D[i]; k=(u>1e-3)&(v>1e-3)&(1-u-v>1e-3)&(X>0)&(X<S)&(Y>0)&(Y<S); q=(y.ravel()*S+x.ravel())[k]
        z=q[hits[q]>0]; over+=len(z)
        if len(z): [c.update([tuple(sorted((P[own[i]]['name'],P[o]['name'])))]) for o in ow[z][:1]]
        hits[q]+=1; ow[q]=own[i]
    print(W,'covered',round(float((hits>0).mean()),3),'shared spots',over,c.most_common(8))
