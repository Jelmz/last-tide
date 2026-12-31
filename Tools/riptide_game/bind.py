# Riptide, built standing exactly as the game's own skeleton rests, every piece knowing which joints carry it.
import sys; sys.argv=[sys.argv[0],'pose=bind']; sys.path[:0]=['/tmp/claude-0/s/971233067352/scratchpad/game/rt','/tmp/claude-0/s/971233067352/scratchpad/game']
import riptide as rp, forge, kit, rig, helm, face, pickle, builtins
from riptide import *; from glbread import Glb
G=Glb('/tmp/claude-0/s/971233067352/scratchpad/names/Import/fighters/mill.glb'); g=lambda n:G.J[G.id[n]]
rp.POSES['bind']=dict(up={},root=(0,0,0),L=None,R=None,gust=.45,claw=(16,30,24),haft=None); rp.WHICH='bind'
def aim(a,b,pa,pb): return rp.frame(b,pb)@rp.frame(a,pa).T # turns direction a into b, keeping the way it bends
def posed(q): # limbs laid along the game's limbs
    W={b:np.eye(3) for b in BONES}
    for k,s in (('L',1),('R',-1)):
        u,v=J0[k+'_Forearm']-J0[k+'_UpperArm'],J0[k+'_Hand']-J0[k+'_Forearm']; U,V=g(k+'_Forearm')-g(k+'_UpperArm'),g(k+'_Hand')-g(k+'_Forearm'); W[k+'_UpperArm']=aim(u,U,v,V); W[k+'_Forearm']=aim(v,V,-u,-U)
        f=unit(J0[k+'_HandEnd']-J0[k+'_Hand']); n=np.array([s,.10,0]); F=unit(g(k+'_Finger2')-g(k+'_Hand')); th=unit(g(k+'_Finger1')-g(k+'_Finger4')); N=np.cross(th,F)*s; N=N if N@V*0+N[0]*s>0 else -N; W[k+'_Hand']=aim(f,F,n,N)
        a,b,c=[J0[k+x] for x in ('_Thigh','_Calf','_Foot')]; A_,B_,C_=[g(k+x) for x in ('_Thigh','_Calf','_Foot')]; p=np.array([s*.22,-1,0]); W[k+'_Thigh']=aim(b-a,B_-A_,p,p); W[k+'_Calf']=aim(c-b,C_-B_,p,p)
    return Pose({b:(W[PAR[b]].T@W[b] if PAR[b] else W[b]) for b in BONES},(0,0,0))
from rig import J0,BONES,PAR,IX; rp.posed=posed
REC={}; CTX=[None]
_mesh=kit.mesh; _put=forge.put
def put(name,v,f,mat,bone=None,uv=None,W=None,attrs=None,smooth=True):
    o=_put(name,v,f,mat,bone,uv,W,attrs,smooth); REC[o.name]=dict(ctx=CTX[0],bone=bone,W=None if W is None else np.asarray(W,'f4'),posed=forge.PX is None)
    if bone is None and W is None and forge.PX is not None: REC[o.name]['W']=weights(np.asarray(v,'f8')).astype('f4')
    return o
def within(mod,fn,tag):
    old=getattr(mod,fn)
    def f(*a,**k): keep=CTX[0]; CTX[0]=tag(*a,**k) if callable(tag) else tag; r=old(*a,**k); CTX[0]=keep; return r
    setattr(mod,fn,f)
for m in (forge,rp,helm,face,sys.modules['face']):
    if hasattr(m,'put'): m.put=put
rp.A=lambda s,deg:(0.,s*60*.22,0.) # still air, a breath from in front
within(rp,'weapon','weapon'); within(helm,'helm','Head'); within(helm,'mane','Head'); within(rp,'head','Head'); within(rp,'hand',lambda k,*a:k+'_Hand')
# fingers: bent and named like the game's
import inspect,re
t_=open(R+'riptide.py').read(); src=t_[t_.index('def hand('):t_.index('def weapon(')]
def fix(src):
    a="a=math.radians(curl_[j]*(1+.05*(i-1)))+ (0)"; assert a in src; src=src.replace(a,"FING('%s_Finger%d%s'%(k,i+1,'' if j==0 else j),p); a=math.radians(BEND[k][i][j])")
    a="a=math.radians(c_); d2=d*math.cos(a)"; assert a in src; return src.replace(a,"FING('%s_Finger0%s'%(k,'' if j==0 else j),p); a=math.radians(c_); d2=d*math.cos(a)")
FJ={}
def FING(n,p): FJ[n]=np.array(p,float); CTX[0]=n
BEND={}; THUMB={}
for k,s in (('L',1),('R',-1)):
    F=unit(g(k+'_Finger2')-g(k+'_Hand')); th=unit(g(k+'_Finger1')-g(k+'_Finger4')); N=np.cross(th,F); N=N if N[0]*s>0 else -N; BEND[k]=[]
    for i in range(1,5):
        q=[g('%s_Finger%d%s'%(k,i,x)) for x in ('','1','2')]; d0=F; r=[]
        for a,b in ((q[0],q[1]),(q[1],q[2])): d=unit(b-a); an=math.degrees(math.atan2(-(d@N),d@F)); r.append(an-sum(r))
        BEND[k].append(r+[max(4.,r[1]*.8)])
    q=[g('%s_Finger0%s'%(k,x)) for x in ('','1','2')]; d=unit(q[1]-q[0]); THUMB[k]=(d@F,d@th,-(d@N),12,12)
print('bends',{k:[[round(x) for x in y] for y in v] for k,v in BEND.items()},{k:np.round(v,2) for k,v in THUMB.items()})
ns=vars(rp); ns.update(FING=FING,BEND=BEND); exec(fix(src),ns); hand0=rp.hand
def hand(k,c,t):
    keep=CTX[0]; CTX[0]=k+'_Hand'; r=hand0(k,c,THUMB[k]); CTX[0]=keep; HAND[k]=r; return r
HAND={}; rp.hand=hand
# the haft behind his grip is no longer than the old weapon's, so it clears his body in every movement
w_=t_[t_.index('def weapon('):t_.index('def belts(')]
for a_,b_ in (("(-.80,.0172),(-1.18,.0165)","(-.62,.0172),(-.82,.0165)"),("np.linspace(-.445,-1.17,320)","np.linspace(-.445,-.81,200)"),("[(-1.165,.0195),(-1.18,.0265),(-1.20,.0265),(-1.21,.021),(-1.27,.022),(-1.285,.029),(-1.305,.025),(-1.33,.016),(-1.42,.0005)]","[(-.805,.0195),(-.82,.0265),(-.84,.0265),(-.85,.021),(-.91,.022),(-.925,.029),(-.945,.025),(-.97,.016),(-1.06,.0005)]")): assert w_.count(a_)==1,a_; w_=w_.replace(a_,b_)
exec(w_,ns)
within(rp,'weapon','weapon')
weapon0=rp.weapon
def weapon(o,ax,edge): # gripped where the game grips
    w,f,n,th=HAND['R']; B=G.bind[G.id['weapon']][:3,:3]; p=w+f*.086-n*.0345; FJ['weapon']=p; a=unit(B[:,2]); print('haft against thumb side',round(float(a@unit(th)),2)); weapon0(p+a*.62,a,B[:,0])
rp.weapon=weapon
if __name__=='__main__':
    reset(); rp.build(); PX=rp.PX
    for o in bpy.data.objects:
        if o.type in('MESH','CURVES') and o.name not in REC: REC[o.name]=dict(ctx='Head',bone='Head',W=None,posed=True)
    J={b:PX.j(b) for b in BONES}; J.update(FJ); pickle.dump(dict(rec=REC,J=J,hand={k:[np.array(x) for x in v] for k,v in HAND.items()}),open(R+'bind.pkl','wb'))
    for k in ('Pelvis','Head','L_UpperArm','L_Hand','L_Finger1','L_Finger12','R_Foot','weapon'): print(k,np.round(J[k],3),'game',np.round(g(k),3))
    k_=[im for im in bpy.data.images if im.source=='GENERATED' or im.is_dirty]; [im.pack() for im in k_ if im.size[0]]; print('pictures kept',len(k_))
    bpy.ops.wm.save_as_mainfile(filepath=R+'bind.blend',compress=False); rp.render('front',700,900,8); say('END')
