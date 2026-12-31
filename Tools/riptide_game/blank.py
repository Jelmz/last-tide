import sys,pickle,numpy as np
D='/tmp/claude-0/s/971233067352/scratchpad/game/'
for w in sys.argv[1:]:
    P=pickle.load(open(D+w+'/low.pkl','rb'))['parts']; U=np.load(D+w+'/uv.npz')['uv'].reshape(-1,3,2); b=np.load(D+w+'/bk_base.npy',mmap_mode='r'); S=b.shape[0]; m=0; out=[]; tot=0; bad=0
    if sum(len(p['f']) for p in P)!=len(U): print(w,'sheet and shape differ'); continue
    r=np.random.RandomState(0)
    for p in P:
        k=len(p['f']); u=U[m:m+k]; m+=k; a=p['v'][p['f']]; ar=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)*.5; n=4000 if ar.sum()>.02 else 60; i=r.choice(k,n,p=ar/ar.sum()); q=r.dirichlet((1,1,1),n); x=(u[i]*q[...,None]).sum(1); c=np.asarray(b[((1-x[:,1])*S).astype(int).clip(0,S-1),(x[:,0]*S).astype(int).clip(0,S-1)]).sum(1); f=(c<float(__import__("os").environ.get("LIM","1e-5"))).mean(); tot+=ar.sum(); bad+=f*ar.sum()
        if f*ar.sum()>.0004: out.append((p['name'],round(float(f*100),1),round(float(f*ar.sum()*1e4))))
    print(w,S,'unpainted %.2f%%'%(100*bad/tot),sorted(out,key=lambda t:-t[2])[:14])
