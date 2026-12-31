# The full model's surface, painted onto the light one: colour, relief, metal and roughness, crew cloth, glow, shade in the folds.
import sys; WHO=sys.argv[1]; D0='/tmp/claude-0/s/971233067352/scratchpad/game/'; sys.path[:0]=[D0+WHO,D0,D0+'cast']
from cfg import CFG; C_=CFG[WHO]; import cast_low
from kit import *; import pickle,time
T0=time.time(); say=lambda *a:print(*a,round(time.time()-T0,1),flush=True)
R=D0+WHO+'/'; O=dict(a.split('=') for a in sys.argv[1:] if '=' in a); SZ=int(O.get('size',2048)); PASS=O.get('pass','base,orm,glow,normal,ao').split(',')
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
    u=np.empty(len(me.loops)*2,'f4'); me.uv_layers[0].data.foreach_get('uv',u); u=u.reshape(-1,3,2); big=C_['sheet']
    k=np.array([next((v for a,v in big.items() if p['base'].startswith(a)),1.) for p in P])[pid]; u*=k[:,None,None]; me.uv_layers[0].data.foreach_set('uv',u.reshape(-1))
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True,scale=True,margin_method='FRACTION',margin=.0007,shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT'); me.uv_layers[0].data.foreach_get('uv',u.reshape(-1)); u=np.empty(len(me.loops)*2,'f4'); me.uv_layers[0].data.foreach_get('uv',u); np.savez(uvf,uv=u); a=u.reshape(-1,3,2); e1,e2=a[:,1]-a[:,0],a[:,2]-a[:,0]; say('sheet used',round(float(np.abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]).sum()/2),3)); sys.exit() if O['unwrap']=='only' else 0
else: u=np.load(uvf)['uv']; me.uv_layers.new(name='uv'); me.uv_layers[0].data.foreach_set('uv',u)
cn=np.empty(len(me.loops)*3,'f4'); me.corner_normals.foreach_get('vector',cn); np.save(R+'cn.npy',cn.reshape(-1,3))
def socket(nt,b,name): s=b.inputs[name]; return s.links[0].from_socket if s.links else s
def feed(nt,dst,src):
    if isinstance(src,bpy.types.NodeSocket) and src.is_output: nt.links.new(src,dst)
    else: v=src.default_value if hasattr(src,'default_value') else src; dst.default_value=(tuple(v)[:len(dst.default_value)] if hasattr(v,'__len__') else v) if not (hasattr(dst.default_value,'__len__') and not hasattr(v,'__len__')) else (v,v,v,1)[:len(dst.default_value)]
def wire(mode):
    for m in {s.material for o in HI for s in o.material_slots if s.material}:
        nt=m.node_tree; b=next((x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'),None); out=next(x for x in nt.nodes if x.type=='OUTPUT_MATERIAL' and x.is_active_output)
        if b is None: # light and nothing else
            em=next((x for x in nt.nodes if x.type=='EMISSION' and x.name!='BK'),None); print('no principled',m.name,em is not None)
            b=nt.nodes.new('ShaderNodeBsdfPrincipled'); b.inputs['Roughness'].default_value=.12; b.inputs['Metallic'].default_value=0.; b.inputs['Base Color'].default_value=(.02,.02,.02,1)
            if em: feed(nt,b.inputs['Base Color'],socket(nt,em,'Color')); feed(nt,b.inputs['Emission Color'],socket(nt,em,'Color')); b.inputs['Emission Strength'].default_value=min(1.4,em.inputs['Strength'].default_value)
        if mode=='normal': nt.links.new(b.outputs[0],out.inputs[0]); continue
        e=nt.nodes.get('BK') or nt.nodes.new('ShaderNodeEmission'); e.name='BK'; [nt.links.remove(l) for l in list(e.inputs[0].links)]
        if mode=='base': feed(nt,e.inputs[0],socket(nt,b,'Base Color'))
        if mode=='base' and m.name.split('.')[0]=='scale' and b.inputs['Thin Film Thickness'].links: # the shift of colour in the scales, painted, since the game does not work it out
            t=next(x for x in nt.nodes if x.type=='ATTRIBUTE' and x.attribute_name=='tone'); r=nt.nodes.new('ShaderNodeValToRGB'); el=r.color_ramp.elements; el[0].position=.12; el[0].color=(.050,.014,.085,1); el[1].position=.92; el[1].color=(.060,.120,.030,1)
            for q_,c_ in ((.32,(.018,.026,.110,1)),(.52,(.008,.075,.085,1)),(.72,(.014,.115,.060,1))): x=el.new(q_); x.color=c_
            nt.links.new(t.outputs[2],r.inputs[0]); a=nt.nodes.new('ShaderNodeMix'); a.data_type='RGBA'; a.blend_type='ADD'; a.inputs[0].default_value=1.; feed(nt,a.inputs[6],socket(nt,b,'Base Color')); nt.links.new(r.outputs[0],a.inputs[7]); nt.links.new(a.outputs[2],e.inputs[0])
        if mode=='orm':
            c=nt.nodes.new('ShaderNodeCombineColor'); feed(nt,c.inputs[0],socket(nt,b,'Metallic')); feed(nt,c.inputs[1],socket(nt,b,'Roughness')); c.inputs[2].default_value=float(m.name.split('.')[0] in C_['crew']); nt.links.new(c.outputs[0],e.inputs[0])
        if mode=='base' and not b.inputs['Base Color'].links and max(b.inputs['Base Color'].default_value[:3])<.001 and (b.inputs['Emission Strength'].default_value>0 or b.inputs['Emission Strength'].links): feed(nt,e.inputs[0],socket(nt,b,'Emission Color'))
        if mode=='glow': # how much it shines by itself; how far light sinks into it
            c=nt.nodes.new('ShaderNodeCombineColor'); g_=nt.nodes.new('ShaderNodeVectorMath'); g_.operation='LENGTH'; feed(nt,g_.inputs[0],socket(nt,b,'Emission Color')); m_=nt.nodes.new('ShaderNodeMath'); m_.operation='MULTIPLY'; feed(nt,m_.inputs[0],g_.outputs['Value']); feed(nt,m_.inputs[1],socket(nt,b,'Emission Strength')); feed(nt,c.inputs[0],m_.outputs[0]); c.inputs[1].default_value=float(next((v for a,v in C_['soft'].items() if m.name.startswith(a)),0.)); c.inputs[2].default_value=0; nt.links.new(c.outputs[0],e.inputs[0])
        nt.links.new(e.outputs[0],out.inputs[0])
def hairmat():
    H_=C_['hair']; m=principled('locks',H_['dark'],H_.get('rough',.42)); N,L=m.node_tree.nodes,m.node_tree.links; a=N.new('ShaderNodeAttribute'); a.attribute_name='strand'; w=N.new('ShaderNodeTexNoise'); w.noise_dimensions='2D'; w.inputs['Scale'].default_value=1.; w.inputs['Detail'].default_value=3; L.new(a.outputs['Vector'],w.inputs['Vector']); sp=N.new('ShaderNodeSeparateXYZ'); L.new(a.outputs['Vector'],sp.inputs[0]); r=N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.35; r.color_ramp.elements[1].position=.68; L.new(w.outputs[0],r.inputs[0])
    mk=lambda A,B:(lambda x:(setattr(x,'data_type','RGBA'),L.new(r.outputs[0],x.inputs[0]),setattr(x.inputs[6],'default_value',(*A,1)),setattr(x.inputs[7],'default_value',(*B,1)),x)[-1])(N.new('ShaderNodeMix')); d=mk(H_['dark'],H_['light']); l=mk(tuple(np.array(H_['tip'])*.45),H_['tip']); x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(sp.outputs[2],x.inputs[0]); L.new(d.outputs[2],x.inputs[6]); L.new(l.outputs[2],x.inputs[7]); L.new(x.outputs[2],N['Principled BSDF'].inputs['Base Color']); b=N.new('ShaderNodeBump'); b.inputs['Distance'].default_value=.0016; L.new(w.outputs[0],b.inputs['Height']); L.new(b.outputs[0],N['Principled BSDF'].inputs['Normal']); return m
def threads(name,col,fat=1.,step=1): # hairs as thin solid threads, so they can be painted onto skin
    ob=bpy.data.objects[name]; c=ob.data; m=len(c.curves); q=np.empty(len(c.points)*3,'f4'); c.attributes['position'].data.foreach_get('vector',q); q=q.reshape(m,-1,3)[::step].astype(float); k=q.shape[1]; r=np.empty(len(c.points),'f4'); c.attributes['radius'].data.foreach_get('value',r); r=r.reshape(m,-1)[::step]*fat; T=np.gradient(q,axis=1); T/=np.linalg.norm(T,axis=2,keepdims=True)+1e-9; u=np.cross(T,[.3,.2,.9]); u/=np.linalg.norm(u,axis=2,keepdims=True)+1e-9; w=np.cross(T,u); m=len(q); an=np.arange(3)*2.0944; V_=q[:,:,None]+(u[:,:,None]*np.cos(an)[:,None]+w[:,:,None]*np.sin(an)[:,None])*r[:,:,None,None]; g=np.arange(m*k*3).reshape(m,k,3); h=np.roll(g,-1,2); F_=np.stack([g[:,:-1],h[:,:-1],h[:,1:],g[:,1:]],-1).reshape(-1,4); vv=V_.reshape(-1,3); cc=np.repeat(q[:,:,None],3,2).reshape(-1,3); fn_=np.cross(vv[F_[:,2]]-vv[F_[:,0]],vv[F_[:,3]]-vv[F_[:,1]]); F_=F_[:,::-1].copy() if (fn_*(vv[F_].mean(1)-cc[F_].mean(1))).sum()<0 else F_; return mesh(name+'_t',V_.reshape(-1,3),F_,uv=np.zeros((m*k*3,2)),mat=principled(name+'_m',col,.55))
HI=[]; EX=[]; EXP=[]
for i,p in enumerate(P):
    if p.get('strand') is not None:
        if 'HM' not in globals(): HM=hairmat()
        o=mesh(p['name'],p['v'],p['f'],mat=HM); a=o.data.attributes.new('strand','FLOAT_VECTOR','POINT'); q=p['strand']; q=np.c_[q[:,0],q[:,1],C_['hair'].get('fade',lambda t:np.clip((t-.5)*1.1,0,.6))(q[:,3])+q[:,2]]; a.data.foreach_set('vector',q.astype('f4').reshape(-1)); o.data.shade_smooth()
    elif p.get('flat') is not None:
        c,rg,mt,gl=p['flat']; m=principled('flat_'+p['name'],c,rg,mt); b=m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value=(*c,1); b.inputs['Emission Strength'].default_value=gl; o=mesh(p['name'],p['v'],p['f'],mat=m)
    else: o=bpy.data.objects[p['name']]
    o.location=off(i); HI.append(o)
    for x in (getattr(cast_low,'extra_'+WHO,lambda p,g:[])(p,globals())): x.location=off(i); EX.append(x); EXP.append((x,dict(p,base='extra')))
keep={o.name for o in HI+EX}|{'low'}
for o in list(bpy.data.objects):
    if o.name not in keep: bpy.data.objects.remove(o)
for o in HI: # each point remembers where it stood, so grain and wear fall exactly where they did
    o.data=o.data.copy() if o.data.users>1 else o.data
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in HI]; bpy.context.view_layer.objects.active=HI[0]; bpy.ops.object.convert(target='MESH')
for o in HI+EX:
    q=np.empty(len(o.data.vertices)*3,'f4'); o.data.vertices.foreach_get('co',q); o.data.attributes.new('opos','FLOAT_VECTOR','POINT').data.foreach_set('vector',q)
    if len(o.data.uv_layers) and 'UVMap' not in o.data.uv_layers: print('uv names',o.name,[u.name for u in o.data.uv_layers])
for m in {x.material for o in HI+EX for x in o.material_slots if x.material}:
    nt=m.node_tree
    for t in [x for x in nt.nodes if x.type=='TEX_COORD']:
        for l in list(t.outputs['Object'].links): a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name='opos'; nt.links.new(a.outputs['Vector'],l.to_socket)
# the full model's pieces must face the way the light ones do, or the paint comes out blank
import bmesh; from mathutils.bvhtree import BVHTree; from mathutils import Vector; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
nf=0
for o,p in list(zip(HI,P))+EXP:
    if o.name.split('.')[0].endswith('_t'): continue # hairs are closed threads, already facing out
    if p['base'] in C_['both']+('lash',): # both faces of a hanging cloth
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
[o.select_set(True) for o in HI+EX]
HI[0].select_set(True); bpy.context.view_layer.objects.active=next(o for o in HI if 'UVMap' in o.data.uv_layers); bpy.ops.object.join(); HI=[bpy.context.view_layer.objects.active]; u_=HI[0].data.uv_layers; u_.active=u_['UVMap']; u_['UVMap'].active_render=True
say('laid out',len(HI),len(HI[0].data.polygons),[u.name for u in u_])
sc.render.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.use_adaptive_sampling=False; c.use_denoising=False; sc.render.threads_mode='AUTO'; bk=sc.render.bake; bk.margin=8; bk.margin_type='EXTEND'; sc.view_settings.view_transform='Standard'
lm=bpy.data.materials.new('lowm'); lm.use_nodes=True; me.materials.append(lm); tn=lm.node_tree.nodes.new('ShaderNodeTexImage'); lm.node_tree.nodes.active=tn
for q in PASS:
    im=bpy.data.images.new('b_'+q,SZ,SZ,float_buffer=True,alpha=False); im.colorspace_settings.name='Non-Color'; tn.image=im; bpy.ops.object.select_all(action='DESELECT')
    if q=='ao':
        for o in HI: o.hide_render=True
        a=V-np.concatenate([np.repeat(off(i)[None],len(p['v']),0) for i,p in enumerate(P)])+np.concatenate([np.repeat(np.array([[60.*(1+C_['bared'].index(p['name'])),0,0]]) if p['name'] in C_.get('bared',()) else np.zeros((1,3)),len(p['v']),0) for p in P]); me.vertices.foreach_set('co',a.reshape(-1)); me.update(); lo.select_set(True); bpy.context.view_layer.objects.active=lo; c.samples=int(O.get('ao',24)); (sc.world or bpy.data.worlds.new('w')).light_settings.distance=.25; bpy.ops.object.bake(type='AO',use_clear=True,margin=8)
    else:
        wire(q); [o.select_set(True) for o in HI]; lo.select_set(True); bpy.context.view_layer.objects.active=lo; c.samples=4 if q!='normal' else 6
        bpy.ops.object.bake(type='NORMAL' if q=='normal' else 'EMIT',use_selected_to_active=True,cage_extrusion=.0085,max_ray_distance=.032,normal_space='TANGENT',use_clear=True,margin=8)
    a=np.empty(SZ*SZ*4,'f4'); im.pixels.foreach_get(a); np.save(R+'bk_%s.npy'%q,a.reshape(SZ,SZ,4)[::-1,:,:3].astype('f2')); bpy.data.images.remove(im); say(q)
say('END')
