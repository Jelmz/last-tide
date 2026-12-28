# The painted dusk behind the menu.
import os, numpy as np; from PIL import Image, ImageFilter
W,H=2400,1350; r=np.random.default_rng(6); y=np.linspace(0,1,H)[:,None]; x=np.linspace(0,1,W)[None]
def ramp(t,st): return np.stack([np.interp(t,[a for a,_ in st],[int(c[i:i+2],16)/255 for _,c in st]) for i in (0,2,4)],-1)
o=ramp(np.repeat(y,W,1),[(0,'1b1c4a'),(.25,'39357f'),(.5,'8a4f9c'),(.68,'e0728c'),(.80,'ffb27a'),(.86,'ffdc9c'),(1,'ffdc9c')])
for _ in range(260): a,b=int(r.uniform(0,W)),int(r.uniform(0,H*.45)); s=r.choice([1,1,1,2]); o[b:b+s,a:a+s]=o[b:b+s,a:a+s]*.2+.8*np.array([1,.96,.9])
mx,my,mr=.665,.36,140; d=np.hypot((x-mx)*W,(y-my)*H); g=np.exp(-np.maximum(0,d-mr)/170)[...,None]*.42; o=o*(1-g)+np.array([1,.86,.8])*g
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); m=np.clip(mr-d,0,1)[...,None]; o=o*(1-m)+m*np.array([1,.95,.86]); 
for cx,cy,rr in ((-50,-30,34),(40,20,46),(-20,70,24),(70,-60,18),(-85,40,16)): e=np.clip(rr-np.hypot(xx-mx*W-cx,yy-my*H-cy),0,1)*m[...,0]; o=o*(1-e[...,None]*.10)+e[...,None]*.10*np.array([.8,.6,.75])
def cloud(o,cx,base,wid,hgt,n,lit,mid,dark,light=(.75,-.55)):
    Z=np.full((H,W),-1e9,np.float32); NX=np.zeros((H,W),np.float32); NY=NX.copy()
    for i in range(n):
        u=r.normal(0,.42); u=np.clip(u,-1,1); top=hgt*(1-abs(u)**1.6)*r.uniform(.15,1); rad=wid*.105*r.uniform(.5,1.15)*(1-.45*top/hgt)*(1-.5*abs(u)); px,py=cx+u*wid,base-top; x0,x1,y0,y1=[int(v) for v in (max(0,px-rad),min(W,px+rad),max(0,py-rad),min(H,py+rad))]
        if x1<=x0 or y1<=y0: continue
        X=(xx[y0:y1,x0:x1]-px)/rad; Y=(yy[y0:y1,x0:x1]-py)/rad; q=1-X*X-Y*Y; z=np.where(q>0,np.sqrt(np.maximum(q,0))*rad+r.uniform(0,40),-1e9); k=z>Z[y0:y1,x0:x1]; Z[y0:y1,x0:x1][k]=z[k]; NX[y0:y1,x0:x1][k]=X[k]; NY[y0:y1,x0:x1][k]=Y[k]
    a=(Z>-1e8)&(yy<base+14*np.sin(xx/90+cx)); B=lambda q:np.asarray(Image.fromarray(np.where(a,q,0).astype(np.float32)).filter(ImageFilter.GaussianBlur(9)) if False else q)
    from scipy.ndimage import gaussian_filter as G; wg=G(a.astype(np.float32),8)+1e-3; NX,NY=G(np.where(a,NX,0),8)/wg,G(np.where(a,NY,0),8)/wg; s=NX*light[0]+NY*light[1]; h=np.clip((base-yy)/hgt,0,1)*.35; s=s+h
    c=np.where(s[...,None]>.42,lit,np.where(s[...,None]>.02,mid,dark)); f=np.clip((base-yy)/(hgt*.45),0,1)[...,None]*.75+.25; c=c*f+o*(1-f); return np.where(a[...,None],c,o)
C=lambda h:np.array([int(h[i:i+2],16)/255 for i in (0,2,4)])
o=cloud(o,W*.13,H*.74,560,430,700,C('ffc9b0'),C('d97f9c'),C('8a5599')); o=cloud(o,W*.93,H*.77,520,330,600,C('ffc3a4'),C('d8789a'),C('85509a')); o=cloud(o,W*.52,H*.80,430,170,420,C('ffd3ae'),C('e88b98'),C('a35f9b'))
im=Image.fromarray((np.clip(o,0,1)*255).astype(np.uint8)); im.filter(ImageFilter.GaussianBlur(.8)).resize((2048,1152),1).convert('RGB').save(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../art/fx/sky.jpg'),quality=93)
