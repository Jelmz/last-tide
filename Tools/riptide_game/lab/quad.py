# four sheets side by side for the viewer; numbers are stored so its colour decoding gives them back
import numpy as np; from PIL import Image
D='/tmp/claude-0/s/971233067352/scratchpad/game/'; o=Image.new('RGB',(8192,2048))
enc=lambda a:np.where(a<=.0031308,a*12.92,1.055*np.clip(a,1e-9,None)**(1/2.4)-.055)
for i,k in enumerate(('c','orm','n','k')):
    im=Image.open(D+'maps/hero_mill_%s.png'%k).resize((2048,2048),Image.BOX)
    if k in('orm','k'): im=Image.fromarray((np.clip((np.asarray(im)/255.)**2.2,0,1)**(1) if 0 else enc((np.asarray(im)/255.)**2.2)*255+.5).astype('u1'))
    o.paste(im,(i*2048,0))
o.save(D+'lab/view/quad_mill.png')
