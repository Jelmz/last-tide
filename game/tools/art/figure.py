# The anime figure: longer, slimmer bodies, sculpted heads and hair, and faces painted flat on the front of the head.
import os, sys, math, numpy as np; WHO=sys.argv[1:]; HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,HERE); sys.argv=['x',os.environ.get('CACHE','/opt/assets/cache'),HERE]
import skin; from skin import *
import chars; from chars import *
from scipy.interpolate import PchipInterpolator as PC
from PIL import Image, ImageDraw, ImageFilter
OUT=os.path.join(HERE,'../../art/models/'); FACES=os.path.join(HERE,'../../art/faces/')
def restyle(b, leg=1.12, arm=.86, thigh=.88, waist=.88, neck=.78, torso=1.0, smoothit=6, shoulder=1.0):
    k=Skin(f'{CA}/body_{b}.npz'); hands=np.array([('Finger' in n or 'Hand' in n) for n in k.names]); wh=k.W[:,hands].sum(1); k.P=smooth(k.P,k.F,smoothit,keep=wh>.3)
    pv=k.jp('Pelvis'); P=k.P.copy(); W=k.W
    def slim(P,a,b,m,s): d=b-a; t=((P-a)@d)/(d@d); q=a+np.outer(t,d); return P+(q-P)*((1-s)*m)[:,None]
    n=k.names; g=lambda *q: W[:,[n.index(x) for x in q]].sum(1)
    for d in 'LR':
        J=lambda x:k.jp(f'{d} {x}'); P=slim(P,J('UpperArm'),J('Forearm'),g(f'{d} UpperArm'),arm); P=slim(P,J('Forearm'),J('Hand'),g(f'{d} Forearm'),arm); P=slim(P,J('Thigh'),J('Calf'),g(f'{d} Thigh'),thigh); P=slim(P,J('Calf'),J('Foot'),g(f'{d} Calf'),thigh*.98)
    P=slim(P,k.jp('Neck'),k.jp('Head'),np.clip(g('Neck')*1.3,0,1),neck)
    zw=k.jp('Spine')[2]+.07; e=np.exp(-((P[:,2]-zw)/.12)**2)*(1-np.clip(k.isarm,0,1)); P[:,0]*=1-(1-waist)*e; P[:,1]=pv[1]+(P[:,1]-pv[1])*(1-(1-waist)*.6*e)
    f=lambda z: np.where(z<.1,z,np.where(z<pv[2],.1+(z-.1)*leg,z+(pv[2]-.1)*(leg-1)))
    P[:,2]=np.where(k.isarm>.2, P[:,2]+(pv[2]-.1)*(leg-1), f(P[:,2])); k.P=P
    k.JP=[np.array([p[0],p[1],float(f(p[2]))]) if not any(q in nm for q in ('Finger','Hand','arm','Arm')) else p+V3(0,0,(pv[2]-.1)*(leg-1)) for nm,p in zip(k.names,k.JP)]
    k.params(); k.Pv,k.nk,k.hd=k.jp('Pelvis'),k.jp('Neck'),k.jp('Head'); return k
# ---- the head
ZK=[-1,-.97,-.88,-.7,-.45,-.15,.15,.45,.7,.88,1]
class Head:
    def __init__(s,k,H=.15,jaw=1.0,c=None,lift=.115,fwd=-.012):
        s.k=k; s.H=H; s.c=k.hd+V3(0,fwd,lift) if c is None else c
        s.w=PC(ZK,[0,.13*jaw,.27*jaw,.44*jaw,.6*(.5+jaw/2),.7,.755,.735,.6,.38,0]); s.f=PC(ZK,[.52,.63,.68,.70,.715,.705,.735,.72,.58,.34,0]); s.b=PC(ZK,[-.42,-.3,-.16,.12,.42,.68,.82,.83,.68,.42,0])
    def at(s,az,z,g=0.0): # az 0 = front, positive toward +X
        z=np.clip(z,-1,1); az=np.asarray(az,float); w=s.w(z); f=s.f(z); b=s.b(z); m=(f-b)/2; h=(f+b)/2; ca=np.cos(az); k=np.where(z<.1,1,1.)
        x=np.sin(az)*w; y=-(m+h*ca); p=np.stack(np.broadcast_arrays(x,y,z*1.0),-1)
        if g: n=np.stack(np.broadcast_arrays(np.sin(az)*np.sqrt(np.maximum(0,1-z*z*.9)),-ca*np.sqrt(np.maximum(0,1-z*z*.9)),z),-1); p=p+n*g
        return s.c+p*s.H
    def build(s,ears=True,nose=1.0):
        k=s.k; nu,nv=97,80; u,v=np.meshgrid(np.linspace(-PI,PI,nu),np.linspace(0,1,nv)); z=-np.cos(v*PI); P=s.at(u,z).reshape(-1,3); q=(P-s.c)/s.H
        fr=q[:,1]<0; b=np.where(fr,np.exp(-(q[:,0]/.075)**2)*np.where(q[:,2]<-.36,np.exp(-((q[:,2]+.36)/.05)**2),np.exp(-((q[:,2]+.36)/.17)**2)),0)*.13*nose; b+=np.where(fr,np.exp(-(q[:,0]/.13)**2-((q[:,2]+.66)/.07)**2)*.02,0); P[:,1]-=b*s.H
        i=(np.arange(nv-1)[:,None]*nu+np.arange(nu-1)).ravel(); F=np.concatenate([np.stack([i,i+1,i+nu],1),np.stack([i+1,i+nu+1,i+nu],1)]); N=vnormals(P,F); E=unit((P-s.c)/s.H/np.array([.75,.8,1.15])+V3(0,0,.0)); N=unit(N*.35+E*.65)
        if (vnormals(P,F)*E).sum()<0: F=F[:,::-1]
        U=np.stack([q[:,0]/1.8+.5,.5-q[:,2]/2.1],1); bk=q[:,1]>.05; U[bk,0]=np.where(q[bk,0]>0,.985,.015); k.add('face',P,N,U,F,joint='Head')
        if ears:
            for sg in (-1,1):
                a=np.linspace(0,1,14); e=s.at(sg*1.72,-.12); M=rotv([0,0,1],sg*.45); t=np.linspace(0,2*PI,19); k.lathe([(0,-.012),(.02,-.01),(.026,0),(.022,.008),(.012,.004),(0,.003)],'skin','Head',at=e+V3(sg*.002,.004,0),rot=M@rotv([0,1,0],sg*PI/2)@rotv([0,0,1],0),sides=14,squash=(1.35,.8))
    def cap(s,mat,line,g=.07,**kw): # hair painted close to the skull, above a hairline z=line(az)
        s.k.grid(mat,lambda u,v:s.at((1-u)*2*PI-PI,-.75+v*1.75,g),72,40,joint='Head',closed=True,thick=0,cut=lambda u,v,p:(-.75+v*1.75)-line(np.abs((1-u)*2*PI-PI)),**kw)
    def path(s,az,z0,z1,g0=.06,g1=.16,daz=0.0,n=7): t=np.linspace(0,1,n); a0=math.asin(np.clip(z0,-1,1)); a1=math.asin(np.clip(z1,-1,1)); return np.stack([s.at(az+daz*q,math.sin(a0+(a1-a0)*q),g0+(g1-g0)*q) for q in t])
def spline(P,n=16):
    P=np.asarray(P,float); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; L=L/L[-1]; from scipy.interpolate import CubicSpline; t=np.linspace(0,1,n); return CubicSpline(L,P)(t)
def lock(k,mat,P,w,th=.4,c=None,joint='Head',W=None,n=15,tip=1.0,root=.55,sides=10,belly=.35,twist=0.0,sharp=1.7): # one sculpted lock of hair
    P=spline(P,n); t=np.linspace(0,1,n); T=unit(np.gradient(P,axis=0)); O=unit(P-(c if c is not None else P.mean(0)-V3(0,-.2,0))); O=unit(O-T*(O*T).sum(1)[:,None]); 
    for i in range(1,n): o=O[i]*.4+O[i-1]*.6; O[i]=unit(o-T[i]*(o@T[i]))
    S=np.cross(T,O); pr=np.where(t<belly,root+(1-root)*np.sin(t/belly*PI/2),np.maximum(0,1-np.maximum(0,(t-belly)/(1-belly))**sharp)**.9); pr[-1]=.01; a=np.arange(sides+1)/sides*2*PI
    if twist: q=twist*t; O,S=O*np.cos(q)[:,None]+S*np.sin(q)[:,None],S*np.cos(q)[:,None]-O*np.sin(q)[:,None]
    ca,sa=np.sign(np.cos(a))*np.abs(np.cos(a))**.9,np.sin(a); V=P[:,None]+(ca[None]*pr[:,None]*w)[...,None]*S[:,None]+(sa[None]*pr[:,None]*w*th)[...,None]*O[:,None]; V=V.reshape(-1,3); m=sides+1
    i=(np.arange(n-1)[:,None]*m+np.arange(sides)).ravel(); F=np.concatenate([np.stack([i,i+1,i+m],1),np.stack([i+1,i+m+1,i+m],1)]); N=vnormals(V,F).reshape(n,m,3); e=unit(N[:,0]+N[:,-1]); N[:,0]=N[:,-1]=e; N=N.reshape(-1,3); ctr=np.repeat(P,m,0)
    if ((V-ctr)*N).sum()<0: F=F[:,::-1]; N=-N
    UV=np.stack([np.tile(a/6.28,n),np.repeat(t,m)],1); kw=dict(joint=joint) if W is None else dict(W=np.repeat(k.full(W(P,t)),m,0)); k.add(mat,V,N,UV,F,**kw)
def ropeW(k,row,head='Head'): # weights along a chain of joints, by height down the chain
    Q=np.array([k.JP[i] for i in row]); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]
    def f(P,t):
        o=np.zeros((len(P),len(k.names)))
        for a,p in enumerate(P):
            d=np.linalg.norm(Q-p,axis=1); j=int(np.argmin(d)); 
            if j==0 or p[2]>Q[0][2]: o[a,k.j(head)]=1
            else: o[a,row[min(j,len(row)-2)]]=.5; o[a,row[min(j-1,len(row)-2)]]+=.5
        return o
    return f
def loft(k,mat,R_,joint=None,W=None,cap=True): # rings (n, m, 3) of a closed cross-section; faceted in the shader, smooth normals for the ink
    R_=np.asarray(R_,float); n,m,_=R_.shape; V=R_.reshape(-1,3); i=(np.arange(n-1)[:,None]*m+np.arange(m)); j=(np.arange(n-1)[:,None]*m+(np.arange(m)+1)%m); i,j=i.ravel(),j.ravel(); F=np.concatenate([np.stack([i,j,i+m],1),np.stack([j,j+m,i+m],1)])
    if cap: V=np.concatenate([V,R_[0].mean(0)[None],R_[-1].mean(0)[None]]); a=np.arange(m); b=(a+1)%m; F=np.concatenate([F,np.stack([b,a,a*0+n*m],1),np.stack([(n-1)*m+a,(n-1)*m+b,a*0+n*m+1],1)])
    vol=(V[F[:,0]]*np.cross(V[F[:,1]],V[F[:,2]])).sum(); c=V.mean(0); vol=((V[F[:,0]]-c)*np.cross(V[F[:,1]]-c,V[F[:,2]]-c)).sum(); F=F if vol>0 else F[:,::-1]
    k.add(mat,V,vnormals(V,F),np.zeros((len(V),2)),F,joint=joint,W=W)
def blade(k,mat,L,R_,th,X,joint,edge=None): # a flat plate between two outlines [(x,z)], th thick, bevelled when edge
    L,R_=np.asarray(L,float),np.asarray(R_,float); y=th/2*np.clip(np.linalg.norm(R_-L,axis=1)/.05,.12,1); e=lambda A,s:X(np.stack([A[:,0],s*y,A[:,1]],1))
    if edge is None: k_=[e(L,-1),e(R_,-1),e(R_,1),e(L,1)]
    else: M=R_+(L-R_)*edge; k_=[e(L,-1),e(M,-1),e(R_,0),e(M,1),e(L,1)]
    loft(k,mat,np.stack(k_,1),joint)
def band(k,mat,f,off,**q): k.shell(mat,f,off,relax=q.pop('relax',8),thick=q.pop('thick',.012),**q)
# ---- painted faces
def paint(name,skin_,shade,iris,lash=(28,20,34),h=.23,w=.2,ex=.33,ez=-.13,slant=.0,brow=.035,browang=.12,browz=.2,mouth='flat',scar=False,blush=.25,glow=False,lower=False,browc=None,mask=None,lip=None,big=1.30):
    h*=big; w*=big*.97; browz*=1.12; ex+=.012
    Nn=2048; q=2; Z=Nn*q; im=Image.new('RGBA',(Z,Z),tuple(shade)+(0,)); X=lambda x,z:((x/1.8+.5)*Z,(.5-z/2.1)*Z); d=ImageDraw.Draw(im)
    def poly(pts,c): d.polygon([X(*p) for p in pts],fill=c)
    def stroke(P,r,c): # tapered line
        P=np.asarray(P,float); t=np.linspace(0,1,40); from scipy.interpolate import CubicSpline; C=CubicSpline(np.linspace(0,1,len(P)),P)(t); D=unit(np.gradient(C,axis=0)); n=np.stack([-D[:,1],D[:,0]],1); r=np.interp(t,np.linspace(0,1,len(r)),r)[:,None]; poly(list(C+n*r)+list((C-n*r)[::-1]),c)
    lay=Image.new('RGBA',(Z,Z),(0,)*4)
    if blush:
        b=Image.new('RGBA',(Z//8,Z//8),(225,90,80,0)); bd=ImageDraw.Draw(b)
        for s in (-1,1): x,y=X(s*.40,-.42); bd.ellipse([(x-330)/8,(y-150)/8,(x+330)/8,(y+150)/8],fill=(225,90,80,int(255*blush)))
        im.alpha_composite(b.filter(ImageFilter.GaussianBlur(14)).resize((Z,Z)))
        for s in (-1,1):
            for j in range(3): stroke([(s*.40+(j-1)*.05-.012,-.45),(s*.40+(j-1)*.05+.012,-.40)],[.001,.0035,.001],(200,70,66,int(300*min(.7,blush))))
    for s in (-1,1):
        pt=lambda x,z:(s*(ex+x),ez+z+slant*x)
        t=np.linspace(-1,1,41); up=np.where(t<-.2,h*.5*(1-((t+.2)/.8)**2*1.0)**.7 if False else h*.5*np.sqrt(np.maximum(0,1-((t+.1)/1.02)**2*.92)),h*.5*np.sqrt(np.maximum(0,1-((t+.1)/1.12)**2*.92))); up=up-h*.5*.28*(t<-.6)*(-t-.6)/.4; lo=-h*.5*(1-np.abs(t)**2.6)*.92-h*.02
        U_=[pt(a*w*.62,b) for a,b in zip(t,up)]; L_=[pt(a*w*.60,b) for a,b in zip(t,lo)]
        mk=Image.new('L',(Z,Z),0); ImageDraw.Draw(mk).polygon([X(*p) for p in U_+L_[::-1]],fill=255); ey=Image.new('RGBA',(Z,Z),(250,247,250,255)); e=ImageDraw.Draw(ey)
        cx,cy=X(s*(ex-.012),ez-h*.02); rx=w*.40/1.8*Z; ry=h*.535/2.1*Z; I=np.array(iris,float)
        e.rectangle([0,0,Z,X(0,ez+h*.27)[1]],fill=(188,184,212,255)) # shadow of the lid on the white
        e.ellipse([cx-rx*1.09,cy-ry*1.07,cx+rx*1.09,cy+ry*1.07],fill=tuple((I*.22).astype(int))+(255,))
        for j in range(60): # iris: dark at the top, glowing at the bottom
            f=j/59; y0=cy-ry+2*ry*f; hw=rx*math.sqrt(max(0,1-(2*f-1)**2)); c=I*(.34+.95*f**1.3)+np.array([60,70,60])*max(0,f-.6)*1.6; e.rectangle([cx-hw,y0,cx+hw,y0+2*ry/59+1],fill=tuple(np.clip(c,0,255).astype(int))+(255,))
        e.ellipse([cx-rx*.40,cy-ry*.52,cx+rx*.40,cy+ry*.42],fill=tuple((I*.10).astype(int))+(255,)); 
        if glow: e.ellipse([cx-rx*.18,cy-ry*.3,cx+rx*.18,cy+ry*.18],fill=(255,255,255,255))
        a=np.linspace(PI*.18,PI*.82,30); e.polygon([(cx+rx*.8*math.cos(x),cy+ry*.82*math.sin(x)) for x in a]+[(cx+rx*.72*math.cos(x),cy+ry*.55*math.sin(x)) for x in a[::-1]],fill=tuple(np.clip(I*1.15+70,0,255).astype(int))+(255,))
        e.ellipse([cx-rx*.72,cy-ry*.78,cx-rx*.02,cy-ry*.18],fill=(255,)*4); e.ellipse([cx+rx*.28,cy+ry*.28,cx+rx*.62,cy+ry*.55],fill=(255,)*4)
        im.paste(ey,(0,0),mk); C=lash+(255,)
        T=np.array(U_); ln=np.linspace(0,1,41); r=np.interp(ln,[0,.15,.6,.9,1],[.004,.014,.021,.026,.012])*(h/.23)**.4; n=np.array([0,1.]); poly(list(T+np.outer(r*1.5,n))+list((T-np.outer(r*.55,n))[::-1]),C) # lashes
        e0=T[-1]; stroke([e0+[-s*.012,.012],e0+[s*.03,.012],e0+[s*.062,.042]],[.018,.013,.001],C); stroke([e0+[-s*.02,.024],e0+[s*.012,.05],e0+[s*.03,.078]],[.012,.007,.001],C)
        if lower: stroke([e0+[-s*.01,-.02],e0+[s*.02,-.05],e0+[s*.026,-.075]],[.008,.007,.001],C)
        l=np.array(L_)[16:39]; stroke(l[::3],[.001,.004,.0065,.006],tuple(np.array(lash)+30)+(255,))
        stroke([pt(-w*.42,h*.60),pt(0,h*.80),pt(w*.55,h*.62)],[.0005,.004,.0005],tuple((np.array(shade)*.72).astype(int))+(255,)) # crease
        B=browc or lash; bz=browz; stroke([(s*(ex-w*.68),ez+bz-browang*.5),(s*(ex-w*.1),ez+bz+.02+browang*.15),(s*(ex+w*.78),ez+bz+browang*.3)],[brow*.75,brow*.62,.001],tuple(B)+(255,))
    sh=tuple((np.array(shade)*.74).astype(int))+(255,); d.polygon([X(.012,-.385),X(.055,-.40),X(.018,-.425)],fill=tuple(shade)+(255,)); stroke([(-.022,-.418),(.0,-.428),(.024,-.416)],[.001,.0055,.001],sh)
    mz=-.625; mc=tuple((np.array(shade)*.45).astype(int))+(255,)
    if lip: poly([(-.075,mz),(-.03,mz+.022),(0,mz+.014),(.03,mz+.022),(.075,mz),(.035,mz-.034),(-.035,mz-.034)],tuple(lip)+(255,))
    if mouth=='smirk': stroke([(-.08,mz-.004),(-.01,mz-.018),(.06,mz+.0),(.105,mz+.032)],[.001,.0075,.0075,.002],mc)
    elif mouth=='grin': 
        poly([(-.10,mz+.012),(0,mz-.004),(.125,mz+.04),(.09,mz-.028),(.0,mz-.05),(-.07,mz-.03)],(250,248,250,255)); stroke([(-.105,mz+.014),(0,mz-.004),(.13,mz+.042)],[.004,.007,.003],mc); stroke([(-.10,mz+.008),(-.03,mz-.048),(.05,mz-.05),(.125,mz+.038)],[.002,.0055,.0055,.002],mc)
    elif mouth=='smile': stroke([(-.075,mz+.018),(-.03,mz-.006),(.03,mz-.006),(.075,mz+.018)],[.001,.0065,.0065,.001],mc)
    else: stroke([(-.06,mz),(0,mz-.004),(.06,mz)],[.001,.0065,.001],mc)
    stroke([(-.03,mz-.075),(.0,mz-.082),(.03,mz-.075)],[.001,.004,.001],tuple(shade)+(255,))
    if scar: stroke([(-.03,.10),(-.2,-.06),(-.44,-.40)],[.002,.011,.002],tuple((np.array(shade)*.86).astype(int))+(255,)); [stroke([(a-.03,b-.04),(a+.03,b+.035)],[.001,.007,.001],tuple((np.array(shade)*.80).astype(int))+(255,)) for a,b in ((-.37,-.31),(-.075,.05))]
    if mask: mask(X,poly,stroke)
    os.makedirs(FACES,exist_ok=True); im.resize((1024,1024),1).save(FACES+name+'.png')
