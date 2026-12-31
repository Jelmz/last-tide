# A cloak that passes through itself, laid out again: going round the body it may fold in and out but never back on itself.
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
from scipy.ndimage import gaussian_filter,gaussian_filter1d
def crossings(V):
    r,c=V.shape[:2]; g=np.arange(r*c).reshape(r,c); a,b,d,e=g[:-1,:-1].ravel(),g[:-1,1:].ravel(),g[1:,1:].ravel(),g[1:,:-1].ravel(); f=np.concatenate([np.stack([a,b,d],1),np.stack([a,d,e],1)]); t=BVHTree.FromPolygons(V.reshape(-1,3).tolist(),f.tolist()); o=np.array(t.overlap(t)).reshape(-1,2); o=o[o[:,0]<o[:,1]]
    if not len(o): return 0,None
    s=(f[o[:,0]][:,:,None]==f[o[:,1]][:,None,:]).any((1,2)); o=o[~s]; hit=np.zeros(r*c,bool); hit[f[o].ravel()]=1; return len(o),hit.reshape(r,c)
def untangle(V,c,least=.0009): # c: the axis it goes round; least: how far each point must be further round than the last, in metres
    V=np.array(V,float); d=V[...,:2]-np.asarray(c)[:2]; rr=np.linalg.norm(d,axis=-1); th=np.unwrap(np.arctan2(d[...,0],-d[...,1]) if 0 else np.arctan2(d[...,0],d[...,1]),axis=1); sg=np.sign(th[:,-1]-th[:,0])[:,None]; th=th*sg; m=th.shape[1]//2
    step=least/np.maximum(rr,.08); k=np.cumsum(step,1); q=th-k; up=np.maximum.accumulate(q,1); dn=np.minimum.accumulate(q[:,::-1],1)[:,::-1]; mid=(up+dn)/2+k # halfway between the two ways of straightening it
    mid=gaussian_filter1d(mid,1.2,axis=1,mode='nearest'); moved=np.abs(mid-th)*rr; near=gaussian_filter((moved>.002).astype(float),(3,4))>.03; r2=np.where(near,gaussian_filter(rr,(1.5,4),mode='nearest'),rr); a=gaussian_filter(near.astype(float),(1.5,1.5)); r2=rr*(1-a)+r2*a; th2=mid*sg; W=V.copy(); W[...,0]=c[0]+np.sin(th2)*r2; W[...,1]=c[1]+np.cos(th2)*r2
    return gaussian_filter(W,(.8,.8,0),mode='nearest'),moved.max()
