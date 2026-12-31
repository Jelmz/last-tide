# the same question the slimming step asks, for a finished shape
import sys,pickle; import bpy,numpy as np; from mathutils.bvhtree import BVHTree; from mathutils import Vector
P=pickle.load(open('/tmp/claude-0/s/971233067352/scratchpad/game/%s/low.pkl'%sys.argv[1],'rb'))['parts']; V=np.concatenate([p['v'] for p in P]); n=np.cumsum([0]+[len(p['v']) for p in P]); T=BVHTree.FromPolygons(V.tolist(),np.concatenate([p['f']+n[i] for i,p in enumerate(P)]).tolist()); rs=np.random.RandomState(3); d_=rs.randn(40,3); d_/=np.linalg.norm(d_,axis=1,keepdims=True); d_=d_[d_[:,2]>-.35]; d_=np.concatenate([d_,np.c_[np.cos(np.arange(12)*.5236),np.sin(np.arange(12)*.5236),np.full(12,.05)]]); print('pieces',len(P))
for p in P:
    a=p['v'][p['f']]; c=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]); ar=np.linalg.norm(c,axis=1)
    if ar.sum()*.5<.0015: continue
    o=[0,0]
    for x in rs.choice(len(ar),60,p=ar/ar.sum()):
        N=c[x]/(ar[x]+1e-12); m=a[x].mean(0)
        for k,sg in enumerate((1,-1)): o[k]+=sum(T.ray_cast(Vector(m+N*sg*4e-4),Vector(d),2.)[0] is None for d in d_ if d@N*sg>.05)
    if o[1]>o[0]*1.4+25: print(p['name'],round(float(ar.sum()*.5),3),'m2 open in front',o[0],'behind',o[1])
