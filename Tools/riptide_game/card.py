# card.py who=mill : the small portrait shown in the menu and the score bar
exec(open('/tmp/claude-0/s/971233067352/scratchpad/game/view.py').read())
from mathutils import Vector
C=dict(mill=(26,1.70,.02,.80,(1.,.42,.12),(.16,.55,1.),(.30,.075,.02)),lamp=(24,1.66,0,.86,(.62,.42,1.),(1.,.62,.28),(.13,.05,.36)),sea=(-26,1.70,0,.84,(.2,1.,.8),(1.,.72,.42),(.015,.20,.17)),fossil=(14,1.70,.02,.70,(1.,.62,.22),(.30,.62,1.),(.20,.03,.05)))[O['who']]
turn,z,dx,wide,rim1,rim2,back=C; wide*=.92; S_=int(O.get('s',24)); Q=int(O.get('q',1024))
reset(); world((.10,.11,.15),.8); v=fighter('idle',.5,(0,0,0),turn); sc=bpy.context.scene
hx=float(np.median(v[(v[:,2]>z-.05)&(v[:,2]<z+.12)][:,0])) if 0 else dx
K_=230 if O['who']=='fossil' else 150
area('key',(-1.7,-2.6,z+1.2),(0,0,z),.9,K_,(1,.95,.88)); area('fill',(2.2,-2.4,z-.2),(0,0,z),1.6,38,(.75,.85,1)); area('r1',(1.7,1.6,z+.7),(0,0,z),.7,330,rim1); area('r2',(-1.8,1.5,z+.3),(0,0,z),.7,240,rim2)
c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); sc.camera=o; c.sensor_width=36; dist=3.4; c.lens=36*dist/wide; o.location=(hx,-dist,z+.10); o.rotation_euler=(Vector((hx,0,z-.02))-o.location).to_track_quat('-Z','Y').to_euler()
sc.render.engine='CYCLES'; sc.cycles.samples=S_; sc.cycles.use_denoising=True; sc.render.film_transparent=True; sc.render.resolution_x=sc.render.resolution_y=Q; sc.render.resolution_percentage=100; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'; sc.render.filepath=D+'cards/raw_%s.png'%O['who']; bpy.ops.render.render(write_still=True)
from PIL import Image,ImageFilter; im=Image.open(sc.render.filepath).convert('RGBA'); a=np.asarray(im).astype(float)/255; y,x=np.mgrid[0:Q,0:Q]/Q-.5; r=np.hypot(x,y+.06); th=np.arctan2(y+.06,x); sw=.5+.5*np.sin(th*3+r*17+.8*np.sin(th*2-r*9)); g=np.clip(1-r/.62,0,1)**1.3*(.55+.45*(sw>.52)*np.clip(1-r/.5,0,1)); B=np.array(back)[None,None]*g[...,None]*1.5+np.array([.012,.010,.022]); B=np.clip(B,0,1)**(1/2.2)
o_=B*(1-a[...,3:])+a[...,:3]*a[...,3:]; o_=np.clip((o_-.5)*1.08+.52,0,1); Image.fromarray((o_*255).astype('u1')).resize((512,512),1).save(D+'cards/card_%s.png'%O['who']); print('CARD',O['who'])
