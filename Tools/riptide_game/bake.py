# The full model's surface, painted onto the light one: colour, relief, metal and roughness, crew cloth, glow, shade in the folds.
import sys; sys.path[:0]=['/tmp/claude-0/s/971233067352/scratchpad/game/rt','/tmp/claude-0/s/971233067352/scratchpad/game']
from kit import *; import pickle,time
T0=time.time(); say=lambda *a:print(*a,round(time.time()-T0,1),flush=True)
R='/tmp/claude-0/s/971233067352/scratchpad/game/rt/'; O=dict(a.split('=') for a in sys.argv[1:] if '=' in a); SZ=int(O.get('size',2048)); PASS=O.get('pass','base,orm,glow,normal,ao').split(',')
bpy.ops.wm.open_mainfile(filepath=R+'bind.blend'); sc=bpy.context.scene; D=pickle.load(open(R+'low.pkl','rb')); P=D['parts']
off=lambda i:np.array([(i%22)*3.,(i//22)*3.,0])
V=[];F=[];pid=[];n=0
for i,p in enumerate(P): V.append(p['v']+off(i)); F.append(p['f']+n); pid+=[i]*len(p['f']); n+=len(p['v'])
V=np.concatenate(V); F=np.concatenate(F); pid=np.array(pid)
import os
uvf=R+'uv.npz'
me=bpy.data.meshes.new('low'); me.from_pydata(V.tolist(),[],F.tolist()); me.shade_smooth(); lo=bpy.data.objects.new('low',me); sc.collection.objects.link(lo); me.set_sharp_from_angle(angle=math.radians(60)); assert len(me.polygons)==len(F)
bpy.ops.object.select_all(action='DESELECT'); lo.select_set(True); bpy.context.view_layer.objects.active=lo
if 'unwrap' in O:
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(60),island_margin=0,area_weight=.6,scale_to_bounds=False); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    u=np.empty(len(me.loops)*2,'f4'); me.uv_layers[0].data.foreach_get('uv',u); u=u.reshape(-1,3,2); big=dict(helm_skull=1.7,visor=1.8,comb=1.4,breast=1.3,locks=.8,shirt=.6,sleeve=.8,blade=.85,coat_lining=.55,coat=.8,wrap=.7,fit=.8)
    k=np.array([next((v for a,v in big.items() if p['base'].startswith(a)),1.) for p in P])[pid]; u*=k[:,None,None]; me.uv_layers[0].data.foreach_set('uv',u.reshape(-1))
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True,scale=True,margin_method='FRACTION',margin=.0007,shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT'); me.uv_layers[0].data.foreach_get('uv',u.reshape(-1)); u=np.empty(len(me.loops)*2,'f4'); me.uv_layers[0].data.foreach_get('uv',u); np.savez(uvf,uv=u); a=u.reshape(-1,3,2); e1,e2=a[:,1]-a[:,0],a[:,2]-a[:,0]; say('sheet used',round(float(np.abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]).sum()/2),3)); sys.exit() if O['unwrap']=='only' else 0
else: u=np.load(uvf)['uv']; me.uv_layers.new(name='uv'); me.uv_layers[0].data.foreach_set('uv',u)
cn=np.empty(len(me.loops)*3,'f4'); me.corner_normals.foreach_get('vector',cn); np.save(R+'cn.npy',cn.reshape(-1,3))
CREWED=('coat_lining','tabard','tail','cowl')
def socket(nt,b,name): s=b.inputs[name]; return s.links[0].from_socket if s.links else s
def feed(nt,dst,src):
    if isinstance(src,bpy.types.NodeSocket) and src.is_output: nt.links.new(src,dst)
    else: v=src.default_value if hasattr(src,'default_value') else src; dst.default_value=v if not (hasattr(dst.default_value,'__len__') and not hasattr(v,'__len__')) else (v,v,v,1)
def wire(mode):
    for m in {s.material for o in HI for s in o.material_slots if s.material}:
        nt=m.node_tree; b=next((x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'),None); out=next(x for x in nt.nodes if x.type=='OUTPUT_MATERIAL' and x.is_active_output)
        if b is None: print('no principled',m.name); continue
        if mode=='normal': nt.links.new(b.outputs[0],out.inputs[0]); continue
        e=nt.nodes.get('BK') or nt.nodes.new('ShaderNodeEmission'); e.name='BK'; [nt.links.remove(l) for l in list(e.inputs[0].links)]
        if mode=='base': feed(nt,e.inputs[0],socket(nt,b,'Base Color'))
        if mode=='orm':
            c=nt.nodes.new('ShaderNodeCombineColor'); feed(nt,c.inputs[0],socket(nt,b,'Metallic')); feed(nt,c.inputs[1],socket(nt,b,'Roughness')); c.inputs[2].default_value=float(m.name.split('.')[0].startswith(('lining','tabard','tail','cowl'))); nt.links.new(c.outputs[0],e.inputs[0])
        if mode=='glow': s=b.inputs['Emission Strength']; x=s.default_value if not s.links else 1.; feed(nt,e.inputs[0],socket(nt,b,'Emission Color')) if x>0 else feed(nt,e.inputs[0],0.)
        nt.links.new(e.outputs[0],out.inputs[0])
def hairmat():
    m=principled('locks',(.004,.005,.007),.42); N,L=m.node_tree.nodes,m.node_tree.links; a=N.new('ShaderNodeAttribute'); a.attribute_name='strand'; w=N.new('ShaderNodeTexNoise'); w.noise_dimensions='2D'; w.inputs['Scale'].default_value=1.; w.inputs['Detail'].default_value=3; L.new(a.outputs['Vector'],w.inputs['Vector']); sp=N.new('ShaderNodeSeparateXYZ'); L.new(a.outputs['Vector'],sp.inputs[0]); r=N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.35; r.color_ramp.elements[1].position=.68; L.new(w.outputs[0],r.inputs[0])
    mk=lambda A,B:(lambda x:(setattr(x,'data_type','RGBA'),L.new(r.outputs[0],x.inputs[0]),setattr(x.inputs[6],'default_value',(*A,1)),setattr(x.inputs[7],'default_value',(*B,1)),x)[-1])(N.new('ShaderNodeMix')); d=mk((.0018,.0022,.0032),(.016,.020,.028)); l=mk((.10,.115,.13),(.52,.56,.58)); x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(sp.outputs[2],x.inputs[0]); L.new(d.outputs[2],x.inputs[6]); L.new(l.outputs[2],x.inputs[7]); L.new(x.outputs[2],N['Principled BSDF'].inputs['Base Color']); b=N.new('ShaderNodeBump'); b.inputs['Distance'].default_value=.0016; L.new(w.outputs[0],b.inputs['Height']); L.new(b.outputs[0],N['Principled BSDF'].inputs['Normal']); return m
HI=[]
for i,p in enumerate(P):
    if p['name']=='locks':
        o=mesh('locks',p['v'],p['f'],mat=hairmat()); k=np.arange(len(p['v'])); a=o.data.attributes.new('strand','FLOAT_VECTOR','POINT'); s=(k%6).astype(float); s=np.where(s>3,6-s,s); a.data.foreach_set('vector',np.stack([s*5.+(k//54)*7.3,(k%54)//6*.35,p['salt'].astype(float)],1).reshape(-1))
        o.data.shade_smooth()
    else: o=bpy.data.objects[p['name']]
    o.location=off(i); HI.append(o)
keep={o.name for o in HI}|{'low'}
for o in list(bpy.data.objects):
    if o.name not in keep: bpy.data.objects.remove(o)
for o in HI: # each point remembers where it stood, so grain and wear fall exactly where they did
    o.data=o.data.copy() if o.data.users>1 else o.data
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in HI]; bpy.context.view_layer.objects.active=HI[0]; bpy.ops.object.convert(target='MESH')
for o in HI:
    q=np.empty(len(o.data.vertices)*3,'f4'); o.data.vertices.foreach_get('co',q); o.data.attributes.new('opos','FLOAT_VECTOR','POINT').data.foreach_set('vector',q)
    if len(o.data.uv_layers) and 'UVMap' not in o.data.uv_layers: print('uv names',o.name,[u.name for u in o.data.uv_layers])
for m in {x.material for o in HI for x in o.material_slots if x.material}:
    nt=m.node_tree
    for t in [x for x in nt.nodes if x.type=='TEX_COORD']:
        for l in list(t.outputs['Object'].links): a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name='opos'; nt.links.new(a.outputs['Vector'],l.to_socket)
# the full model's pieces must face the way the light ones do, or the paint comes out blank
import bmesh; from mathutils.bvhtree import BVHTree; from mathutils import Vector; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
nf=0
for o,p in zip(HI,P):
    if p['base'] in('tabard','tail0','tail1'): # both faces of a hanging cloth
        d=o.data; n=len(d.vertices); q=np.empty(n*3,'f4'); d.vertices.foreach_get('co',q); q=q.reshape(-1,3); N_=np.empty(n*3,'f4'); d.vertices.foreach_get('normal',N_); N_=N_.reshape(-1,3); e=d.copy(); e.flip_normals(); d.vertices.foreach_set('co',(q+N_*.0005).reshape(-1)); e.vertices.foreach_set('co',(q-N_*.0005).reshape(-1)); b=bmesh.new(); b.from_mesh(d); b.from_mesh(e); b.to_mesh(d); b.free(); continue
    d=o.data; fc=np.empty(len(d.polygons)*3,'f4'); d.polygons.foreach_get('center',fc); fc=fc.reshape(-1,3); fn=np.empty(len(d.polygons)*3,'f4'); d.polygons.foreach_get('normal',fn); fn=fn.reshape(-1,3); ls=np.empty(len(d.polygons),int); d.polygons.foreach_get('loop_start',ls); lv=np.empty(len(d.loops),int); d.loops.foreach_get('vertex_index',lv); ed=np.empty(len(d.edges)*2,int); d.edges.foreach_get('vertices',ed); ed=ed.reshape(-1,2); m=len(d.vertices)
    sh=connected_components(coo_matrix((np.ones(len(ed)),(ed[:,0],ed[:,1])),shape=(m,m)),directed=False)[1][lv[ls]]; bv=BVHTree.FromPolygons(p['v'].tolist(),p['f'].tolist()); order=np.argsort(sh,kind='stable'); cut=np.r_[0,np.flatnonzero(np.diff(sh[order]))+1,len(order)]; flip=[]
    for k in range(len(cut)-1):
        i=order[cut[k]:cut[k+1]]; pick=i[np.linspace(0,len(i)-1,min(60,len(i))).astype(int)]; v=0
        for x in pick: h=bv.find_nearest(Vector(fc[x])); v+=0 if h[1] is None else float(h[1]@Vector(fn[x]))
        if v<0: flip.append(i)
    if flip:
        nf+=len(flip); b=bmesh.new(); b.from_mesh(d); b.faces.ensure_lookup_table(); bmesh.ops.reverse_faces(b,faces=[b.faces[int(x)] for x in np.concatenate(flip)]); b.to_mesh(d); b.free()
say('faced to match',nf)
HI[0].select_set(True); bpy.context.view_layer.objects.active=next(o for o in HI if 'UVMap' in o.data.uv_layers); bpy.ops.object.join(); HI=[bpy.context.view_layer.objects.active]; u_=HI[0].data.uv_layers; u_.active=u_['UVMap']; u_['UVMap'].active_render=True
say('laid out',len(HI),len(HI[0].data.polygons),[u.name for u in u_])
sc.render.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.use_adaptive_sampling=False; c.use_denoising=False; sc.render.threads_mode='AUTO'; bk=sc.render.bake; bk.margin=8; bk.margin_type='EXTEND'; sc.view_settings.view_transform='Standard'
lm=bpy.data.materials.new('lowm'); lm.use_nodes=True; me.materials.append(lm); tn=lm.node_tree.nodes.new('ShaderNodeTexImage'); lm.node_tree.nodes.active=tn
for q in PASS:
    im=bpy.data.images.new('b_'+q,SZ,SZ,float_buffer=True,alpha=False); im.colorspace_settings.name='Non-Color'; tn.image=im; bpy.ops.object.select_all(action='DESELECT')
    if q=='ao':
        for o in HI: o.hide_render=True
        from write import tuck,under; Q_=[dict(p) for p in P]; tuck(Q_); under(Q_); V=np.concatenate([p['v']+off(i) for i,p in enumerate(Q_)])
        a=V-np.concatenate([np.repeat(off(i)[None],len(p['v']),0) for i,p in enumerate(P)]); me.vertices.foreach_set('co',a.reshape(-1)); me.update(); lo.select_set(True); bpy.context.view_layer.objects.active=lo; c.samples=int(O.get('ao',24)); (sc.world or bpy.data.worlds.new('w')).light_settings.distance=.25; bpy.ops.object.bake(type='AO',use_clear=True,margin=8)
    else:
        wire(q); [o.select_set(True) for o in HI]; lo.select_set(True); bpy.context.view_layer.objects.active=lo; c.samples=4 if q!='normal' else 6
        bpy.ops.object.bake(type='NORMAL' if q=='normal' else 'EMIT',use_selected_to_active=True,cage_extrusion=.006,max_ray_distance=.030,normal_space='TANGENT',use_clear=True,margin=8)
    a=np.empty(SZ*SZ*4,'f4'); im.pixels.foreach_get(a); np.save(R+'bk_%s.npy'%q,a.reshape(SZ,SZ,4)[::-1,:,:3].astype('f2')); bpy.data.images.remove(im); say(q)
say('END')
