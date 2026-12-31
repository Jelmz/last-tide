# The game's own cloth (LtBody.cpp, Swing), step for step, so hanging things can be judged here as they will hang there.
import numpy as np
from glbread import at
KINDS=[('skirt',2.2),('over',2.),('sash',1.4),('cape',1.3),('hairs',1.8),('hair',1.6),('rag',.5),('hang',.5)]
def learn(G):
    S={}
    for i,n in enumerate(G.name):
        r,_,j=n.rpartition('_')
        if r and j.isdigit():
            k=next((k for k in KINDS if n.startswith(k[0])),None)
            if k: S.setdefault(r,dict(b=[],stiff=k[1],pull=.6 if k[0]=='hang' else .22,legs=k[0] not in('rag','hang','hair','hairs')))['b'].append(i)
    return [s for s in S.values() if len(s['b'])>1]
def between(a,b): # shortest turn taking a to b
    c=float(a@b); v=np.cross(a,b)
    if c<-.99999: return -np.eye(3)
    K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c)
def swung(G,name,t,speed=None,warm=1.2,loop=None,hz=60,every=None):
    T=max(float(G.read(s['input']).max()) for a in G.g['animations'] if a['name']==name for s in a['samplers']); loop=name in('idle','run','stun','hero','spin') if loop is None else loop; speed=(5. if name=='run' else 0.) if speed is None else speed
    S=learn(G); legs=[G.id[k] for k in('L_Thigh','L_Calf','L_Foot','R_Thigh','R_Calf','R_Foot')]; h=1./hz; n=int(round((warm+t)*hz)) if loop else int(round((warm+t)*hz)); keep=.55; now=None; out=[]
    lead=at(G,'idle',0.) if not loop else None; memo={}
    for f in range(n+1):
        c=t-(n-f)*h; off=np.array([0,-speed*f*h,0]); key=round(c%T if loop else max(c,0.),4)
        if key not in memo: memo[key]=at(G,name,key)
        M=memo[key].copy() if (loop or c>=0) else lead.copy()
        if not loop and -.12<c<0: a=1+c/.12; M=lead*(1-a)+memo.setdefault(0.,at(G,name,0.))*a; u,_,v=np.linalg.svd(M[:,:3,:3]); M[:,:3,:3]=u@v
        M[:,:3,3]+=off; P=M.copy(); first=now is None
        if first: now=[[M[s['b'][j+1],:3,3].copy() for j in range(len(s['b'])-1)] for s in S]; was=[[x.copy() for x in s] for s in now]
        for q,s in enumerate(S):
            b=s['b']; par=G.par[b[0]]; hook=M[par]; Up=hook
            for j,i in enumerate(b):
                Me=M[i]; D=np.linalg.inv(M[b[j-1]] if j else hook)@Me; Mine=Up@D
                if j+1<len(b):
                    head=Mine[:3,3]; rest=(Mine@np.append((np.linalg.inv(Me)@M[b[j+1]])[:3,3],1))[:3]-head; L=np.linalg.norm(rest)
                    if L<1e-4: P[i]=Mine; Up=Mine; continue
                    tip,old=now[q][j],was[q][j]
                    if first: nx=tip
                    else:
                        nx=tip+(tip-old)*keep+rest/L*(s['stiff']/60)-np.array([0,0,s['pull']/60]); d=nx-head; nx=head+d/np.linalg.norm(d)*L
                        if s['legs']:
                            for z in (0,3):
                                for e in (0,1):
                                    A,B=M[legs[z+e],:3,3],M[legs[z+e+1],:3,3]; ab=B-A; C=A+ab*np.clip((nx-A)@ab/(ab@ab),0,1); clear=(.065 if e else .085)+.03; o=nx-C; r=np.linalg.norm(o)
                                    if 1e-5<r<clear: d=C+o/r*clear-head; nx=head+d/np.linalg.norm(d)*L
                        if nx[2]<.03: nx=nx.copy(); nx[2]=.03; d=nx-head; nx=head+d/np.linalg.norm(d)*L
                    was[q][j]=tip; now[q][j]=nx; d=nx-head; Mine=Mine.copy(); Mine[:3,:3]=between(rest/L,d/np.linalg.norm(d))@Mine[:3,:3]
                P[i]=Mine; Up=Mine
        if f==n or (every and c>=0): P[:,:3,3]-=off; out.append(P)
    return out if every else out[-1]
