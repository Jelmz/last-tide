# Raw paint to the game's four sheets: colour; shade+rough+metal; relief; crew+glow.
import sys,numpy as np; from PIL import Image
D='/tmp/claude-0/s/971233067352/scratchpad/game/'; R=D+sys.argv[2]+'/'; who=sys.argv[1]; ld=lambda q:np.load(R+'bk_%s.npy'%q).astype('f4')
s8=lambda a:(np.clip(a,0,1)*255+.5).astype('u1'); srgb=lambda a:np.where(a<=.0031308,a*12.92,1.055*np.clip(a,1e-9,None)**(1/2.4)-.055)
b,o,g,n,ao=[ld(q) for q in ('base','orm','glow','normal','ao')]; metal,rough,crew=o[...,0],o[...,1],o[...,2]
from scipy.ndimage import uniform_filter # relief too fine for the sheet becomes roughness, so mail does not glitter
v=n*2-1; k=n.sum(-1)>.3; L=np.linalg.norm(np.stack([uniform_filter(v[...,c],3) for c in range(3)],-1),axis=-1); L=np.where(k,np.clip(L,.35,1),1); rough=np.sqrt(np.sqrt(np.clip(rough**4+np.minimum(.30,(1-L)/L*.55),0,1))); crew=crew*(1-np.clip(metal/.55,0,1)); glow=np.clip(g[...,0],0,1); soft=np.clip(g[...,1],0,1)
from cfg import CFG as _C
_o=_C[sys.argv[2]].get('opens') if len(sys.argv)>2 and sys.argv[2] in _C else None
if _o: # cloth whose folds open when the arms move: no deep shade left lying in them
    import pickle; from PIL import ImageDraw; R_=D+sys.argv[2]+'/'; P_=pickle.load(open(R_+'low.pkl','rb'))['parts']; U_=np.load(R_+'uv.npz')['uv'].reshape(-1,3,2); S_=ao.shape[0]; m_=0
    for p_ in P_:
        k_=len(p_['f']); u_=U_[m_:m_+k_]; m_+=k_
        if p_['name'] in _o:
            im_=Image.new('L',(S_,S_)); dr_=ImageDraw.Draw(im_); [dr_.polygon([(float(x*S_),float((1-y)*S_)) for x,y in t_],fill=1,outline=1) for t_ in u_]; q_=np.asarray(im_)>0; f_=_o[p_['name']]; ao[q_]=f_+(1-f_)*ao[q_]; st_=q_&(n[...,2]<.86); n[st_]=(.5,.5,1.)
Image.fromarray(s8(srgb(b))).save(D+'maps/hero_%s_c.png'%who); Image.fromarray(s8(np.stack([ao[...,0],rough,metal],-1))).save(D+'maps/hero_%s_orm.png'%who); Image.fromarray(s8(n)).save(D+'maps/hero_%s_n.png'%who); Image.fromarray(s8(np.stack([crew,glow,soft],-1))).save(D+'maps/hero_%s_k.png'%who)
print('mean shade',ao.mean().round(3),'crew',(crew>.5).mean().round(4),'glow',(glow>.2).mean().round(5),'nan',np.isnan(b).any(),b.shape)
