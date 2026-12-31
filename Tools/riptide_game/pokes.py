# which pieces come through the cloak, seen from behind, move by move, with the game's cloth running
import sys; WHO,GL,COVER=sys.argv[1:4]; mv=[x.split(':') for x in sys.argv[4].split(',')]; sys.path[:0]=['/tmp/claude-0/s/971233067352/scratchpad/game']
import bpy,pickle,numpy as np; from mathutils.bvhtree import BVHTree; from mathutils import Vector; from collections import Counter; from glbread import *; from swing import swung
D='/tmp/claude-0/s/971233067352/scratchpad/game/'; G=Glb(D+GL+'.glb'); P=pickle.load(open(D+WHO+'/low.pkl','rb'))['parts']
v=np.concatenate([p['v'] for p in P]); w=np.concatenate([p['w'] for p in P]); n=np.cumsum([0]+[len(p['v']) for p in P]); f=np.concatenate([p['f']+n[i] for i,p in enumerate(P)]); own=np.concatenate([[i]*len(p['f']) for i,p in enumerate(P)]); C=[i for i,p in enumerate(P) if p['name'] in COVER.split('+')]
for nm,t in mv:
    M=swung(G,nm,float(t)); K=np.array([m@np.linalg.inv(b) for m,b in zip(M,G.bind)]); q=np.einsum('ij,jab,ib->ia',w,K[:,:3,:3],v)+w@K[:,:3,3]; T=BVHTree.FromPolygons(q.tolist(),f.tolist()); X=BVHTree.FromPolygons(q.tolist(),f[np.isin(own,C)].tolist()); c=Counter(); far=Counter(); tot=0
    for x in np.linspace(-.55,.55,56):
        for z in np.linspace(.05,1.5,74):
            o=Vector((x,3,z)); a=T.ray_cast(o,Vector((0,-1,0))); 
            if a[0] is None: continue
            b=X.ray_cast(o,Vector((0,-1,0)))
            if b[0] is None: continue
            tot+=1; i=own[a[2]]
            if i not in C and b[3]-a[3]<.25: k=P[i]['name']; c[k]+=1; far[k]=max(far[k],round(b[3]-a[3],3))
    print(nm,t,'covered',tot,[(k,m,far[k]) for k,m in c.most_common(6)])
