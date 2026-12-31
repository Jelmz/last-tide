# reads the game's fighter file: joints, bind, movements. Z up, facing -Y, metres.
import json,struct,numpy as np
CT={5126:'<f4',5123:'<u2',5121:'u1',5125:'<u4'}; WD={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
Z=np.array([[1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1]],float)
class Glb:
    def __init__(s,path):
        b=open(path,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; s.g=g=json.loads(b[20:20+n]); s.bin=b[28+n:]
        s.joints=g['skins'][0]['joints']; s.name=[g['nodes'][i]['name'] for i in s.joints]; s.id={k:i for i,k in enumerate(s.name)}
        M=s.read(g['skins'][0]['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1).astype(float); s.bind=np.array([Z@np.linalg.inv(m) for m in M]); s.J=s.bind[:,:3,3].copy()
        par={c:i for i,x in enumerate(g['nodes']) for c in x.get('children',[])}; s.par=[s.joints.index(par[i]) if par.get(i) in s.joints else -1 for i in s.joints]; s.up=par
    def read(s,i):
        a=s.g['accessors'][i]; v=s.g['bufferViews'][a['bufferView']]; m=WD[a['type']]; return np.frombuffer(s.bin,CT[a['componentType']],a['count']*m,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,m).copy()
def quat(q): # x y z w -> 3x3
    x,y,z,w=(q/np.linalg.norm(q)); return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def locals_(G): # every joint's rest: (T,Q) against its parent, glTF space
    out=[]
    for i in G.joints: x=G.g['nodes'][i]; out.append((np.array(x.get('translation',[0,0,0]),float),np.array(x.get('rotation',[0,0,0,1]),float)))
    return out
def clip(G,name): return next(a for a in G.g['animations'] if a['name']==name)
def at(G,name,t,rest=None): # world matrices (z up) of every joint at a time
    rest=[(a.copy(),b.copy()) for a,b in (rest or locals_(G))]; a=clip(G,name); k={j:i for i,j in enumerate(G.joints)}
    for c in a['channels']:
        s=a['samplers'][c['sampler']]; ti=G.read(s['input'])[:,0]; v=G.read(s['output']).astype(float); i=np.searchsorted(ti,t).clip(1,len(ti)-1); f=np.clip((t-ti[i-1])/(ti[i]-ti[i-1]),0,1); p,q=v[i-1],v[i]; j=k[c['target']['node']]
        if c['target']['path']=='rotation': q=q if p@q>=0 else -q; r=p*(1-f)+q*f; rest[j]=(rest[j][0],r/np.linalg.norm(r))
        elif c['target']['path']=='translation': rest[j]=(p*(1-f)+q*f,rest[j][1])
    M=[None]*len(rest)
    def go(j):
        if M[j] is None: L=np.eye(4); L[:3,:3]=quat(rest[j][1]); L[:3,3]=rest[j][0]; M[j]=L if G.par[j]<0 else go(G.par[j])@L
        return M[j]
    return np.array([Z@go(j) for j in range(len(rest))])
def skin(v,J,W,M,bind):
    K=np.array([m@np.linalg.inv(b) for m,b in zip(M,bind)]); o=np.zeros((len(v),3))
    for c in range(J.shape[1]): q=K[J[:,c]]; o+=W[:,c,None]*(np.einsum('nij,nj->ni',q[:,:3,:3],v)+q[:,:3,3])
    return o

def more(G,extra): # further strands for cloth the old fighter did not wear: (name, joints, hangs from)
    for nm,n,up in extra or ():
        p=G.id[up]
        for j in range(n):
            nd=len(G.g['nodes']); k='%s_%d'%(nm,j); A=np.linalg.inv(Z@np.eye(4)); L=np.linalg.inv(np.linalg.inv(Z)@G.bind[p])@np.linalg.inv(Z); B=np.eye(4); B[:3,3]=G.bind[p][:3,3]
            m=L[:3,:3]; t=np.array([m[0,0]-m[1,1]-m[2,2],m[1,1]-m[0,0]-m[2,2],m[2,2]-m[0,0]-m[1,1],np.trace(m)]); K=np.array([[t[0],m[0,1]+m[1,0],m[0,2]+m[2,0],m[2,1]-m[1,2]],[0,t[1],m[1,2]+m[2,1],m[0,2]-m[2,0]],[0,0,t[2],m[1,0]-m[0,1]],[0,0,0,t[3]]]); K=(K+np.triu(K,1).T)/3; w,v=np.linalg.eigh(K); q=v[:,-1]
            G.g['nodes'].append(dict(name=k,translation=[0.,0.,0.],rotation=[float(x) for x in q])); G.g['nodes'][G.joints[p]].setdefault('children',[]).append(nd); G.joints.append(nd); G.name.append(k); G.id[k]=len(G.name)-1; G.par.append(p); G.bind=np.concatenate([G.bind,B[None]]); G.J=np.concatenate([G.J,B[None,:3,3]]); p=G.id[k]
    return G
