# From the full model to something a match can hold: fewer triangles, nothing nobody sees, every point tied to the game's joints.
import sys; WHO=sys.argv[1]; D0='/tmp/claude-0/s/971233067352/scratchpad/game/'; sys.path[:0]=[D0+WHO,D0,D0+'cast']
from cfg import CFG; C_=CFG[WHO]
from kit import *; from glbread import Glb,more; import pickle,time,random; from scipy.spatial import cKDTree; from mathutils.bvhtree import BVHTree; from mathutils import Vector
from rig import BONES
T0=time.time(); say=lambda *a:print(*a,round(time.time()-T0,1),flush=True)
R=D0+WHO+'/'; BUDGET=int(next((a[7:] for a in sys.argv if a.startswith('budget=')),C_['budget']))
G=Glb('/tmp/claude-0/s/971233067352/scratchpad/names/Import/fighters/%s.glb'%C_['gl']); more(G,C_.get('strands')); NJ=len(G.name); id_=G.id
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
CL={}; SKIP=set()
def along(P,names,root,ends=None,t0=0.,t1=1.,place=True): # one strand down the middle of points already ordered by length; returns weights by t
    pass
def strand(C,names,span=.95): # joints along a line
    L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; t=L/L[-1]
    for j,n in enumerate(names): J[id_[n]]=[np.interp(j/(len(names)-1)*span,t,C[:,a]) for a in range(3)]
def bywhere(t,names,root,span=.95,fade=.07): # t: 0 at the root .. 1 at the end
    n=len(names); b=np.clip(np.asarray(t)/span*(n-1)-.5,0,n-1); b0=np.floor(b).astype(int).clip(0,n-2); f=b-b0; W=np.zeros((len(b),NJ),'f4'); k=np.arange(len(b)); ix=np.array([id_[x] for x in names]); W[k,ix[b0]]+=1-f; W[k,ix[b0+1]]+=f; a=np.clip(1-np.asarray(t)/fade,0,1)[:,None]; W*=1-a
    if isinstance(root,str): W[:,id_[root]]+=a[:,0]
    else: W+=root*a
    return W
def bynear(P,V,W,k=4): # borrow the weights of whatever lies nearest
    d,i=cKDTree(V).query(P,k=k); q=1/(d+.002)**2; q/=q.sum(1,keepdims=True); return np.einsum('ij,ijk->ik',q,W[i]).astype('f4')
def match(P,pre,n,row=2): # which of the game's strands already hangs where each of these columns does
    from scipy.optimize import linear_sum_assignment as lsa; a=np.array([np.arctan2(p[0],-p[1]) for p in P]); g=[]
    for i in range(n): q=G.J[G.id['%s%d_%d'%(pre,i,row)]]; g.append(np.arctan2(q[0],-q[1]))
    d=np.abs((a[:,None]-np.array(g)[None]+np.pi)%(2*np.pi)-np.pi); r,c=lsa(d**2); return ['%s%d'%(pre,x) for x in c]
def bones(o): # the weights a piece was built with, for every joint
    r=REC[o.name]; w=np.zeros((len(o.data.vertices),NJ),'f4')
    if r.get('W') is not None: [w.__setitem__((slice(None),toG[b]),w[:,toG[b]]+r['W'][:,b]) for b in range(len(BONES))]
    elif r.get('force') or r.get('bone'): w[:,id_[r.get('force') or r['bone']]]=1
    else: return None
    return w
def rope(o,name=None,w=None,N=4,m=126): # a string of beads as one thin four-sided cord
    v=arrays(o.data)[0].reshape(-1,m,3); C=v.mean(1); r=float(np.linalg.norm(v[0]-C[0],axis=1).mean())*1.02; L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; n=int(np.clip(L[-1]/(r*6.),2,46))+1; s=np.linspace(0,L[-1],n); C_n=np.stack([np.interp(s,L,C[:,a]) for a in range(3)],1); T=np.gradient(C_n,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9; u=np.cross(T,[.31,.17,.93]); u/=np.linalg.norm(u,axis=1,keepdims=True)+1e-9; x=np.cross(T,u); an=np.arange(N)*2*np.pi/N; V=C_n[:,None]+(u[:,None]*np.cos(an)[:,None]+x[:,None]*np.sin(an)[:,None])*r*1.12; g=np.arange(n*N).reshape(n,N); h=np.roll(g,-1,1); F=np.concatenate([np.stack([g[:-1],h[:-1],h[1:]],-1).reshape(-1,3),np.stack([g[:-1],h[1:],g[1:]],-1).reshape(-1,3)])
    W=np.stack([np.interp(s,L,w[:,j]) for j in range(NJ)],1) if w is not None else None; W=np.repeat(W,N,0) if W is not None else None; SKIP.add(o.name); MADE.append(dict(name=o.name,base=o.name.split('.')[0],v=V.reshape(-1,3),f=F,w=W,path=(C,r))); return MADE[-1]
def lines(name): # the strands of one lock of hair
    c=bpy.data.objects[name].data; n=len(c.points); q=np.empty(n*3,'f4'); c.attributes['position'].data.foreach_get('vector',q); m=len(c.curves); return q.reshape(m,n//m,3).astype(float)
def two(a,b,t,na,nb): W=np.zeros((len(t),NJ),'f4'); W[:,id_[na]]=t; W[:,id_[nb]]=1-t; return W
sm_=lambda a,b,x:(lambda q:q*q*(3-2*q))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
MADE=[]; CH={}
def tubes(names,clumps,K,N,wf,thick=.45,wide=1.75,light=None,least=.0026,tip=.10,seed=5,taper=None,ridge=0.,sink=0.,stiff=False): # locks of hair as solid, tapering bodies
    rs=np.random.RandomState(seed); V=[];F=[];W=[];Sr=[]; n=0
    for nm in names:
        Q=lines(nm); m,k=Q.shape[:2]; c_=clumps(nm) if callable(clumps) else clumps; K_=K(nm) if callable(K) else K; s=np.linspace(0,1,k); f=np.concatenate([Q[:,int(x*(k-1))] for x in (.25,.55,.95)],1); cen=f[rs.choice(m,c_,replace=False)]
        for _ in range(12): lab=((f[:,None]-cen[None])**2).sum(-1).argmin(1); cen=np.stack([f[lab==i].mean(0) if (lab==i).any() else cen[i] for i in range(c_)])
        for i in range(c_):
            q=Q[lab==i]
            if len(q)<6: continue
            t=np.linspace(0,1,K_); C=q.mean(0); C=np.stack([np.interp(t,s,C[:,a]) for a in range(3)],1); T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9; D_=np.stack([np.stack([np.interp(t,s,q[j,:,a]) for a in range(3)],1) for j in np.linspace(0,len(q)-1,min(len(q),60)).astype(int)])-C; mid=D_[:,K_//4:max(K_//4+1,int(K_*.8))].reshape(-1,3); mid=mid-0; _,_,vt=np.linalg.svd(mid,full_matrices=False); u=np.empty_like(C); x=vt[0]; x=x-(x@T[0])*T[0]; x/=np.linalg.norm(x)+1e-9
            for j in range(K_): x=x-(x@T[j])*T[j]; x/=np.linalg.norm(x)+1e-9; u[j]=x
            w=np.cross(T,u); ru=np.maximum(least,wide*np.sqrt(np.einsum('ijk,jk->ij',D_,u).__pow__(2).mean(0))); rw=np.maximum(least*.7,wide*np.sqrt(np.einsum('ijk,jk->ij',D_,w).__pow__(2).mean(0))); rw=np.maximum(rw,ru*thick*.6); tp=np.interp(t,[0,.6,1],[1,1,tip]) if taper is None else np.interp(t,[0,taper,1],[.8,1,0])**.8*(1-tip)+tip; ru,rw=ru*tp,rw*tp; an=np.linspace(0,2*np.pi,N,endpoint=False); rg=1+ridge*rs.uniform(-1,1,N); C=C-sink*np.interp(t,[0,.15,1],[0,1,1])[:,None]*(lambda o:o/(np.linalg.norm(o,axis=1,keepdims=True)+1e-9))((C-np.array([0,-.03,0]))*[1,1,0])
            P=C[:,None]+u[:,None]*(np.cos(an)*rg*ru[:,None])[...,None]+w[:,None]*(np.sin(an)*rg*rw[:,None])[...,None]; g=np.arange(K_*N).reshape(K_,N)+n; h=np.roll(g,-1,1); F+=[np.stack([g[:-1],h[:-1],h[1:]],-1).reshape(-1,3),np.stack([g[:-1],h[1:],g[1:]],-1).reshape(-1,3)]; V.append(P.reshape(-1,3)); n+=K_*N; tt=np.repeat(t,N); w_=wf(P.reshape(-1,3),nm,tt); W.append(np.repeat(w_[:N].mean(0)[None],len(w_),0) if stiff else w_); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; ac=np.tile(np.minimum(np.arange(N),N-np.arange(N)),K_)*(ru.mean()*2/.012*1.6+.6); Sr.append(np.stack([ac+rs.rand()*60,np.repeat(L,N)*3.2,np.full(K_*N,0. if light is None else light(nm))+tt*.0],1)); Sr[-1]=np.c_[Sr[-1],tt]
    V,F,W,Sr=map(np.concatenate,(V,F,W,Sr)); return dict(name='locks',base='locks',v=V,f=F,w=W,strand=Sr)
def lash(up=(0,700,850,1550),n=20): # each upper lid's lashes as one dark fan
    Q=lines('lashes'); V=[];F=[];o=0
    for a in (0,2):
        q=Q[up[a]:up[a+1]]; b=np.array_split(np.arange(len(q)),n); r=np.stack([[q[i,k].mean(0) for k in (0,4,7)] for i in b]) ; r[:,2]+=(r[:,2]-r[:,1])*np.where(np.arange(n)%2,.35,-.1)[:,None]; V.append(r.reshape(-1,3)); g=np.arange(n*3).reshape(n,3)+o; f=np.concatenate([np.stack([g[:-1,j],g[1:,j],g[1:,j+1]],-1) for j in (0,1)]+[np.stack([g[:-1,j],g[1:,j+1],g[:-1,j+1]],-1) for j in (0,1)]); F+=[f,f[:,::-1]+n*3]; V.append(r.reshape(-1,3)+[0,.00012,0]); o+=n*6
    V,F=np.concatenate(V),np.concatenate(F); return dict(name='lash',base='lash',v=V,f=F,w=one(len(V),id_['Head']),flat=((.006,.005,.007),.55,0.,0.))
import cast_low; getattr(cast_low,'low_'+WHO)(globals())
say('strands placed')
# ---- every piece: its shape, its weights
DROP=C_['drop']
IMP=lambda n,j: 7. if j.startswith('Head') else 4.5 if 'Finger' in j or 'Hand' in j else 2.2 if j=='weapon' else 2.4 if j.startswith(('Spine','Neck','L_Clav','R_Clav','L_Upper','R_Upper')) else 1.9 if j.startswith(('cape','sash','rag','skirt','over','hair','hang')) else 1.7
parts=[]; known=[]
dg=bpy.context.evaluated_depsgraph_get()
for o in list(bpy.data.objects):
    if o.type!='MESH' or o.name.startswith(DROP) or o.name in SKIP: continue
    base=o.name.split('.')[0]; r=REC.get(o.name,{}); v,f=arrays(o.data); w=None
    if base in CL: w=CL[base]
    elif r.get('WG') is not None: w=r['WG']
    elif r.get('force'): w=one(len(v),id_[r['force']])
    elif r.get('W') is not None: w=np.zeros((len(v),NJ),'f4'); ww=r['W']; [np.add.at(w,(slice(None),toG[b]),ww[:,b]) if 0 else w.__setitem__((slice(None),toG[b]),w[:,toG[b]]+ww[:,b]) for b in range(len(BONES))]
    elif r.get('bone'): w=one(len(v),id_[r['bone']])
    elif r.get('ctx'): w=one(len(v),id_[r['ctx']])
    if r.get('fw') is not None and w is not None: # fingers take their share from the hand
        n_,X=r['fw']; k=np.clip(X.sum(1),0,1); w*=(1-k)[:,None]; X=X*(k/np.maximum(X.sum(1),1e-6))[:,None]; [w.__setitem__((slice(None),id_[a]),w[:,id_[a]]+X[:,i]) for i,a in enumerate(n_)]
    if w is not None and len(w)==len(v) and base not in CL and not r.get('force'): known.append((v[::max(1,len(v)//400)],w[::max(1,len(v)//400)]))
    parts.append(dict(name=o.name,base=base,v=v,f=f,w=w))
known+=[(p['v'][::7],p['w'][::7]) for p in MADE]
[bpy.data.objects.remove(o) for o in list(bpy.data.objects)] # all read: an empty scene slims a piece ten times sooner
KV=np.concatenate([a for a,_ in known]); KW=np.concatenate([b for _,b in known]); KT=cKDTree(KV); lost=[]
for p in parts:
    if (p['w'] is None or len(p['w'])!=len(p['v'])) and p['base'] in C_.get('drapes',()): # lies on the body and moves as it does
        d,i=KT.query(p['v'],k=12); q=1/(d+.01)**2; q/=q.sum(1,keepdims=True); p['w']=np.einsum('ij,ijk->ik',q,KW[i]).astype('f4'); continue
    if p['w'] is None or len(p['w'])!=len(p['v']): c=p['v'].mean(0); d,i=KT.query(p['v'][::max(1,len(p['v'])//60)]); m=KW[i].mean(0); p['w']=one(len(p['v']),int(m.argmax())); lost.append((p['name'],G.name[int(m.argmax())],round(float(d.min()),3)))
say(len(parts),'pieces',sum(len(p['f']) for p in parts),'triangles; placed by their neighbours:',lost[:40])
def area(p): a=p['v'][p['f']]; return .5*np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1).sum()
def fewer(p,n):
    if len(p['f'])<=n: return p['v'],p['f']
    v,f=p['v'],p['f']; me=bpy.data.meshes.new('t'); me.from_pydata(v.tolist(),[],f.tolist()); o=bpy.data.objects.new('t',me); bpy.context.scene.collection.objects.link(o); m=o.modifiers.new('w','WELD'); m.merge_threshold=1e-5; m=o.modifiers.new('d','DECIMATE'); m.ratio=max(.0005,n/len(f)); m.use_collapse_triangulate=True
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); a=arrays(e.to_mesh()); a=(a[0].copy(),a[1].copy()); bpy.data.objects.remove(o); return a
for p in parts: p['j']=G.name[int(p['w'].mean(0).argmax())]; p['s']=area(p)**.85*IMP(p['base'],p['j'])*C_.get('care',{}).get(p['base'],1)
def size(k,tot): S=sum(p['s'] for p in parts); return [max(8,min(len(p['f']),int(tot*p['s']/S))) for p in parts]
def ar(v,f): a=v[f]; return .5*np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1).sum()
def far_(v,f,p): # how far the light surface strays from the full one
    i=np.linspace(0,len(p['f'])-1,min(400,len(p['f']))).astype(int); c=p['v'][p['f'][i]].mean(1); b=BVHTree.FromPolygons(v.tolist(),f.tolist()); return np.percentile([(b.find_nearest(Vector(x))[3] or 0) for x in c],96)
def careful(p,n,tol=.0016,floor=.90): # never so few that a thin piece falls to shreds
    n0=len(p['f']); A_=ar(p['v'],p['f'])
    while True:
        v,f=fewer(p,n)
        if n>=n0 or n>(12000 if p['base']=='head' else 7000) or (len(f)>3 and ar(v,f)>floor*A_ and far_(v,f,p)<tol*(2.2 if p['base'] in C_['loosely'] else 1)): return v,f
        n=int(n*1.45)+8
for p,n in zip(parts,size(1,BUDGET*float(next((a[6:] for a in sys.argv if a.startswith('first=')),1.)))): p['lv'],p['lf']=careful(p,n)
for a,b in C_.get('lined',{}).items(): # a lining is its cloth's own light shape, a little further in, so neither can show through the other
    q={p['name']:p for p in parts}; A_,B_=q[a],q[b]; d,i=cKDTree(B_['v']).query(B_['lv'],k=4); w=1/(d+1e-4); w/=w.sum(1,keepdims=True); A_['lv']=B_['lv']+np.einsum('ij,ijk->ik',w,(A_['v']-B_['v'])[i]); A_['lf']=B_['lf'][:,::-1].copy()
for n_,keep in C_.get('cut',{}).items(): # parts of a garment that something else always covers
    for p in parts:
        if p['name']==n_: p['lf']=p['lf'][keep(p['lv'][p['lf']].mean(1))]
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
gr=np.array([grp(j) for j in lead])[F[:,0]]; loose=np.array([G.name[j].startswith(('cape','sash','rag','skirt','over','hair','hang')) for j in lead])[F[:,0]]
bv=BVHTree.FromPolygons(V.tolist(),F.tolist()); c=V[F].mean(1); nn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-12; rnd=np.random.RandomState(1).randn(40,3); rnd/=np.linalg.norm(rnd,axis=1,keepdims=True); bad=np.zeros(len(F),bool)
for i in range(len(F)):
    if loose[i]: continue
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
    if p['base'] in C_['both']:
        v,f=p['lv'],p['lf']; n_=np.zeros_like(v); t=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); [np.add.at(n_,f[:,k],t) for k in range(3)]; n_/=np.linalg.norm(n_,axis=1,keepdims=True)+1e-12; p['lf']=np.concatenate([f,f[:,::-1]+len(v)]); p['lv']=np.concatenate([v+n_*.0006,v-n_*.0006]); p['lw']=np.concatenate([p['lw']]*2)
left=sum(len(p['lf']) for p in parts)
[p.update(lv=p['v'],lf=p['f'],lw=p['w'],j=G.name[int(p['w'].mean(0).argmax())]) for p in MADE]; parts+=MADE
say('left',left,'->',sum(len(p['lf']) for p in parts)); top=sorted(parts,key=lambda p:-len(p['lf']))[:22]; print([(p['name'],len(p['lf'])) for p in top])
pickle.dump(dict(parts=[dict(name=p['name'],base=p['base'],v=p['lv'],f=p['lf'],w=p['lw'].astype('f4'),j=p['j'],path=p.get('path'),strand=p.get('strand'),flat=p.get('flat')) for p in parts if len(p['lf'])],J=J),open(R+'low.pkl','wb')); say('END')
