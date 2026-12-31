# The game's file: the old skeleton's names, turns and movements; Riptide's own proportions, shape and paint.
import sys; WHO=sys.argv[1]; D0='/tmp/claude-0/s/971233067352/scratchpad/game/'; sys.path[:0]=[D0,D0+'cast']; from cfg import CFG; C_=CFG[WHO]
from glbread import *; import pickle; from PIL import Image
R=D0+WHO+'/'; OUT=D0+C_['gl']+'.glb'
G=Glb('/tmp/claude-0/s/971233067352/scratchpad/names/Import/fighters/%s.glb'%C_['gl']); D=pickle.load(open(R+'low.pkl','rb')); J=D['J']; P=D['parts']; more(G,C_.get('strands')); g=G.g
WEAPON=('blade','foam','cog','spoke','heart','fit','wrap','haftchain')
RISE=C_.get('rise',{}); import cast_low; SWING=getattr(cast_low,'swing_'+WHO,None)
def write(path,V,N,UV,JI,WE,F,name,lift=0.):
    B=G.bind.copy(); B[:,:3,3]=J; ib=np.array([np.linalg.inv(np.linalg.inv(Z)@b) for b in B]); loc=[]
    out=dict(asset=dict(version='2.0',generator='last tide'),scene=0,scenes=[dict(nodes=list(g['scenes'][0]['nodes']))],nodes=json.loads(json.dumps(g['nodes'])),skins=[dict(joints=G.joints)],accessors=[],bufferViews=[],materials=[dict(name=name,pbrMetallicRoughness=dict(metallicFactor=0.,roughnessFactor=.6))],animations=[]); blob=bytearray()
    g['skins'][0].get('skeleton') is not None and out['skins'][0].update(skeleton=g['skins'][0]['skeleton'])
    def acc(a,typ,ct,mm=False):
        while len(blob)%4: blob.append(0)
        a=np.ascontiguousarray(a); out['bufferViews'].append(dict(buffer=0,byteOffset=len(blob),byteLength=a.nbytes)); blob.extend(a.tobytes()); d=dict(bufferView=len(out['bufferViews'])-1,componentType=ct,count=len(a) if typ!='SCALAR' else a.size,type=typ)
        if mm: d.update(min=np.atleast_1d(a.min(0)).tolist(),max=np.atleast_1d(a.max(0)).tolist())
        out['accessors'].append(d); return len(out['accessors'])-1
    yu=lambda v:np.stack([v[:,0],v[:,2],-v[:,1]],1).astype('<f4')
    for i,j in enumerate(G.joints):
        n=out['nodes'][j]; p=G.par[i]; w=np.linalg.inv(ib[i]); l=(ib[p]@w) if p>=0 else w; n['translation']=[float(x) for x in l[:3,3]]
    out['skins'][0]['inverseBindMatrices']=acc(ib.transpose(0,2,1).reshape(-1,16).astype('<f4'),'MAT4',5126)
    bn=next(i for i,x in enumerate(out['nodes']) if 'mesh' in x); out['nodes'][bn]['mesh']=0
    out['meshes']=[dict(name='body',primitives=[dict(attributes=dict(POSITION=acc(yu(V),'VEC3',5126,True),NORMAL=acc(yu(N),'VEC3',5126),TEXCOORD_0=acc(UV.astype('<f4'),'VEC2',5126),JOINTS_0=acc(JI.astype('<u2'),'VEC4',5123),WEIGHTS_0=acc(WE.astype('<f4'),'VEC4',5126)),indices=acc(F.reshape(-1).astype('<u4'),'SCALAR',5125),material=0)])]
    pel=G.id['Pelvis']; d=np.array([J[pel][0]-G.J[pel][0],J[pel][2]-G.J[pel][2]+lift,-(J[pel][1]-G.J[pel][1])]); d[0]=0
    for a in g['animations']:
        q=dict(name=a['name'],channels=[],samplers=[])
        for c in a['channels']:
            s=a['samplers'][c['sampler']]; t=G.read(s['input'])[:,0].astype('<f4'); v=G.read(s['output']).astype('<f4'); tr=c['target']['path']=='translation'
            if tr: v=(v+d).astype('<f4')
            if tr and a['name'] in RISE: h,t0,t1=RISE[a['name']]; x=np.clip((t/t[-1]-t0)/(t1-t0),0,1); v=v.copy(); v[:,1]+=(h*x*x*(3-2*x)).astype('<f4')
            q['samplers'].append(dict(input=acc(t,'SCALAR',5126,True),output=acc(v,'VEC3' if tr else 'VEC4',5126),interpolation='LINEAR')); q['channels'].append(dict(sampler=len(q['samplers'])-1,target=c['target']))
        if SWING: SWING(globals(),a,q,acc,J,d)
        out['animations'].append(q)
    while len(blob)%4: blob.append(0)
    out['buffers']=[dict(byteLength=len(blob))]; j=json.dumps(out,separators=(',',':')).encode(); j+=b' '*(-len(j)%4); open(path,'wb').write(struct.pack('<III',0x46546C67,2,28+len(j)+len(blob))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(blob),0x004E4942)+bytes(blob))
def tuck(P): # the mail shirt tucks in under the sleeves, so the sleeve's own edge is the one that shows
    from scipy.spatial import cKDTree
    SL=np.concatenate([p['v'] for p in P if p['name'] in('sleeve_L','sleeve_R')]); T_=cKDTree(SL)
    for p in P:
        if p['name']!='shirt': continue
        v,f=p['v'],p['f']; t=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); k=np.unique(np.round(v,4),axis=0,return_inverse=True)[1].reshape(-1); N=np.zeros((k.max()+1,3)); [np.add.at(N,k[f[:,c]],t) for c in range(3)]; N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12; d,_=T_.query(v); h=np.clip((.034-d)/.016,0,1); h=h*h*(3-2*h)*np.clip((np.abs(v[:,0])-.10)/.03,0,1); p['v']=v-N[k]*(h*.011)[:,None]; print('tucked',int((h>.5).sum()),'of',len(v))
if __name__=='__main__':
    from scipy.sparse import coo_matrix, diags
    SOFT=C_['soften'] # soft layers: the bend spreads along the cloth
    for p in P:
        if p['name'] in SOFT:
            v,f=p['v'],p['f']; k=np.unique(np.round(v,4),axis=0,return_inverse=True)[1].reshape(-1); g_=k[f]; N=k.max()+1; e=np.concatenate([g_[:,[0,1]],g_[:,[1,2]],g_[:,[2,0]]]); e=np.concatenate([e,e[:,::-1]]); A=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(N,N)).tocsr(); A.data[:]=1; A=diags(1/np.asarray(A.sum(1)).reshape(-1))@A; w=np.zeros((N,p['w'].shape[1])); w[k]=p['w']
            for _ in range(SOFT[p['name']]): w=.4*w+.6*(A@w)
            p['w']=w[k].astype('f4')
    V=[];F=[];W=[];n=0
    for p in P: V.append(p['v']);F.append(p['f']+n);W.append(p['w']);n+=len(p['v'])
    V,F,W=map(np.concatenate,(V,F,W)); uv=np.load(R+'uv.npz')['uv'].reshape(-1,2); c=np.load(R+'cn.npy') # corner normals as they were painted
    key=np.concatenate([F.reshape(-1,1).astype(float),np.round(uv,6),np.round(c,3)],1); _,first,ix=np.unique(key,axis=0,return_index=True,return_inverse=True); vi=F.reshape(-1)[first]; w=W[vi]; o=np.argsort(-w,1)[:,:4]; ww=np.take_along_axis(w,o,1); ww/=ww.sum(1,keepdims=True); o=np.where(ww>0,o,0); u=uv[first].copy(); u[:,1]=1-u[:,1]
    write(OUT,V[vi],c[first],u,o,ww,ix.reshape(-1,3),'hero_'+C_['gl'],C_.get('lift',0.)); print(len(vi),'points',len(F),'triangles ->',OUT)
