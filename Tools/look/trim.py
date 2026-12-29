# trim.py in.glb out.glb [drop]: lists small pieces that hang in the air, and with "drop" takes them out
import sys; sys.argv=[sys.argv[0]]+sys.argv[1:]; import json,struct,numpy as np
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from scipy.spatial import cKDTree
f=sys.argv[1]; d=bytearray(open(f,'rb').read()); n=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+n]); base=28+n
def acc(i):
    a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; t={5126:'f4',5123:'u2',5121:'u1',5125:'u4'}[a['componentType']]; k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]; o=base+v.get('byteOffset',0)+a.get('byteOffset',0); s=v.get('byteStride') or np.dtype(t).itemsize*k
    r=np.frombuffer(bytes(d[o:o+s*a['count']]),'u1').reshape(a['count'],s)[:,:np.dtype(t).itemsize*k]; return np.ascontiguousarray(r).view(t).reshape(a['count'],k),o,t
prims=[p for m in j['meshes'] for p in m['primitives']]; sets=[]
for pi,p in enumerate(prims):
    P=acc(p['attributes']['POSITION'])[0]; I=acc(p['indices'])[0].reshape(-1,3).astype('i8'); _,inv=np.unique(np.round(P*4000).astype('i8'),axis=0,return_inverse=True); inv=inv.ravel(); T=inv[I]; m=inv.max()+1
    L=connected_components(coo_matrix((np.ones(len(T)*2),(np.r_[T[:,0],T[:,1]],np.r_[T[:,1],T[:,2]])),shape=(m,m)),False)[1]; sets.append((P,I,L[T[:,0]]))
# points spread over every triangle, so that big flat ones count as near too
def pts(P,I): a,b,c=P[I[:,0]],P[I[:,1]],P[I[:,2]]; return np.concatenate([a*u+b*v+c*(1-u-v) for u in np.linspace(0,1,5) for v in np.linspace(0,1-u,5)])
A=[pts(P,I) for P,I,_ in sets]; ids=[np.tile(l,25)+pi*1000000 for pi,(_,_,l) in enumerate(sets)]; al=np.concatenate(A); idl=np.concatenate(ids); tree=cKDTree(al); bad={}
for pi,(P,I,l) in enumerate(sets):
    for c in np.unique(l):
        t=I[l==c]; q=P[t].reshape(-1,3); z=np.ptp(q,axis=0).max()
        if z>.09: continue
        s=q.mean(0); near=[k for k in tree.query_ball_point(s,z/2+.03) if idl[k]!=c+pi*1000000]
        if not near or min(np.linalg.norm(al[near]-s,axis=1))-z/2>.012:
            bad.setdefault(pi,[]).append(c); print(f.split('/')[-1],'loose',pi,c,'tris',len(t),'mid',s.round(3),'size',round(float(z),3))
if len(sys.argv)>3:
    keep={}
    for pi,(P,I,l) in enumerate(sets):
        for c in np.unique(l):
            q=P[I[l==c]].reshape(-1,3); q0=q.mean(0)
            if np.ptp(q,axis=0).max()<.06 and any(np.linalg.norm(q0-np.array(k))<.02 for k in eval(sys.argv[3])): keep.setdefault(pi,[]).append(c) # {part: [pieces]}
    for pi,cs in keep.items():
        P,I,l=sets[pi]; k=~np.isin(l,cs); a=prims[pi]['indices']; _,o,t=acc(a); new=I[k].astype(t).tobytes(); d[o:o+len(new)]=new; j['accessors'][a]['count']=int(k.sum()*3); j['accessors'][a].pop('min',0); j['accessors'][a].pop('max',0); print('took out',int((~k).sum()),'triangles')
    js=json.dumps(j,separators=(',',':')).encode(); js+=b' '*(-len(js)%4); b=bytes(d[base-8:]); out=struct.pack('<4sII',b'glTF',2,12+8+len(js)+len(b))+struct.pack('<I4s',len(js),b'JSON')+js+b; open(sys.argv[2],'wb').write(out)
