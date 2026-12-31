# Raw paint to the game's four sheets: colour; shade+rough+metal; relief; crew+glow.
import sys,numpy as np; from PIL import Image
D='/tmp/claude-0/s/971233067352/scratchpad/game/'; R=D+(sys.argv[2] if len(sys.argv)>2 else 'rt')+'/'; who=sys.argv[1]; ld=lambda q:np.load(R+'bk_%s.npy'%q).astype('f4')
s8=lambda a:(np.clip(a,0,1)*255+.5).astype('u1'); srgb=lambda a:np.where(a<=.0031308,a*12.92,1.055*np.clip(a,1e-9,None)**(1/2.4)-.055)
b,o,g,n,ao=[ld(q) for q in ('base','orm','glow','normal','ao')]; metal,rough,crew=o[...,0],o[...,1],o[...,2]
from scipy.ndimage import uniform_filter # relief too fine for the sheet becomes roughness, so mail does not glitter
v=n*2-1; k=n.sum(-1)>.3; L=np.linalg.norm(np.stack([uniform_filter(v[...,c],3) for c in range(3)],-1),axis=-1); L=np.where(k,np.clip(L,.35,1),1); rough=np.sqrt(np.sqrt(np.clip(rough**4+np.minimum(.30,(1-L)/L*.55),0,1))); crew=crew*(1-np.clip(metal/.55,0,1)); glow=np.clip(g.max(-1),0,1)
Image.fromarray(s8(srgb(b))).save(D+'maps/hero_%s_c.png'%who); Image.fromarray(s8(np.stack([ao[...,0],rough,metal],-1))).save(D+'maps/hero_%s_orm.png'%who); Image.fromarray(s8(n)).save(D+'maps/hero_%s_n.png'%who); Image.fromarray(s8(np.stack([crew,glow,0*glow],-1))).save(D+'maps/hero_%s_k.png'%who)
print('mean shade',ao.mean().round(3),'crew',(crew>.5).mean().round(4),'glow',(glow>.2).mean().round(5),'nan',np.isnan(b).any(),b.shape)
