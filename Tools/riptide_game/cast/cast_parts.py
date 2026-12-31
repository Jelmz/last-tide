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
