# Looks at the finished game file: its own skeleton, its own movements, its own painted maps.
import sys; sys.path[:0]=['/tmp/claude-0/s/971233067352/scratchpad/game','/tmp/claude-0/s/971233067352/scratchpad/rip']
from kit import *; from glbread import *
D='/tmp/claude-0/s/971233067352/scratchpad/game/'; O=dict(a.split('=') for a in sys.argv[1:] if '=' in a); G=Glb(D+O.get('who','mill')+'.glb'); T=D+'maps/hero_%s'%O.get('who','mill')
p=G.g['meshes'][0]['primitives'][0]; a=p['attributes']; zu=lambda v:np.stack([v[:,0],-v[:,2],v[:,1]],1); V=zu(G.read(a['POSITION']).astype(float)); N=zu(G.read(a['NORMAL']).astype(float)); UV=G.read(a['TEXCOORD_0']).astype(float); JI=G.read(a['JOINTS_0']).astype(int); W=G.read(a['WEIGHTS_0']).astype(float); F=G.read(p['indices']).reshape(-1,3).astype(int)
def mat(crew=None):
    m=principled('game'); nt=m.node_tree; L=nt.links; b=nt.nodes['Principled BSDF']
    def im(s,cs): t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(T+s,check_existing=True); t.image.colorspace_settings.name=cs; return t
    c=im('_c.png','sRGB'); o=im('_orm.png','Non-Color'); n=im('_n.png','Non-Color'); k=im('_k.png','Non-Color'); s=nt.nodes.new('ShaderNodeSeparateColor'); L.new(o.outputs[0],s.inputs[0]); L.new(s.outputs[1],b.inputs['Roughness']); L.new(s.outputs[2],b.inputs['Metallic'])
    x=nt.nodes.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=.85; L.new(c.outputs[0],x.inputs[6]); g=nt.nodes.new('ShaderNodeCombineColor'); [L.new(s.outputs[0],g.inputs[i]) for i in range(3)]; L.new(g.outputs[0],x.inputs[7]); last=x.outputs[2]
    sk=nt.nodes.new('ShaderNodeSeparateColor'); L.new(k.outputs[0],sk.inputs[0])
    if crew: # the crew cloth keeps its light and dark and takes the other colour
        bw=nt.nodes.new('ShaderNodeRGBToBW'); L.new(last,bw.inputs[0]); r=nt.nodes.new('ShaderNodeMix'); r.data_type='RGBA'; r.blend_type='MULTIPLY'; r.inputs[0].default_value=1; mu=nt.nodes.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=24.; L.new(bw.outputs[0],mu.inputs[0]); h=nt.nodes.new('ShaderNodeCombineColor'); [L.new(mu.outputs[0],h.inputs[i]) for i in range(3)]; L.new(h.outputs[0],r.inputs[6]); r.inputs[7].default_value=(*crew,1); y=nt.nodes.new('ShaderNodeMix'); y.data_type='RGBA'; L.new(sk.outputs[0],y.inputs[0]); L.new(last,y.inputs[6]); L.new(r.outputs[2],y.inputs[7]); last=y.outputs[2]
    L.new(last,b.inputs['Base Color']); q=nt.nodes.new('ShaderNodeNormalMap'); L.new(n.outputs[0],q.inputs[1]); L.new(q.outputs[0],b.inputs['Normal']); hs=nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value=4.; L.new(c.outputs[0],hs.inputs['Color']); cl=nt.nodes.new('ShaderNodeMix'); cl.data_type='RGBA'; cl.clamp_result=True; cl.inputs[0].default_value=0.; L.new(hs.outputs[0],cl.inputs[6]); L.new(cl.outputs[2],b.inputs['Emission Color']); e=nt.nodes.new('ShaderNodeMath'); e.operation='MULTIPLY'; e.inputs[1].default_value=2.6; L.new(sk.outputs[1],e.inputs[0]); L.new(e.outputs[0],b.inputs['Emission Strength']); return m
_mt={}
def fighter(name,t,at_=(0,0,0),turn=0.,crew=None,sway=None):
    M=G.bind if name=='bind' else __import__('swing').swung(G,name,t) if 'swing' in O else at(G,name,t); M=M.copy(); K=np.array([x@np.linalg.inv(b) for x,b in zip(M,G.bind)]); v=np.zeros_like(V); n=np.zeros_like(N)
    for c in range(4): q=K[JI[:,c]]; v+=W[:,c,None]*(np.einsum('nij,nj->ni',q[:,:3,:3],V)+q[:,:3,3]); n+=W[:,c,None]*np.einsum('nij,nj->ni',q[:,:3,:3],N)
    r=math.radians(turn); Rz=np.array([[math.cos(r),-math.sin(r),0],[math.sin(r),math.cos(r),0],[0,0,1]]); v=v@Rz.T+np.array(at_); n=n@Rz.T; n/=np.linalg.norm(n,axis=1,keepdims=True); crew in _mt or _mt.update({crew:mat(crew)})
    o=mesh('f',v,F,uv=np.stack([UV[:,0],1-UV[:,1]],1),mat=_mt[crew]); o.data.normals_split_custom_set_from_vertices(n.tolist()); return v
