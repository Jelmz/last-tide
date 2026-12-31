# From the full model to something a match can hold: fewer triangles, nothing nobody sees, every point tied to the game's joints.
import sys; sys.path[:0]=['/tmp/claude-0/s/971233067352/scratchpad/game/rt','/tmp/claude-0/s/971233067352/scratchpad/game']
from kit import *; from glbread import Glb; import pickle,time,random; from scipy.spatial import cKDTree; from mathutils.bvhtree import BVHTree; from mathutils import Vector
from rig import BONES
T0=time.time(); say=lambda *a:print(*a,round(time.time()-T0,1),flush=True)
R='/tmp/claude-0/s/971233067352/scratchpad/game/rt/'; BUDGET=int(next((a[7:] for a in sys.argv if a.startswith('budget=')),95000))
G=Glb('/tmp/claude-0/s/971233067352/scratchpad/names/Import/fighters/mill.glb'); NJ=len(G.name); id_=G.id
bpy.ops.wm.open_mainfile(filepath=R+'bind.blend'); D=pickle.load(open(R+'bind.pkl','rb')); REC=D['rec']; J=G.J.copy()
for k,v in D['J'].items():
    if k in id_: J[id_[k]]=v
for k in 'LR': # last finger joints the gauntlet does not name keep the game's spacing
    pass
def arrays(me): n=len(me.vertices); v=np.empty(n*3); me.vertices.foreach_get('co',v); me.calc_loop_triangles(); t=np.empty(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('vertices',t); return v.reshape(-1,3),t.reshape(-1,3)
toG=np.array([id_[b] for b in BONES])
def one(n,j): w=np.zeros((n,NJ),'f4'); w[:,j]=1; return w
# ---- cloth: the strands take their places on the coat, the front cloth and the two scarf ends
def grid(name,rows,n): return arrays(bpy.data.objects[name].data)[0].reshape(rows,n,3)
def hang(P,cols,names,nj,root,panels=None,span=.95,ph=None):
    rows,n=P.shape[:2]; W=np.zeros((rows,n,NJ),'f4'); c=np.arange(n); L=np.concatenate([np.zeros((1,n)),np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=2),0)]); t=L/L[-1]
    for i,x in enumerate(cols):
        x0=int(x); f=x-x0; C=P[:,x0]*(1-f)+P[:,min(n-1,x0+1)]*f; tt=t[:,x0]
        for j in range(nj): J[id_['%s_%d'%(names[i],j)]]=[np.interp(j/(nj-1)*span,tt,C[:,a]) for a in range(3)]
    b=np.clip(t/span*(nj-1)-.5,0,nj-1); b0=np.floor(b).astype(int).clip(0,nj-2); f=b-b0
    for k in range(n):
        ok=[i for i,x in enumerate(cols) if panels is None or panels[int(round(x))]==panels[k]]; xs=[cols[i] for i in ok]; h=np.interp(k,xs,np.arange(len(xs))); h0=min(int(h),max(0,len(xs)-2)); u=h-h0
        for q,wq in ((h0,1-u),(min(h0+1,len(xs)-1),u)):
            for r in range(rows): W[r,k,id_['%s_%d'%(names[ok[q]],b0[r,k])]]+=wq*(1-f[r,k]); W[r,k,id_['%s_%d'%(names[ok[q]],b0[r,k]+1)]]+=wq*f[r,k]
    a=np.clip(1-t/.07,0,1)[...,None]; W*=1-a; W[...,id_[root]]+=a[...,0]; return W.reshape(-1,NJ)
CL={}
P=grid('coat',64,150); pan=np.searchsorted((26,74,123),np.arange(150),side='left'); cols=[(i+.5)/12*149 for i in range(12)]; left=P[0,5,0]>0; w=hang(P,cols,['cape%d'%(i if left else 11-i) for i in range(12)],6,'Pelvis',pan); CL['coat']=CL['coat_lining']=w
P=grid('tabard',60,30); CL['tabard']=hang(P,[4.5,14.5,24.5],['sash0','sash1','sash2'] if P[0,0,0]<P[0,-1,0] else ['sash2','sash1','sash0'],5,'Pelvis')
for i,nm in ((0,'rag00'),(1,'rag10')): CL['tail%d'%i]=hang(grid('tail%d'%i,90,26),[12.5],[nm],6,'Spine2')
say('strands placed')
# ---- the tail of hair under the helm: flat tapering locks, on the lines the full model's hair follows
def locks():
    rs=np.random.RandomState(6); V=[];F=[];W=[];U=[]; n=0; m=34; K=9; t=np.linspace(0,1,K)
    for i in range(m):
        x=rs.uniform(-1,1); L=rs.uniform(.72,1.08); j=rs.randn(6,3)*np.linspace(.001,.012,6)[:,None]; y=rs.uniform(-.010,.012); q=np.array([(x*.050,.040,1.740),(x*.056,.088+y,1.702),(x*.066,.165+y,1.660),(x*.078,.236+y,1.590),(x*.090,.246+y,1.590-.12*L),(x*.082,.240+y,1.590-.27*L)])+j
        s_=np.linspace(0,1,6); C=np.stack([np.interp(t,s_,q[:,a]) for a in range(3)],1); C[1:-1]=C[1:-1]*.5+.25*(C[2:]+C[:-2]); T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); u=np.cross(T,[0,1,.2]); u/=np.linalg.norm(u,axis=1,keepdims=True); w=np.cross(T,u); r=.0125*(1-.93*t**2.2); N=6; a=np.linspace(0,2*np.pi,N,endpoint=False)
        P=C[:,None]+u[:,None]*(np.cos(a)*r[:,None])[...,None]+w[:,None]*(np.sin(a)*r[:,None]*.55)[...,None]; V.append(P.reshape(-1,3)); g=np.arange(K*N).reshape(K,N)+n; h=np.roll(g,-1,1); F+= [np.stack([g[:-1],h[:-1],h[1:]],-1).reshape(-1,3),np.stack([g[:-1],h[1:],g[1:]],-1).reshape(-1,3)]; n+=K*N
        z=np.zeros((K,N,NJ),'f4'); z[...,id_['Head']]=(1-.45*t)[:,None]; z[...,id_['Spine2']]=(.45*t)[:,None]; W.append(z.reshape(-1,NJ)); U.append(np.full(K*N,abs(q[2,0]-.02)<.010))
    V=np.concatenate(V); F=np.concatenate(F); c=np.concatenate([np.repeat(V[k*K*6:(k+1)*K*6].mean(0,keepdims=True),K*6,0) for k in range(m)]); return dict(name='locks',base='locks',v=V,f=F,w=np.concatenate(W),salt=np.concatenate(U))
HAIR=locks()
# ---- every piece: its shape, its weights
DROP=('cornea','liner','stubble','lashes','hair_','brows','breath_cap','head','set_')
IMP=lambda n,j: 7. if j.startswith('Head') else 4.5 if 'Finger' in j or 'Hand' in j else 2.2 if j=='weapon' else 2.4 if j.startswith(('Spine','Neck','L_Clav','R_Clav','L_Upper','R_Upper')) else 1.9 if j.startswith(('cape','sash','rag')) else 1.7
parts=[]; known=[]
dg=bpy.context.evaluated_depsgraph_get()
for o in list(bpy.data.objects):
    if o.type!='MESH' or o.name.startswith(DROP): continue
    base=o.name.split('.')[0]; r=REC.get(o.name,{}); v,f=arrays(o.data); w=None
    if base in CL: w=CL[base]
    elif r.get('W') is not None: w=np.zeros((len(v),NJ),'f4'); ww=r['W']; [np.add.at(w,(slice(None),toG[b]),ww[:,b]) if 0 else w.__setitem__((slice(None),toG[b]),w[:,toG[b]]+ww[:,b]) for b in range(len(BONES))]
    elif r.get('bone'): w=one(len(v),id_[r['bone']])
    elif r.get('ctx'): w=one(len(v),id_[r['ctx']])
    if w is not None and len(w)==len(v) and base not in CL: known.append((v[::max(1,len(v)//400)],w[::max(1,len(v)//400)]))
    parts.append(dict(name=o.name,base=base,v=v,f=f,w=w))
KV=np.concatenate([a for a,_ in known]); KW=np.concatenate([b for _,b in known]); KT=cKDTree(KV); lost=[]
for p in parts:
    if p['w'] is None or len(p['w'])!=len(p['v']): c=p['v'].mean(0); d,i=KT.query(p['v'][::max(1,len(p['v'])//60)]); m=KW[i].mean(0); p['w']=one(len(p['v']),int(m.argmax())); lost.append((p['name'],G.name[int(m.argmax())],round(float(d.min()),3)))
say(len(parts),'pieces',sum(len(p['f']) for p in parts),'triangles; placed by their neighbours:',lost[:40])
def area(p): a=p['v'][p['f']]; return .5*np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1).sum()
def fewer(p,n):
    if len(p['f'])<=n: return p['v'],p['f']
    v,f=p['v'],p['f']; me=bpy.data.meshes.new('t'); me.from_pydata(v.tolist(),[],f.tolist()); o=bpy.data.objects.new('t',me); bpy.context.scene.collection.objects.link(o); m=o.modifiers.new('w','WELD'); m.merge_threshold=1e-5; m=o.modifiers.new('d','DECIMATE'); m.ratio=max(.0005,n/len(f)); m.use_collapse_triangulate=True
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); a=arrays(e.to_mesh()); a=(a[0].copy(),a[1].copy()); bpy.data.objects.remove(o); return a
for p in parts: p['j']=G.name[int(p['w'].mean(0).argmax())]; p['s']=area(p)**.85*IMP(p['base'],p['j'])*(1.5 if p['base'] in('helm_skull','visor') else 1)
def size(k,tot): S=sum(p['s'] for p in parts); return [max(8,min(len(p['f']),int(tot*p['s']/S))) for p in parts]
def ar(v,f): a=v[f]; return .5*np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1).sum()
def far_(v,f,p): # how far the light surface strays from the full one
    i=np.linspace(0,len(p['f'])-1,min(400,len(p['f']))).astype(int); c=p['v'][p['f'][i]].mean(1); b=BVHTree.FromPolygons(v.tolist(),f.tolist()); return np.percentile([(b.find_nearest(Vector(x))[3] or 0) for x in c],96)
def careful(p,n,tol=.0016,floor=.90): # never so few that a thin piece falls to shreds
    n0=len(p['f']); A_=ar(p['v'],p['f'])
    while True:
        v,f=fewer(p,n)
        if n>=n0 or n>9000 or (len(f)>3 and ar(v,f)>floor*A_ and far_(v,f,p)<tol*(2.2 if p['base'] in('coat','coat_lining','tail0','tail1','shirt','cowl') else 1)): return v,f
        n=int(n*1.45)+8
for p,n in zip(parts,size(1,BUDGET*float(next((a[6:] for a in sys.argv if a.startswith('first=')),1.)))): p['lv'],p['lf']=careful(p,n)
say('first cut',sum(len(p['lf']) for p in parts))
def tie(p): d,i=cKDTree(p['v']).query(p['lv'],k=min(3,len(p['v']))); i=i.reshape(len(p['lv']),-1); d=d.reshape(i.shape); q=1/(d+1e-5); q/=q.sum(1,keepdims=True); w=np.einsum('ij,ijk->ik',q,p['w'][i]); o=np.argsort(-w,1)[:,4:]; np.put_along_axis(w,o,0,1); w/=w.sum(1,keepdims=True); p['lw']=w
[tie(p) for p in parts]
# ---- which way is out: a side that sees open air is an outside; pieces built the other way round are turned
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
def shells(v,f): k=np.unique(np.round(v,5),axis=0,return_inverse=True)[1].reshape(-1); g=k[f]; n=k.max()+1; e=np.concatenate([g[:,:2],g[:,1:]]); return connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n)),directed=False)[1][g[:,0]]
turned=0; rs=np.random.RandomState(3); dirs=rs.randn(24,3); dirs/=np.linalg.norm(dirs,axis=1,keepdims=True)
for p in parts:
    v,f=p['lv'],p['lf']; b=BVHTree.FromPolygons(v.tolist(),f.tolist()); sh=shells(v,f)
    for q in np.unique(sh):
        i=np.where(sh==q)[0]; t=v[f[i]]; vol=np.einsum('ij,ij->i',t[:,0]-t.mean((0,1)),np.cross(t[:,1]-t.mean((0,1)),t[:,2]-t.mean((0,1)))).sum(); pick=i[np.linspace(0,len(i)-1,min(24,len(i))).astype(int)]; sc_=[0,0]
        for x in pick:
            a=v[f[x]]; n_=np.cross(a[1]-a[0],a[2]-a[0]); l=np.linalg.norm(n_)
            if l<1e-12: continue
            n_/=l; c_=a.mean(0)
            for k,sg in enumerate((1,-1)):
                for d in dirs:
                    d=d if d@n_*sg>0 else -d
                    sc_[k]+=b.ray_cast(Vector(c_+n_*sg*2e-4),Vector(d),.25)[0] is None
        if sc_[1]>sc_[0]*1.25+4: f[i]=f[i][:,::-1]; turned+=1
    p['lf']=f
say('turned the right way out',turned)
# a sheet on its own looks open on both sides: ask again with the whole outfit in place
V_=np.concatenate([p['lv'] for p in parts]); n_=np.cumsum([0]+[len(p['lv']) for p in parts]); BA=BVHTree.FromPolygons(V_.tolist(),np.concatenate([p['lf']+n_[i] for i,p in enumerate(parts)]).tolist()); up_=dirs[dirs[:,2]>-.35]; up_=np.concatenate([up_,-up_[-up_[:,2]>-.35],np.c_[np.cos(np.arange(12)*.5236),np.sin(np.arange(12)*.5236),np.full(12,.05)]]); again=[]
for p in parts:
    v,f=p['lv'],p['lf']; sh=shells(v,f)
    for q in np.unique(sh):
        i=np.where(sh==q)[0]; t=v[f[i]]; cr=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); ar_=np.linalg.norm(cr,axis=1)
        if ar_.sum()*.5<.0015: continue
        o_=[0.,0.]; pk=rs.choice(len(i),60,p=ar_/ar_.sum())
        for x in pk:
            n1=cr[x]/(ar_[x]+1e-12); c1=t[x].mean(0)
            for k,sg in enumerate((1,-1)):
                for d in up_:
                    if d@n1*sg>.05: o_[k]+=BA.ray_cast(Vector(c1+n1*sg*4e-4),Vector(d),2.)[0] is None
        if o_[1]>o_[0]*1.4+25: f=np.array(f); f[i]=f[i][:,::-1]; again.append((p['name'],int(o_[0]),int(o_[1])))
    p['lf']=f
say('turned to face the open',again)
# ---- what nobody can see: covered all round by things that move with it
V=[];F=[];O=[];n=0
for i,p in enumerate(parts): V.append(p['lv']);F.append(p['lf']+n);O+= [i]*len(p['lf']); n+=len(p['lv'])
V=np.concatenate(V);F=np.concatenate(F);O=np.array(O); LW=np.concatenate([p['lw'] for p in parts]); lead=LW.argmax(1)
def grp(j): s=G.name[j]; return 0 if s.startswith(('Head','Neck','Spine','Pelvis')) or 'Clav' in s else 1+j if not ('Finger' in s or 'Hand' in s) else 200+(s[0]=='L')
gr=np.array([grp(j) for j in lead])[F[:,0]]; loose=np.array([G.name[j].startswith(('cape','sash','rag')) for j in lead])[F[:,0]]
bv=BVHTree.FromPolygons(V.tolist(),F.tolist()); c=V[F].mean(1); nn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-12; rnd=np.random.RandomState(1).randn(40,3); rnd/=np.linalg.norm(rnd,axis=1,keepdims=True); bad=np.zeros(len(F),bool)
MAIL=np.array([p['base'] in('shirt','sleeve','sleeve_L','sleeve_R') for p in parts])
for i in range(len(F)):
    if loose[i] or MAIL[O[i]] and .07<abs(c[i][0])<.30 and c[i][2]>1.22: continue # the mail round the shoulder keeps every ring: arms lift and show it
    far=0; P=Vector(c[i]+nn[i]*.0008)
    for d in rnd:
        if d@nn[i]<.12: continue
        h=bv.ray_cast(P,Vector(d),3.)
        if h[0] is None or h[3]>.16 or gr[h[2]]!=gr[i] or loose[h[2]]: far+=1
        if far>1: break
    bad[i]=far<=1
vis=np.zeros(len(V),bool); vis[F[~bad]]=True # keep a border round everything that shows, so no edge is left ragged
for _ in range(2): q_=vis[F].any(1); vis[F[q_]]=True
bad&=~vis[F].any(1)
say('hidden',int(bad.sum()),'of',len(F))
for i,p in enumerate(parts):
    k=~bad[O==i]; p['keep']=k; f=p['lf'][k]
    if not len(f): p['lv']=np.zeros((0,3)); p['lf']=np.zeros((0,3),int); p['lw']=np.zeros((0,NJ)); continue
    u,ix=np.unique(f,return_inverse=True); p['lv']=p['lv'][u]; p['lw']=p['lw'][u]; p['lf']=ix.reshape(-1,3)
for p in parts: # hanging cloth is seen from behind too
    if p['base'] in('tabard','tail0','tail1'):
        v,f=p['lv'],p['lf']; n_=np.zeros_like(v); t=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); [np.add.at(n_,f[:,k],t) for k in range(3)]; n_/=np.linalg.norm(n_,axis=1,keepdims=True)+1e-12; p['lf']=np.concatenate([f,f[:,::-1]+len(v)]); p['lv']=np.concatenate([v+n_*.0006,v-n_*.0006]); p['lw']=np.concatenate([p['lw']]*2)
left=sum(len(p['lf']) for p in parts)
HAIR.update(lv=HAIR['v'],lf=HAIR['f'],lw=HAIR['w'],j='Head'); parts.append(HAIR)
say('left',left,'->',sum(len(p['lf']) for p in parts)); top=sorted(parts,key=lambda p:-len(p['lf']))[:22]; print([(p['name'],len(p['lf'])) for p in top])
pickle.dump(dict(parts=[dict(name=p['name'],base=p['base'],v=p['lv'],f=p['lf'],w=p['lw'].astype('f4'),j=p['j'],salt=p.get('salt')) for p in parts if len(p['lf'])],J=J),open(R+'low.pkl','wb')); say('END')
