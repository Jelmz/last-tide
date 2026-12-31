# Where each fighter's hanging cloth, lamps and hair take the game's strands.
import numpy as np
def low_hy(E):
    from types import SimpleNamespace as NS
    e=NS(**E); J,id_=e.J,e.id_; X=e.D['extra']
    P=e.grid('coat',70,150); left=P[0,5,0]>0; w=e.hang(P,[(i+.5)/13*149 for i in range(13)],['cape%d'%(1+i if left else 13-i) for i in range(13)],6,'Pelvis'); e.CL['coat']=e.CL['coat_lining']=w
    S0,S1=e.grid('sash0',64,24),e.grid('sash1',64,24); C=S0[:,12]; n=['cape0_%d'%i for i in range(6)]; e.strand(C,n); L0=np.linalg.norm(np.diff(C,axis=0),axis=1).sum()
    for nm,S in (('sash0',S0),('sash1',S1)): L=np.concatenate([np.zeros((1,24)),np.cumsum(np.linalg.norm(np.diff(S,axis=0),axis=2),0)])/L0; e.CL[nm]=e.bywhere(np.clip(L.reshape(-1),0,1),n,'Pelvis')
    for k,(a,b) in X.items(): J[id_[k+'_0']]=a; J[id_[k+'_1']]=b
    hw=lambda P:e.two(0,0,e.sm_(1.52,1.68,P[:,2]),'Head','Spine2')
    q=np.mean([e.lines('hair_p%d'%i).mean(0) for i in range(3)],0); t=e.lines('hair_t').mean(0); C=np.concatenate([q,t[4:]]); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; Lp=L[len(q)-1]; n=['rag00_%d'%i for i in range(6)]; e.strand(C,n)
    names=sorted(o.name for o in e.bpy.data.objects if o.type=='CURVES')
    def braid(P,nm,t): f=(t*Lp if nm!='hair_t' else Lp+t*(L[-1]-Lp))/L[-1]; return e.bywhere(f,n,hw(P),fade=.16)
    e.MADE+=[e.tubes([x for x in names if x.startswith('hair_b')],2,10,6,lambda P,nm,t:hw(P),least=.004),e.tubes([x for x in names if x.startswith('hair_f')],lambda x:2 if x=='hair_f6' else 4,12,5,lambda P,nm,t:hw(P),seed=8),e.tubes(['hair_p0','hair_p1','hair_p2'],1,64,8,braid,tip=.6,thick=.8),e.tubes(['hair_t'],6,7,5,braid,seed=9)]
    v=e.MADE[2]['v']; r=v.reshape(-1,64,8,3); r[:,-1]+=(t[0]-r[:,-1].mean((0,1)))+[0,0,-.004]; f=e.sm_(1.300,1.345,v[:,2])*(1-e.sm_(1.50,1.58,v[:,2])); v[:,1]+=.013*f # the braid runs on into its clasp, and lies under the cape
    for i,p in enumerate(e.MADE): p['name']=p['base']='locks%d'%i
    e.MADE.append(e.lash())
    # the lightning between the horns, thick enough to be seen from a match camera
    V=[];F=[];n=0
    for o in e.bpy.data.objects:
        if o.name.split('.')[0]!='arc': continue
        v,_=e.arrays(o.data)
        if v[:,2].max()<1.92 or v[:,2].min()<1.80: continue
        r=v.reshape(-1,6,3); c=r.mean(1); rr=np.linalg.norm(r-c[:,None],axis=2).mean(1); st=2 if len(c)>40 else 2; k=np.r_[np.arange(0,len(c)-1,st),len(c)-1]; c,rr=c[k],np.maximum(rr[k]*2.4,.0013); d=(r[k][:,[0,2,4]]-c[:,None]); d/=np.linalg.norm(d,axis=2,keepdims=True)+1e-9; P=c[:,None]+d*rr[:,None,None]; g=np.arange(len(k)*3).reshape(-1,3)+n; h=np.roll(g,-1,1); V.append(P.reshape(-1,3)); F+=[np.stack([g[:-1],h[:-1],h[1:]],-1).reshape(-1,3),np.stack([g[:-1],h[1:],g[1:]],-1).reshape(-1,3)]; n+=len(k)*3
    V,F=np.concatenate(V),np.concatenate(F); print('lightning',len(F)); e.MADE.append(dict(name='bolts',base='bolts',v=V,f=F,w=e.one(len(V),id_['Spine2']),flat=((.55,.50,1.),.3,0.,1.)))

def extra_hy(p,E): # what is painted onto a piece besides itself
    return [E['threads']('brows',(.050,.016,.008),1.5)] if p['name']=='head' else []

def swing_hy(E,a,q,acc,J,d): # the lamp in her hand hangs: it turns toward the ground, a little late, as far as her fist allows
    G=E['G']; np=E['np']; from scipy.spatial.transform import Rotation as Q; name=a['name']; w=G.id['weapon']; par=G.par[w]; node=G.joints[w]; T=max(float(G.read(s['input']).max()) for s in a['samplers']); n=max(2,int(round(T*30))+1); t=np.linspace(0,T,n); M=np.stack([E['at'](G,name,x) for x in t]); R=M[:,w,:3,:3]; ax=G.bind[w][:3,2]; s=1. if ax[2]>0 else -1.; up=R[:,:,2]*s; want=np.array([0,0,1.]); out=[]
    ang=np.degrees(np.arccos(np.clip(up@want,-1,1))); lim=62.; loop=name in('idle','run','hero','stun'); D=np.where(ang[:,None]<=lim,want,0.)
    for i in range(n):
        if ang[i]>lim: k=np.cross(up[i],want); k/=np.linalg.norm(k)+1e-9; D[i]=Q.from_rotvec(k*np.radians(lim)).apply(up[i])
    e=np.zeros(3); v=D[0].copy(); L=[]
    for r in range(3 if loop else 1): # settles into the loop before it is kept
        L=[]
        for i in range(n): v=v+(D[i]-v)*.42; v/=np.linalg.norm(v); L.append(v.copy())
    for i in range(n):
        k=np.cross(up[i],L[i]); c=float(up[i]@L[i]); l=np.linalg.norm(k); rv=k/l*np.arctan2(l,c) if l>1e-6 else np.zeros(3); W=Q.from_rotvec(rv).as_matrix()@R[i]; out.append((M[i,par,:3,:3].T@W))
    x=Q.from_matrix(np.array(out)).as_quat(); [x.__setitem__(i,-x[i]) for i in range(1,n) if x[i]@x[i-1]<0]
    YU=E.get('ZU'); q['channels']=[c for c in q['channels'] if not (c['target']['node']==node and c['target']['path']=='rotation')]; q['samplers'].append(dict(input=acc(t.astype('<f4'),'SCALAR',5126,True),output=acc(x.astype('<f4'),'VEC4',5126),interpolation='LINEAR')); q['channels'].append(dict(sampler=len(q['samplers'])-1,target=dict(node=node,path='rotation')))

def low_se(E):
    from types import SimpleNamespace as NS
    e=NS(**E); J,id_,NJ,REC=e.J,e.id_,e.NJ,e.REC; ob=e.bpy.data.objects; sm=e.sm_; arr=lambda n:e.arrays(ob[n].data)[0]
    A=lambda **k:np.array([sum(v*(id_[j]==i) for j,v in k.items()) for i in range(NJ)],'f4')
    def cols(P,pre,n,nj,root): c=[(i+.5)/n*(P.shape[1]-1) for i in range(n)]; return e.hang(P,c,e.match([P[len(P)//2,int(x)] for x in c],pre,n),nj,root)
    gw=e.grid('gown',66,170); e.CL['gown']=ring(e,gw,'skirt',12,6,'Pelvis'); b_=arr('bell'); B=b_[:90*480].reshape(90,480,3); bw=ring(e,B,'over',12,5,'Pelvis'); REC['bell']['WG']=e.bynear(b_,B.reshape(-1,3)[::3],bw[::3],3)
    for o in ob:
        if o.name.split('.')[0]=='frill': REC[o.name]['WG']=e.bynear(arr(o.name),gw.reshape(-1,3),e.CL['gown'],8)
    KV=[B.reshape(-1,3)[::4]]; KW=[bw[::4]]
    for k in 'LR': # the sleeves hang by their own strands
        P=e.grid('wing'+k,48,72); u=np.linspace(0,1,72); names=['rag%s%d'%(k,i) for i in range(3)]; W=e.hang(P,[u_*71 for u_ in(.22,.55,.90)],names,4,'Spine2').reshape(48,72,NJ); s,a,f=id_['Spine2'],id_[k+'_UpperArm'],id_[k+'_Forearm']; top=np.zeros((72,NJ),'f4'); x=sm(.06,.24,u); y=sm(.54,.70,u); top[:,s]=1-x; top[:,a]=x*(1-y); top[:,f]=x*y; r=W[...,s].copy(); W[...,s]=0; W+=r[...,None]*top[None]; W=W.reshape(-1,NJ); e.CL['wing'+k]=e.CL['wing_in'+k]=W; KV.append(P.reshape(-1,3)); KW.append(W)
    h=ob['head']; REC['head'].update(force=None,bone=None,W=e.D['extra']['all'][len(h.data.vertices)]); hw=e.bones(h); hv=arr('head'); KV.append(hv[::6]); KW.append(hw[::6]); KV=np.concatenate(KV); KW=np.concatenate(KW)
    for i in range(3): # charms under the shell
        L=[o for o in ob if o.type=='MESH' and o.name.startswith('charm%d'%i)]; bd=max(L,key=lambda o:len(o.data.vertices)); C=arr(bd.name).reshape(-1,126,3).mean(1); st='rag00' if i<2 else 'rag10'; n=['%s_%d'%(st,j) for j in range(5)]; i!=1 and e.strand(C,n,1.); l=np.linalg.norm(C[-1]-C[0]); E['CH'][i]=l; T=E['CH'][0 if i<2 else 2]
        for o in L:
            q=arr(o.name); t=np.clip((C[0,2]-q[:,2])/max(T,l if i!=1 else T),0,1)
            if o is bd: e.rope(o,w=e.bywhere(np.clip((C[0,2]-C[:,2])/T,0,1),n,'weapon',span=1.))
            else: REC[o.name].update(force=None,WG=np.repeat(e.bywhere(np.array([t.mean()]),n,'weapon',span=1.),len(q),0))
    for o in list(ob):
        if o.type!='MESH' or o.name.startswith('charm'): continue
        b=o.name.split('.')[0]; w=e.bones(o) if o.name in REC else None
        if b=='beads': C=arr(o.name).reshape(-1,126,3).mean(1); e.rope(o,w=w[::126] if w is not None else e.bynear(C,KV,KW))
        elif b in('pearl','drop') and w is None: q=arr(o.name); REC[o.name]['WG']=np.repeat(e.bynear(q.mean(0)[None],KV,KW),len(q),0)
    # hair: five strands behind her, every lock moving with the two it lies between
    names=sorted(o.name for o in ob if o.type=='CURVES' and o.name.startswith('hair_')); main=[n for n in names if n[5].isdigit() or n.startswith('hair_s')]; mid={n:e.lines(n).mean(0) for n in names if not n.startswith('hair_e')}
    res=lambda C,m=40:np.stack([np.interp(np.linspace(0,1,m),np.linspace(0,1,len(C)),C[:,a]) for a in range(3)],1); X=np.stack([res(mid[n]) for n in main]); f=X[:,8::6].reshape(len(X),-1); cen=[int(np.argmin(((f-f.mean(0))**2).sum(1)))]
    while len(cen)<5: cen.append(int(np.min([((f-f[c])**2).sum(1) for c in cen],0).argmax()))
    cen=f[cen].copy()
    for _ in range(20): lab=((f[:,None]-cen[None])**2).sum(-1).argmin(1); cen=np.stack([f[lab==i].mean(0) if (lab==i).any() else cen[i] for i in range(5)])
    S=np.stack([X[((f-c)**2).sum(1).argmin()] for c in cen]); from scipy.ndimage import gaussian_filter1d as g1; S=np.stack([np.r_[C[:1],g1(C,4.,axis=0,mode='nearest')[1:-1],C[-1:]] for C in S]) # each strand is a real lock, smoothed, not an average of locks that hang and locks that float
    for i in range(5): e.strand(S[i],['hair%d_%d'%(i,j) for j in range(7)])
    Ls=np.array([np.linalg.norm(np.diff(C,axis=0),axis=1).sum() for C in S]); print('hair strands',np.bincount(lab,minlength=5),S[:,-1].round(2).tolist())
    from scipy.spatial import cKDTree as KD_
    def wf(P,nm,t):
        if nm.startswith('hair_e'): return e.one(len(P),id_['Head'])
        C=res(mid[nm]); d=np.linalg.norm(S[:,[8,16,24,32]]-C[[8,16,24,32]],axis=2).mean(1); g=np.exp(-((d-d.min())/.045)**2); g[g<.08]=0; g/=g.sum(); W=0
        for i in range(5):
            if g[i]>0: # as far along the strand as the strand's own nearest point is, never going back
                q=np.maximum.accumulate(KD_(S[i]).query(C)[1]/39.); q=np.minimum(q,np.linspace(0,1,40)*1.35+.02); W=W+g[i]*e.bywhere(np.interp(t,np.linspace(0,1,40),g1(q.astype(float),2.)),['hair%d_%d'%(i,j) for j in range(7)],'Head',fade=.22)
        return (W/W.sum(1,keepdims=True)).astype('f4')
    far=[n for n in main if not n.startswith('hair_s')]; near=[n for n in main if n.startswith('hair_s')]
    e.MADE+=[e.tubes(far,1,12,6,wf,thick=.22,wide=1.9,least=.0060,tip=.03,taper=.30,ridge=.18,sink=.010),e.tubes(far,3,11,4,wf,thick=.5,wide=1.45,least=.0026,tip=.03,taper=.25,seed=6),e.tubes(near,1,11,6,wf,thick=.25,wide=2.0,least=.0075,tip=.03,taper=.35,ridge=.18,sink=.006,seed=8),e.tubes(near,2,9,4,wf,thick=.5,wide=1.5,least=.0028,tip=.03,taper=.25,seed=9),e.tubes([n for n in names if n.startswith('hair_e')],1,6,5,wf,thick=.35,wide=1.8,least=.0032,ridge=.2,seed=9)]
    # hair lying on the skull, drawn back to where the locks begin, so no scalp shows between them
    from mathutils.bvhtree import BVHTree; from mathutils import Vector; hv,hf=arr('head').reshape(-1,3),None; m_=ob['head'].data; hf=np.empty(len(m_.loop_triangles)*3,'i4'); m_.calc_loop_triangles() if not len(hf) else None; hf=np.empty(len(m_.loop_triangles)*3,'i4'); m_.loop_triangles.foreach_get('vertices',hf); bv=BVHTree.FromPolygons(hv.tolist(),hf.reshape(-1,3).tolist()); c0=np.array([0,-.045,1.725]); ax=np.array([0,.50,.866]); fx=np.array([1.,0,0]); fy=np.cross(ax,fx); R_,N_=11,28; Vc=[];Sc=[]
    for a in range(R_):
        for b in range(N_):
            z=2*np.pi*b/N_; fr=(1-np.cos(z-np.arctan2(fy[1]*-1,0)))*.5; dirh=fx*np.cos(z)+fy*np.sin(z); back=.5+.5*dirh[1]; lim=np.radians(70+34*back); q=lim*a/(R_-1); u=ax*np.cos(q)+dirh*np.sin(q); h=bv.ray_cast(Vector(c0+u*.4),Vector(-u),.6)[0]; h=np.array(h) if h else c0+u*.1; k=1-(a/(R_-1))**4; Vc.append(h+u*(.0035+.0085*k)); Sc.append([z*q*.1/.012*1.6*.6,q*.11*3.2,0.,.15])
    g=np.arange(R_*N_).reshape(R_,N_); h=np.roll(g,-1,1); Fc=np.concatenate([np.stack([g[:-1],h[1:],h[:-1]],-1).reshape(-1,3),np.stack([g[:-1],g[1:],h[1:]],-1).reshape(-1,3)]); e.MADE.append(dict(name='locks',base='locks',v=np.array(Vc),f=Fc,w=e.one(R_*N_,id_['Head']),strand=np.array(Sc)))
    for i,p in enumerate(e.MADE[-6:]): p['name']=p['base']='locks%d'%i
    e.MADE.append(e.lash()); print('made',[(p['base'],len(p['f'])) for p in e.MADE[-7:]],'cords',sum(len(p['f']) for p in e.MADE if 'path' in p))
def cord(E,p): # the thread the beads are strung on, so there is never nothing between them
    C,r=p['path']; v=[];n=len(C); T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9; u=np.cross(T,[.31,.17,.93]); u/=np.linalg.norm(u,axis=1,keepdims=True)+1e-9; w=np.cross(T,u); an=np.arange(6)*np.pi/3; V=C[:,None]+(u[:,None]*np.cos(an)[:,None]+w[:,None]*np.sin(an)[:,None])*r*.62; g=np.arange(n*6).reshape(n,6); h=np.roll(g,-1,1); return E['mesh']('cord',V.reshape(-1,3),np.stack([g[:-1],h[:-1],h[1:],g[1:]],-1).reshape(-1,4),uv=np.zeros((n*6,2)),mat=E['principled']('cordm',(.05,.045,.04),.7))
def extra_se(p,E):
    ob=E['bpy'].data.objects
    if p.get('path'): return [cord(E,p)]
    if p['name']=='head': return [E['threads']('brows',(.020,.011,.007),1.5)]+[o for o in ob if o.name.split('.')[0]=='spot']
    if p['name']=='bodice': return [ob['scales']]
    return []
def droop(E,a,q,acc,strands,late=.35,tip=0.): # strands that hang keep pointing at the ground however the arm above them turns
    G=E['G']; from scipy.spatial.transform import Rotation as Q; T=max(float(G.read(s['input']).max()) for s in a['samplers']); n=max(2,int(round(T*30))+1); t=np.linspace(0,T,n); M=np.stack([E['at'](G,a['name'],x) for x in t]); pv=G.id['Pelvis']; f=np.einsum('nij,jk->nik',M[:,pv,:3,:3],G.bind[pv][:3,:3].T); yaw=np.unwrap(np.arctan2(f[:,1,0]-f[:,0,1],f[:,0,0]+f[:,1,1])); loop=a['name'] in('idle','run','hero','stun'); y=yaw.copy(); v=y[0]
    for r in range(3 if loop else 1):
        for i in range(n): v=v+(yaw[i]-v)*late; y[i]=v
    for s in strands:
        w=G.id[s+'_0']; par=G.par[w]; B=G.bind[w][:3,:3]; o=np.stack([M[i,par,:3,:3].T@Q.from_euler('z',y[i]).as_matrix()@B for i in range(n)]); x=Q.from_matrix(o).as_quat(); [x.__setitem__(i,-x[i]) for i in range(1,n) if x[i]@x[i-1]<0]; node=G.joints[w]
        q['channels']=[c for c in q['channels'] if not (c['target']['node']==node and c['target']['path']=='rotation')]; q['samplers'].append(dict(input=acc(t.astype('<f4'),'SCALAR',5126,True),output=acc(x.astype('<f4'),'VEC4',5126),interpolation='LINEAR')); q['channels'].append(dict(sampler=len(q['samplers'])-1,target=dict(node=node,path='rotation')))
def swing_se(E,a,q,acc,J,d): droop(E,a,q,acc,['rag%s%d'%(k,i) for k in 'LR' for i in range(3)]+['rag00','rag10'])

def ring(e,P,pre,n,nj,root): # a closed skirt: the strands go right round it, with no seam at the back
    N=P.shape[1]-1; c=[(i+.5)/n*N for i in range(n)]; names=e.match([P[len(P)//2,int(x)] for x in c],pre,n); k=int(N/n)+2; Q=np.concatenate([P[:,N-k:N],P,P[:,1:k+1]],1); W=e.hang(Q,[c[-1]-N+k]+[x+k for x in c]+[c[0]+N+k],[names[-1]]+names+[names[0]],nj,root).reshape(len(P),Q.shape[1],e.NJ); return W[:,k:k+N+1].reshape(-1,e.NJ)

def low_fl(E):
    from types import SimpleNamespace as NS
    e=NS(**E); J,id_,NJ,REC=e.J,e.id_,e.NJ,e.REC; ob=e.bpy.data.objects; sm=e.sm_; arr=lambda n:e.arrays(ob[n].data)[0]; base=lambda o:o.name.split('.')[0]
    S2,PV,HD=id_['Spine2'],id_['Pelvis'],id_['Head']
    # robe and tunic
    rb=arr('robe').reshape(72,-1,3); rw=ring(e,rb,'skirt',10,6,'Pelvis'); e.CL['robe']=rw; tn=arr('tunic').reshape(52,-1,3); w=e.bynear(tn.reshape(-1,3),rb.reshape(-1,3),rw,8).reshape(52,-1,NJ); a=(1-sm(.0,.10,np.linspace(0,1,52)))[:,None,None]; w*=1-a; w[...,PV]+=a[...,0]; w=w.reshape(-1,NJ); e.CL['tunic']=e.CL['tunic_in']=w
    # the cloak: it lies on the shoulders, then hangs
    cp=arr('cope').reshape(110,230,3); r0=15; ph=np.linspace(-1,1,230); c=[(i+.5)/11*229 for i in range(11)]; names=e.match([cp[60,int(x)] for x in c],'cape',11); W=np.zeros((110,230,NJ),'f4'); W[r0:]=e.hang(cp[r0:],c,names,7,'Spine2').reshape(110-r0,230,NJ); top=np.zeros((110,230,NJ),'f4'); x=cp[...,0]-J[S2][0]; q=.42*sm(.07,.17,np.abs(x)); top[...,S2]=1-q; top[...,id_['L_Clavicle']]=q*(x>0); top[...,id_['R_Clavicle']]=q*(x<=0); r=W[...,S2].copy(); r[:r0]=1; W[...,S2]=0; W+=r[...,None]*top[:]
    rows=np.arange(110)[:,None]; hold=sm(.62,.95,np.abs(ph))[None]*sm(1.02,1.22,cp[...,2])*.75*(rows>=r0); W*=(1-hold)[...,None]; W[...,S2]+=hold; ax=np.abs(x); ua=.38*sm(.18,.36,ax)*sm(.98,1.30,cp[...,2]); W*=(1-ua)[...,None]; W[...,id_['L_UpperArm']]+=ua*(x>0); W[...,id_['R_UpperArm']]+=ua*(x<=0); 
    for k_ in 'LR': # the cloth over each elbow goes where the elbow goes
        d_=np.linalg.norm(cp-J[id_[k_+'_Forearm']],axis=2); el=.72*np.exp(-(d_/.13)**2); W*=(1-el)[...,None]; W[...,id_[k_+'_UpperArm']]+=el*.6; W[...,id_[k_+'_Forearm']]+=el*.4
    W/=W.sum(-1,keepdims=True); W=W.reshape(-1,NJ); e.CL['cope']=e.CL['cope_in']=W; CP=cp.reshape(-1,3)
    for nm in ('robe','tunic','tunic_in'): # under the cloak the skirts hang with it, so neither can swing through the other
        q=arr(nm).reshape(-1,3); far,_=e.cKDTree(CP).query(q); k=(.75*sm(-.07,.13,q[:,1])*sm(1.02,.55,q[:,2])*sm(.36,.14,far))[:,None]; e.CL[nm]=e.CL[nm]*(1-k)+e.bynear(q,CP[::2],W[::2],4)*k; print(nm,'hangs with the cloak',round(float((k>.4).mean()),2),far.min().round(3),far.max().round(3))
    for n in ('orphrey1','orphrey-1','hood'): REC[n]['WG']=e.bynear(arr(n),CP,W,8)
    # stoles: flat on the chest, free below the belt
    bodyv,bw_=e.D['extra']['body']; bodyw=np.zeros((len(bw_),NJ),'f4'); [bodyw.__setitem__((slice(None),e.toG[b]),bodyw[:,e.toG[b]]+bw_[:,b]) for b in range(bw_.shape[1])]; st={}; keep=np.array([not n.startswith(('L_Fore','R_Fore','L_Hand','R_Hand','L_Fing','R_Fing')) for n in e.G.name]); near=bodyw[:,keep].sum(1)>.8; bodyv,bodyw=bodyv[near],bodyw[near]; [REC[n].update(WG=e.bynear(arr(n),bodyv,bodyw,14)) for n in('robe_top','amice')]
    for s,k in ((1,'sash11'),(-1,'sash00')):
        P=arr('stole%d'%s).reshape(130,16,3); z=P[:,8,2]; i0=int(np.argmin(np.abs(z-1.0))); n=['%s_%d'%(k,j) for j in range(6)]; C=P[i0:,8]; e.strand(C,n); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; up=e.bynear(P[:i0].reshape(-1,3),bodyv,bodyw,10); b=sm(1.18,1.0,z[:i0]).repeat(16)[:,None]; up=up*(1-b); up[:,PV]+=b[:,0]; dn=e.bywhere((L/L[-1]).repeat(16),n,'Pelvis',fade=.10); w=np.concatenate([up,dn]); e.CL['stole%d'%s]=w; st[s]=(P.reshape(-1,3),w)
    # bell-ropes
    ends={}
    R=[o for o in ob if base(o)=='rope']; hang=[o for o in R if arr(o.name)[:,2].min()<.9]; [REC[o.name].update(WG=e.one(len(o.data.vertices),PV)) for o in R if o not in hang]
    for o in hang:
        v=arr(o.name); s=1 if v[:,0].mean()>0 else -1; ends.setdefault(s,[]).append(o)
    for s,L in ends.items():
        k='sash10' if s>0 else 'sash01'; v=np.concatenate([arr(o.name) for o in L]); z1,z0=v[:,2].max(),v[:,2].min(); zz=np.linspace(z1,z0,30); C=np.array([v[np.abs(v[:,2]-z)<.012].mean(0) for z in zz]); n=['%s_%d'%(k,j) for j in range(6)]; e.strand(C,n); f=lambda q:e.bywhere(np.clip((z1-q[:,2])/(z1-z0),0,1),n,'Pelvis'); [REC[o.name].update(WG=f(arr(o.name))) for o in L]; st[s*2]=(v,f(v))
        for o in ob:
            if base(o)=='bead' and o.type=='MESH' and not REC[o.name].get('force') and o.data.materials[0].name.startswith('rope') and o.name in REC:
                q=arr(o.name); m=q.mean(0)
                if (1 if m[0]>0 else -1)==s: REC[o.name]['WG']=np.repeat(f(m[None]),len(q),0)
    # small bells on cords
    for o in ob:
        if o.type!='MESH' or REC.get(o.name,{}).get('force') or base(o) not in('cord','bell'): continue
        q=arr(o.name); m=q.mean(0); w_=e.bynear(m[None],rb.reshape(-1,3),rw,6); REC[o.name]['WG']=np.repeat(w_,len(q),0) if base(o)=='bell' else (lambda t:(1-t)[:,None]*e.one(len(q),PV)+t[:,None]*np.repeat(e.bynear(q[q[:,2].argmin()][None],rb.reshape(-1,3),rw,6),len(q),0))(np.clip((q[:,2].max()-q[:,2])/max(np.ptp(q[:,2]),1e-6),0,1))
    bl=[(arr(o.name).mean(0),REC[o.name]['WG'][0]) for o in ob if o.type=='MESH' and base(o)=='bell' and 'WG' in REC[o.name]]
    for o in ob: # the ball under each bell goes with its bell
        if o.type=='MESH' and base(o)=='bead' and o.name in REC and not REC[o.name].get('force') and REC[o.name].get('WG') is None: q=arr(o.name); i=int(np.argmin([np.linalg.norm(q.mean(0)-m) for m,_ in bl])); np.linalg.norm(q.mean(0)-bl[i][0])<.06 and REC[o.name].update(WG=np.repeat(bl[i][1][None],len(q),0))
    # what stands on the shoulders stands there as one thing
    for o in ob:
        b=base(o)
        if o.type!='MESH': continue
        if b in('candle','drip','run','tray','drop','flame_'):
            q=arr(o.name); w_=np.zeros((len(q),NJ),'f4'); w_[:,S2]=.58; w_[:,id_['L_Clavicle' if q[:,0].mean()>0 else 'R_Clavicle']]=.42; REC[o.name]['WG']=w_
        near=b in('morse','stud','mchain') or (b in('gem','bez') and not REC[o.name].get('force') and arr(o.name)[:,2].mean()<1.5)
        if near: q=arr(o.name); REC[o.name]['WG']=e.bynear(q,CP,W,6) if b=='mchain' else np.repeat(e.bynear(q.mean(0)[None],CP,W,6),len(q),0) if b=='stud' else e.one(len(q),S2)
    # sleeves: the wide mouths hang from the forearm
    for k in 'LR':
        P=arr('sleeve'+k).reshape(56,-1,3); u=np.linspace(0,1,56); A,B,H=J[id_[k+'_UpperArm']],J[id_[k+'_Forearm']],J[id_[k+'_Hand']]; f=sm(.40,.58,u); C=np.where(u[:,None]<.48,A+(B-A)*(u[:,None]/.48),B+(H-B)*((u[:,None]-.48)/.52)); arm=np.zeros((56,P.shape[1],NJ),'f4'); arm[...,id_[k+'_UpperArm']]=(1-f)[:,None]; arm[...,id_[k+'_Forearm']]=f[:,None]; s=(1-sm(.0,.14,u))*.6; arm*=(1-s)[:,None,None]; arm[...,id_['Spine2']]+=(s*.4)[:,None]; arm[...,id_[k+'_Clavicle']]+=(s*.6)[:,None]
        o_=C[46]; lo=P[40:].reshape(-1,3); lo=lo[lo[:,2].argmin()]; n=['rag%s0_%d'%(k,j) for j in range(3)]; e.strand(np.stack([o_-[0,0,.03],lo]),n); d=C[:,None,2]-P[...,2]; t=np.clip((d-.03)/(o_[2]-.03-lo[2]),0,1); g=sm(.45,.72,u)[:,None]*sm(.10,.24,d); hw=e.bywhere(t.reshape(-1),n,k+'_Forearm',fade=.2).reshape(56,-1,NJ); w=arm*(1-g)[...,None]+hw*g[...,None]; w=(w/w.sum(-1,keepdims=True)).reshape(-1,NJ); e.CL['sleeve'+k]=e.CL['sleeve_in'+k]=w
    # the censer on its chains
    h,b0=e.D['extra']['censer']; n=['hangL0_%d'%i for i in range(3)]; [J.__setitem__(id_[x],h+(b0-h)*f) for x,f in zip(n,(0.,.93,1.5))]
    for o in ob:
        if o.type=='MESH' and REC.get(o.name,{}).get('force')=='hangL0_0':
            q=arr(o.name)
            if base(o)=='tchain': t=np.clip((h[2]-q[:,2])/(h[2]-b0[2]),0,1); w_=np.zeros((len(q),NJ),'f4'); f=sm(.72,1.,t); w_[:,id_[n[0]]]=1-f; w_[:,id_[n[1]]]=f; REC[o.name].update(force=None,WG=w_)
            else: REC[o.name].update(force=n[0] if base(o)=='tring' else n[1])
    # weed on the crook
    for i,k in enumerate(('rag00','rag00','rag10')):
        for o in ob:
            if o.name.split('.')[0]=='weed%d'%i: q=arr(o.name); C=q.reshape(-1,3); z1,z0=C[:,2].max(),C[:,2].min(); zz=np.linspace(z1,z0,16); K=np.array([C[np.argsort(np.abs(C[:,2]-z))[:8]].mean(0) for z in zz]); n=['%s_%d'%(k,j) for j in range(5)]; i!=1 and e.strand(K,n); REC[o.name].update(force=None,WG=e.bywhere(np.clip((z1-q[:,2])/(z1-z0),0,1),n,'weapon'))
    # beard on one strand, the long side hair on four
    cur=sorted(o.name for o in ob if o.type=='CURVES'); bd=[n for n in cur if n.startswith('beard_')]; sd=[n for n in cur if n.startswith('side')]; tc=[n for n in cur if n.startswith('tache')]; mid={n:e.lines(n).mean(0) for n in bd+sd+tc}; z1=max(mid[n][0,2] for n in bd); z0=min(mid[n][-1,2] for n in bd); al=np.concatenate([mid[n] for n in bd]); al=al-0; zz=np.linspace(z1,z0,24); K=np.array([al[np.argsort(np.abs(al[:,2]-z))[:20]].mean(0) for z in zz]); bn=['hair1_%d'%j for j in range(6)]; e.strand(K,bn); fb=lambda P,nm,t:e.bywhere(np.clip((z1-P[:,2])/(z1-z0),0,1),bn,'Head',fade=.45)
    G={}
    for s in (1,-1):
        L=[n for n in sd if n.startswith('side%d_'%s)]; y=np.array([mid[n][len(mid[n])//2,1] for n in L]); m=np.median(y)
        for fr in (True,False): nm=('hairs%d'%(1 if s>0 else 0)) if fr else ('hair%d'%(2 if s>0 else 0)); X=[mid[n] for n,a_ in zip(L,y) if (a_<m)==fr]; res=np.mean([np.stack([np.interp(np.linspace(0,1,30),np.linspace(0,1,len(C)),C[:,a_]) for a_ in range(3)],1) for C in X],0); jn=['%s_%d'%(nm,j) for j in range(6)]; e.strand(res,jn); G[(s,fr)]=(jn,np.linalg.norm(np.diff(res,axis=0),axis=1).sum())
        G[s]=(m,np.ptp(y))
    def fs(P,nm,t): s=-1 if nm.startswith('side-') else 1; C=mid[nm]; l=np.linalg.norm(np.diff(C,axis=0),axis=1).sum(); m,r=G[s]; g=float(sm(m+r*.25,m-r*.25,C[len(C)//2,1])); return sum(q*e.bywhere(np.clip(t*l/G[(s,k)][1],0,1),G[(s,k)][0],'Head',fade=.30) for k,q in ((True,g),(False,1-g))).astype('f4')
    e.MADE+=[e.tubes(bd,1,10,6,fb,thick=.3,wide=1.9,least=.0050,tip=.03,taper=.30,ridge=.18,sink=.004),e.tubes(tc,1,6,4,fb,least=.0022,seed=9),e.tubes(sd,1,12,5,fs,least=.0034,wide=1.9,seed=8)]
    e.MADE.append(e.tubes(bd,3,9,4,fb,thick=.6,wide=1.45,least=.0022,tip=.03,taper=.25,seed=12))
    for i,p in enumerate(e.MADE[-4:]): p['name']=p['base']='locks%d'%i
    KV=np.concatenate([v for v,_ in st.values()]); KW=np.concatenate([w for _,w in st.values()])
    fl_=lambda P,nm,t:e.bynear(P,KV,KW,3)
    a=e.tubes(['fringe1','fringe-1'],13,3,4,fl_,least=.0022,wide=1.5,tip=.7); a.pop('strand'); a.update(name='fringe_',base='tuft',flat=((.20,.15,.055),.45,.75,0.)); b=e.tubes(['tassel0','tassel1'],6,4,5,fl_,least=.0030,tip=.8,stiff=True); b.pop('strand'); b.update(name='tufts',base='tuft',flat=((.17,.135,.085),.8,0.,0.)); e.MADE+=[a,b]
    Q=e.lines('lashes'); s=np.sign(Q[:,0,0]-np.median(Q[:,0,0])); cut=np.flatnonzero(np.diff(s))+1; print('lashes',len(Q),'eye changes at',cut[:6]); half=int(cut[0]) if len(cut)==1 else len(Q)//2; n_=int(half*700/850); e.MADE.append(e.lash((0,n_,half,half+n_)))
    print('made',[(p['base'],len(p['f'])) for p in e.MADE])
def extra_fl(p,E):
    ob=E['bpy'].data.objects
    if p['name']=='head': return [E['threads']('brows',(.30,.30,.25),1.5),E['threads']('stubble',(.26,.26,.22),1.7,4)]
    if p['name']=='cope': return [ob['barnacles']]
    return []
def swing_fl(E,a,q,acc,J,d): droop(E,a,q,acc,['hangL0','ragL0','ragR0','rag00','rag10'])
