# bind.py WHO : the full model, standing exactly as the game's own skeleton rests, every piece knowing which joints carry it.
import sys; WHO=sys.argv[1]; D='/tmp/claude-0/s/971233067352/scratchpad/game/'; sys.argv=[sys.argv[0],'pose=bind']+sys.argv[2:]; sys.path[:0]=[D+WHO,D,D+'cast']
import importlib,pickle,types; from cfg import CFG; C=CFG[WHO]
import base,forge,kit,rig,face; mod=importlib.import_module(C['mod']); from base import *; from glbread import Glb; import cast_parts as cp
R=kit.R; assert R==D+WHO+'/',R
G=Glb(D+'../names/Import/fighters/%s.glb'%C['gl']); g=lambda n:G.J[G.id[n]]
from rig import J0,BONES,PAR,IX
MODS=[m for m in list(sys.modules.values()) if getattr(m,'__file__',None) and m.__file__.startswith(D+WHO)]+[sys.modules['__main__']]
def everywhere(name,new,old=None):
    for m in MODS:
        if name in vars(m) and (old is None or vars(m)[name] is old): setattr(m,name,new)
def turn(a,b,pa,pb): return base.frame(b,pb)@base.frame(a,pa).T
def posed(q=None): # limbs laid along the game's limbs
    W={b:np.eye(3) for b in BONES}
    for k,s in (('L',1),('R',-1)):
        u,v=J0[k+'_Forearm']-J0[k+'_UpperArm'],J0[k+'_Hand']-J0[k+'_Forearm']; U,V=g(k+'_Forearm')-g(k+'_UpperArm'),g(k+'_Hand')-g(k+'_Forearm'); W[k+'_UpperArm']=turn(u,U,v,V); W[k+'_Forearm']=turn(v,V,-u,-U)
        f=unit(J0[k+'_HandEnd']-J0[k+'_Hand']); n=np.array([s,-.15,0]); F=unit(g(k+'_Finger2')-g(k+'_Hand')); th=unit(g(k+'_Finger1')-g(k+'_Finger4')); N=np.cross(th,F); N=N if N[0]*s>0 else -N; W[k+'_Hand']=turn(f,F,n,N)
        a,b,c=[J0[k+x] for x in ('_Thigh','_Calf','_Foot')]; A_,B_,C_=[g(k+x) for x in ('_Thigh','_Calf','_Foot')]; p=np.array([s*.22,-1,0]); W[k+'_Thigh']=turn(b-a,B_-A_,p,p); W[k+'_Calf']=turn(c-b,C_-B_,p,p)
        W[k+'_Foot']=np.eye(3); W[k+'_Toe0']=np.eye(3)
    return Pose({b:(W[PAR[b]].T@W[b] if PAR[b] else W[b]) for b in BONES},(0,0,0))
q=dict(base.POSES['stand']); q.update(root=(0,0,0),gust=.4,wind=(.0,0.)); base.POSES['bind']=q; mod.POSES['bind']=q
everywhere('pose',lambda *a:posed()); everywhere('posed',posed); everywhere('WHICH','bind'); everywhere('A',lambda s,deg:(0.,.18*60*.5,0.))
if hasattr(base,'grip'): everywhere('grip',lambda P,*a,**k:P)
REC={}; CTX=[None]; FORCE=[None]; FJ={}; FW={}
_put=forge.put
RENAME=[None]
def put(name,v,f,mat,bone=None,uv=None,W=None,attrs=None,smooth=True):
    name=RENAME[0] or name
    o=_put(name,v,f,mat,bone,uv,W,attrs,smooth); r=REC[o.name]=dict(ctx=CTX[0],force=FORCE[0],bone=bone,W=None if W is None else np.asarray(W,'f4'),fw=FW.pop(name,None),posed=forge.PX is None)
    if bone is None and W is None and forge.PX is not None: r['W']=weights(np.asarray(v,'f8')).astype('f4')
    return o
everywhere('put',put,_put)
def forced(m,fn,tag):
    old=getattr(m,fn)
    def f(*a,**k): keep=FORCE[0]; t=tag(*a,**k) if callable(tag) else tag; FORCE[0]=t or keep; r=old(*a,**k); FORCE[0]=keep; return r
    everywhere(fn,f,old)
# ---- fingers: laid along the game's, each bone of them its own joint
def rodr(a,b): a,b=unit(a),unit(b); v=np.cross(a,b); c=a@b; K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c)
def FIN(k,fi,p,idx,jj,tip,wt):
    H=posed().R[k+'_Hand']; n=['%s_Finger%d%s'%(k,4-fi,x) for x in ('','1','2')]; a,b,c=[g(x) for x in n]; d=[H.T@unit(b-a),H.T@unit(c-b)]; d.append(rodr(d[0],d[1])@d[1]*.7+d[1]*.3); m=[jj[1]-jj[0],jj[2]-jj[1],tip-jj[2]]; Rz=[rodr(x,y) for x,y in zip(m,d)]
    print(n[0],'bends',[int(round(math.degrees(math.acos(np.clip(unit(x)@unit(y),-1,1))))) for x,y in zip(m,d)],end='  ')
    J_=[np.array(jj[0],float)]; J_.append(J_[0]+Rz[0]@m[0]); J_.append(J_[1]+Rz[1]@m[1]); w=[wt[0]*(1-wt[1]),wt[0]*wt[1]*(1-wt[2]),wt[0]*wt[1]*wt[2]]; y=p[idx]*(1-sum(w))[:,None]
    P=posed()
    for z in range(3): y=y+w[z][:,None]*((p[idx]-jj[z])@Rz[z].T+J_[z]); FJ[n[z]]=P.rigid(J_[z],k+'_Hand'); a_=FWA.setdefault(n[z],np.zeros(len(p))); a_[idx]=np.maximum(a_[idx],w[z])
    return y
FWA={}
def FEND(k,A,D): # the finger weights, spread like the skin was
    X=np.stack(list(FWA.values()),1); n=list(FWA)
    for _ in range(6): X=.4*X+.6*(D@(A@X))
    FW['glove_'+k]=(n,X.astype('f4')); FWA.clear()
gm=sys.modules[C['glovemod']]; t_=open(R+C['glovemod']+'.py').read(); a=t_.index('def glove('); src=t_[a:]; src=src[:src.index('\n# ----',10)] if '\n# ----' in src else src; e=[m.start() for m in __import__('re').finditer(r'\n(?=def |[A-Za-z_#])',src)]; src=src[:e[0]] if e else src
src=src if C.get('caps',True) else src.replace("caps and lathe('thimble'","caps and lathe('thimbl_'")
i=src.index('        for z in (2,1,0): r=y-jj[z]'); j=src.index('\n',i); src=src[:i]+'        print(end="",flush=True); y=FIN(k,fi,p,idx,jj,tip,wt)'+src[j:]
a="    fn=np.cross(q[f[:,1]]-q[f[:,0]]"; assert src.count(a)==1; src=src.replace(a,"    FEND(k,A,D)\n"+a)
for a in ("lathe('thimble'","lathe('nail'"):
    if a in src: src=src.replace(a,"FORCE.__setitem__(0,'%s_Finger%d2'%(k,4-fi)); "+a); src=src.replace("\n    return tips","\n    FORCE[0]=None\n    return tips")
vars(gm).update(FIN=FIN,FEND=FEND,FORCE=FORCE); exec(src,vars(gm)); [setattr(m,'glove',gm.glove) for m in MODS if hasattr(m,'glove')]
HOLD={}
def grip(k='R'): P=posed(); q=[P.rigid(J0[k+'_Hand'],k+'_Hand')]; return g('weapon')-g(k+'_Hand')+q[0],G.bind[G.id['weapon']][:3,:3]
ENV=types.SimpleNamespace(**{k:v for k,v in globals().items()})
getattr(cp,'before_'+WHO)(ENV)
if __name__=='__main__':
    reset(); mod.build(); PX=forge.PX
    for o in bpy.data.objects:
        if o.type in('MESH','CURVES') and o.name not in REC: REC[o.name]=dict(ctx='Head',force=None,bone='Head',W=None,fw=None,posed=True)
    if 'sim' in A_: print('SIM DONE',A_['sim'],flush=True); sys.exit()
    J={b:PX.j(b) for b in BONES}; J.update(FJ); pickle.dump(dict(rec=REC,J=J,extra=ENV.__dict__.get('EXTRA',{})),open(R+'bind.pkl','wb'))
    print()
    for k in ('Pelvis','Head','L_UpperArm','L_Hand','L_Finger1','L_Finger12','L_Finger02','R_Foot','weapon'): k in J and print(k,np.round(J[k],3),'game',np.round(g(k),3))
    k_=[im for im in bpy.data.images if im.source=='GENERATED' or im.is_dirty]; [im.pack() for im in k_ if im.size[0]]; print('pictures kept',len(k_))
    bpy.ops.wm.save_as_mainfile(filepath=R+'bind.blend',compress=False)
    import stage; stage.PX=PX
    for v in ('front','back'): stage.render(v,560,800,8)
    print('END',flush=True)
