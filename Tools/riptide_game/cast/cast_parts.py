# The few pieces of each fighter that are built differently for the game.
import numpy as np,math
def before_hy(E):
    m=E.mod; unit=E.unit; E.EXTRA=X={}
    m.water=lambda tips,palm:None # the skills bring their own water
    seen=[]; lamp0=m.lamp; hung=dict(zip((4,5,6),('hang0','hang2','hang1')))
    def lamp(o,ax,sc,bone=None,seed=0,posed=False):
        keep=E.FORCE[0]
        if seed in hung: n=hung[seed]; E.FORCE[0]=n+'_0'; P=E.forge.PX; X[n]=(P.rigid(o,'Pelvis'),P.rigid(np.asarray(o)+unit(ax)*sc*.75,'Pelvis'))
        r=lamp0(o,ax,sc,bone,seed,posed); E.FORCE[0]=keep; return r
    m.lamp=lamp
    t=open(E.R+'hydro.py').read(); b=t[t.index('def build():'):t.index("if __name__==")]; i=b.index("    if want('hands'): w=PX.rigid(J['L_Hand']"); j=b.index('\n',i); b=b[:i]+"    if want('hands'): HOLD()"+b[j:]
    def hold(): # in the hand that grips: a turned handle, a ring, the storm under it
        p,B=E.grip('R'); a=unit(B[:,2]); up=a if a[2]>0 else -a; E.FORCE[0]='weapon'; E.FJ['weapon']=p; k=dict(posed=True); br=m.BR()
        E.forge.lathe('grip',p,up,[(-.066,.0005),(-.066,.0100),(-.060,.0135),(-.054,.0135),(-.050,.0105),(-.030,.0128),(0,.0135),(.030,.0128),(.050,.0105),(.054,.0135),(.060,.0135),(.068,.0085),(.074,.0005)],br,None,30,trim=lambda t:((t>.10)*(t<.22)+(t>.78)*(t<.90))*.9,**k)
        m.lamp(p-up*.068,-up,.235,None,2,True); E.FORCE[0]=None
    vars(m)['HOLD']=hold; exec(b,vars(m))

def before_se(E):
    import forge as _f; w0=_f.weights; ex=E.__dict__.setdefault('EXTRA',{})
    def kept(p,*a,**k):
        r=w0(p,*a,**k)
        if len(p)>60000 and 'headW' not in E.EXTRA: E.EXTRA.setdefault('all',{})[len(p)]=np.asarray(r,'f4')
        return r
    _f.weights=kept
    m=E.mod; unit=E.unit; E.EXTRA={}; E.q['gust']=.7; w=E.G.id['weapon']; from glbread import at
    p,B=E.grip('R'); ax=unit(B[:,2]); FWD=B@at(E.G,'idle',.5)[w][:3,:3].T@unit(np.array([.42,-.90,0])) # the shell looks the way she looks when she stands
    t=open(E.R+'sea.py').read(); a=t.index('def staff(g,ax):'); b=t[a:t.index('def ring():')]
    for x,y in (("foot=g-ax*(g[2]/ax[2]-.012)","foot=g-ax*1.10"),("fw=np.array([.34,-.94,0]) if WHICH=='stand' else np.array([.20,-.98,0])","fw=FWD"),("    for i in range(3): l=.16+.05*i;","    for i in range(3): CHARM(i); l=.16+.05*i;")): assert b.count(x)==1,x; b=b.replace(x,y)
    def charm(i): E.RENAME[0]='charm%d'%i; E.FORCE[0]=None
    vars(m).update(FWD=FWD,CHARM=charm); exec(b,vars(m)); staff0=m.staff
    def staff(g,a_): E.FORCE[0]='weapon'; E.FJ['weapon']=p; E.EXTRA['axis']=ax; staff0(p,ax); E.FORCE[0]=E.RENAME[0]=None
    m.staff=staff

def before_fl(E):
    m=E.mod; unit=E.unit; E.EXTRA={}; w=E.G.id['weapon']; from glbread import at
    p,B=E.grip('R'); ax=unit(B[:,2]); L=at(E.G,'idle',.5)[w][:3,:3].T; FWD=B@L@unit(np.array([.35,-.94,0])); UP=B@L@np.array([0,0,1.])
    t=open(E.R+'flood.py').read(); a=t.index('def crosier(g,ax):'); b=t[a:t.index('KELP=lambda')]
    for x,y in (("f=unit(np.array([.35,-.94,0]))","f=unit(FWD-(FWD@unit(np.asarray(ax,float)))*unit(np.asarray(ax,float)))"),("f=f if f[1]<0 else -f","f=f if f@FWD>0 else -f"),("s=s if s[0]>0 else -s","s=s if s@SIDE>0 else -s"),("foot=g-ax*(g[2]/ax[2]-.012)","foot=g-ax*1.16"),("bell(e-np.array([0,0,.026]),.026)","bell(e-UPW*.026,.026,-UPW)"),("e-np.array([0,0,.018])","e-UPW*.018"),("    for i in range(3): p=cs(.12+.05*i)","    for i in range(3): WEED(i); p=cs(.12+.05*i)")): assert b.count(x)==1,x; b=b.replace(x,y)
    def weed(i): E.RENAME[0]='weed%d'%i; E.FORCE[0]=None
    vars(m).update(FWD=FWD,UPW=UP,SIDE=B@L@np.array([1.,0,0]),WEED=weed); exec(b,vars(m)); c0=m.crosier
    def crosier(g,a_): E.FORCE[0]='weapon'; E.FJ['weapon']=p; c0(p,ax); E.FORCE[0]=E.RENAME[0]=None
    m.crosier=crosier; m.pour=lambda *a,**k:None
    # the censer: short chains from his other hand, embers and no standing water
    t=t[t.index('def thurible(h):'):t.index('def pour(P,ref,W):')]; t=t[:t.index('    rs=np.random.RandomState(3); W=SEAWATER()')].replace('l=.42;','l=.30;'); y0=t.index("y=front(o[0]"); y1=t.index("    for i in range(3): a=i*2.094+.5"); t=t[:y0]+'\n'+t[y1:]
    exec(t,vars(m)); th0=m.thurible
    def thurible(h): E.FORCE[0]='hangL0_0'; E.EXTRA['censer']=(np.array(h),np.array(h)-[0,0,.30]); d_=np.load(E.R+'weights.npz'); E.EXTRA['body']=(m.PX.skin(d_['v'],d_['W'])[::3],d_['W'][::3].astype('f4')); th0(h); E.FORCE[0]=None
    m.thurible=thurible
    b=open(E.R+'flood.py').read(); b=b[b.index('def build():'):b.index("if __name__==")]; b=b.replace("thurible(h) if WHICH=='stand' else (undertow(h),breaker())","thurible(h)"); exec(b,vars(m))
    # the cloak passes through itself when his arms come down: lay it out again before anything is sewn to it
    g0=m.grid_n
    def grid_n(V,*r):
        if V.shape[:2]==(110,230) and not getattr(m,'_laid',0):
            from untangle import untangle,crossings; m._laid=1; q,far=untangle(V,V[60].mean(0)); print('cloak laid out: crossings',crossings(V)[0],'->',crossings(q)[0],'moved',round(float(far),3)); V[...]=q
        return g0(V,*r)
    m.grid_n=grid_n
    # legs, for when the robe streams back in a run: linen bindings and old leather shoes
    b0=m.build
    def build():
        b0(); import forge,bpy; from scipy.sparse import coo_matrix
        for nm in ('robe','tunic','tunic_in'): # a little room between the skirts and the cloak behind them
            o=bpy.data.objects[nm].data; q=np.empty(len(o.vertices)*3,'f4'); o.vertices.foreach_get('co',q); q=q.reshape(-1,3); q[:,1]-=(.032*m.sm(.0,.12,q[:,1])*m.sm(1.02,.80,q[:,2])).astype('f4'); o.vertices.foreach_set('co',q.reshape(-1)); o.update()
        for side in 'LR': # the sleeve is full at the wrist and close at the upper arm, so the elbow stays under the cloak
            A_,B_,C_=[np.asarray(m.PX.j(side+k),float) for k in ('_UpperArm','_Forearm','_Hand')]
            for nm in ('sleeve'+side,'sleeve_in'+side):
                o=bpy.data.objects[nm].data; q=np.empty(len(o.vertices)*3,'f4'); o.vertices.foreach_get('co',q); q=q.reshape(-1,3).astype(float); best=None
                for i,(a_,b_) in enumerate(((A_,B_),(B_,C_))):
                    d_=b_-a_; t_=np.clip((q-a_)@d_/(d_@d_),0,1 if i==0 else 9); c_=a_+t_[:,None]*d_; r_=np.linalg.norm(q-c_,axis=1); k_=i+t_
                    best=(c_,r_,k_) if best is None else tuple(np.where((r_<best[1])[:,None] if x.ndim==2 else r_<best[1],y,x) for x,y in zip(best,(c_,r_,k_)))
                c_,r_,k_=best; f_=m.sm(1.35,1.90,k_); lim=.064+.4*f_; r2=np.where(r_>lim-.02,lim-.02+.02*np.tanh((r_-lim+.02)/.02),r_); r2=r_*(f_)+r2*(1-f_); q=c_+(q-c_)*(r2/np.maximum(r_,1e-6))[:,None]; o.vertices.foreach_set('co',q.astype('f4').reshape(-1)); o.update()
        d=np.load(E.R+'man3.npz'); v=d['v'].astype(float); f=d['l'].reshape(-1,4); f=f[(v[f][:,:,2].max(1)<1.0)]; g_=coo_matrix((np.ones(3*len(f)),(np.repeat(f[:,0],3),f[:,1:].ravel())),shape=(len(v),)*2); from_=__import__('scipy.sparse.csgraph',fromlist=['x']).connected_components(g_,directed=False)[1]; low_={from_[i] for i in np.unique(f) if v[i,2]<.2}; f=f[[from_[i] in low_ for i in f[:,0]]]; # the legs alone, not the hands hanging beside them
        used,inv=np.unique(f,return_inverse=True); f=inv.reshape(-1,4); v=v[used]; W=forge.weights(v); sm=m.sm
        e=np.concatenate([f[:,[a,(a+1)%4]] for a in range(4)]); A=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(len(v),)*2).tocsr(); A.data[:]=1; dg=np.asarray(A.sum(1)).ravel()[:,None]
        shoe=sm(.150,.120,v[:,2]); s=v.copy()
        for i in range(260): s=s+(A@s/dg-s)*(.15+.75*shoe)[:,None]*.6
        s[:,2]=np.where(shoe>.5,np.maximum(v[:,2]*.0+s[:,2],.012),s[:,2]); n=np.zeros_like(s); fn=np.cross(s[f[:,2]]-s[f[:,0]],s[f[:,3]]-s[f[:,1]]); [np.add.at(n,f[:,a],fn) for a in range(4)]; n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
        sd=s[:,0]>0; zb=np.linspace(.12,.95,18); ctr=np.zeros((len(s),2))
        for on in (True,False): g=[s[(sd==on)&(np.abs(s[:,2]-z)<.025)][:,:2].mean(0) for z in zb]; g=np.array(g); ctr[sd==on]=np.stack([np.interp(s[sd==on][:,2],zb,g[:,a]) for a in(0,1)],1)
        an=np.arctan2(s[:,0]-ctr[:,0],-(s[:,1]-ctr[:,1])); q=(s[:,2]/.046+np.where(s[:,0]>0,1,-1)*an/6.2832)%1.; wrap=(1-shoe)*sm(.95,.80,s[:,2]); cuff=np.exp(-((s[:,2]-.140)/.007)**2); br=sm(.44,.53,s[:,2]); puff=br*sm(-.02,.05,(s[:,0]-ctr[:,0])*np.where(sd,1,-1))*(.012+.022*sm(.46,.60,s[:,2])*sm(.96,.80,s[:,2])+.005*np.sin(an*6+s[:,2]*9)+.003*np.sin(an*11-s[:,2]*23)); wrap=wrap*(1-br); s=s+n*(puff+.007+.0045*wrap*q**.8+.007*shoe+.006*cuff)[:,None]; s[:,2]=np.maximum(s[:,2],.003); seam=np.exp(-((s[:,2]-.022)/.004)**2)*shoe
        def mat():
            M=m.cloth('legs',(.050,.054,.044),9.,.85,.3); N,L=m.nodes(M); B=N['Principled BSDF']; c=B.inputs['Base Color']; c0=c.links[0].from_socket if c.links else None; a=m.attr(M,'shoe').outputs[2]; g=m.attr(M,'dirt').outputs[2]; k=m.mixc(M,m.mth(M,'MULTIPLY',g,.8),c0 or (.17,.155,.12),(.022,.030,.022)); L.new(m.mixc(M,a,k,(.030,.020,.013)),c); L.new(m.mth(M,'MULTIPLY_ADD',a,-.42,.86),B.inputs['Roughness']); return M
        m.put('legs',s,f,mat(),None,np.stack([an*.11,s[:,2]],1),W,dict(shoe=np.clip(shoe+cuff*.5,0,1),dirt=np.clip(sm(.60,.06,s[:,2])*.55+(q>.93)*wrap*.7+seam,0,1)))
    m.build=build
