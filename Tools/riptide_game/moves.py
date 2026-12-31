# Every movement, old fighter against new: feet on the ground, nothing torn, the weapon where the game expects it.
import sys; sys.path[:0]=['/tmp/claude-0/s/971233067352/scratchpad/game']
from glbread import *
D='/tmp/claude-0/s/971233067352/scratchpad/game/'; who=sys.argv[1] if len(sys.argv)>1 else 'mill'
def body(p):
    G=Glb(p); V=[];J=[];W=[];F=[];n=0
    for q in G.g['meshes'][0]['primitives']: a=q['attributes']; v=G.read(a['POSITION']).astype(float); V.append(np.stack([v[:,0],-v[:,2],v[:,1]],1)); J.append(G.read(a['JOINTS_0']).astype(int)); W.append(G.read(a['WEIGHTS_0']).astype(float)); F.append(G.read(q['indices']).reshape(-1,3).astype(int)+n); n+=len(v)
    return G,*map(np.concatenate,(V,J,W,F))
A=body('/tmp/claude-0/s/971233067352/scratchpad/names/Import/fighters/%s.glb'%who); B=body(D+who+'.glb'); ok=True
assert A[0].name==B[0].name[:len(A[0].name)] and A[0].par==B[0].par[:len(A[0].par)],'joints differ'; print('joints',len(B[0].name),'points',len(B[1]),'triangles',len(B[4]),'weights sum',B[3].sum(1).min().round(4),B[3].sum(1).max().round(4))
e=np.unique(np.sort(np.concatenate([B[4][:,[0,1]],B[4][:,[1,2]]]),1),axis=0); L0=np.linalg.norm(B[1][e[:,0]]-B[1][e[:,1]],axis=1); err=np.abs(skin(B[1],B[2],B[3],at(B[0],'idle',0,None)*0+B[0].bind,B[0].bind)-B[1]).max(); print('rest error',err)
for a in B[0].g['animations']:
    nm=a['name']; T=max(float(B[0].read(s['input']).max()) for s in a['samplers']); R=[]
    for t in np.linspace(0,T,9):
        o=[]
        for G,V,J,W,F in (A,B): M=at(G,nm,t); o.append((M,skin(V,J,W,M,G.bind),G,V))
        f=[[min(m[G.id[k+x]][2,3]-G.bind[G.id[k+x]][2,3] for x in('_Foot','_Toe0')) for k in 'LR'] for m,_,G,_ in o]; flesh=[]
        for (m,v,G,V),(_,_,J,W,_) in zip(o,(A,B)): fl=np.array([not n.startswith(('cape','sash','rag','weapon','skirt','over','hair','hang')) for n in G.name])[J[np.arange(len(J)),W.argmax(1)]]; flesh.append(v[fl][:,2].min())
        l=np.linalg.norm(o[1][1][e[:,0]]-o[1][1][e[:,1]],axis=1); st=l-L0; w=[m[G.id['weapon']] for m,_,G,_ in o]
        R.append((flesh[0],flesh[1],st.max(),np.degrees(np.arccos(np.clip(w[0][:3,2]@w[1][:3,2],-1,1))),np.linalg.norm(w[0][:3,3]-w[1][:3,3]),(st>.05).sum()))
    R=np.array(R); bad=R[:,2].max()>.12 or np.abs(R[:,0]-R[:,1]).max()>.05; ok&=not bad
    print('%-6s %.2fs lowest point old %+.3f..%+.3f new %+.3f..%+.3f | worst stretch %.3f m, edges over 5 cm %d | weapon turned %.1f deg, grip moved %.3f %s'%(nm,T,R[:,0].min(),R[:,0].max(),R[:,1].min(),R[:,1].max(),R[:,2].max(),R[:,5].max(),R[:,3].max(),R[:,4].max(),'<<<' if bad else ''))
print('ALL MOVES OK' if ok else 'LOOK AT THE MARKED ONES')
