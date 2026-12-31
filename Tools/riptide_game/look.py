exec(open('/tmp/claude-0/s/971233067352/scratchpad/game/view.py').read())
reset(); world((.16,.18,.22),1.); fl=principled('fl',(.05,.053,.06),.5); mesh('fl',np.array([[-20,-9,0],[20,-9,0],[20,9,0],[-20,9,0]],float),np.array([[0,1,2,3]]),mat=fl); J=O.get('do','front,back,close').split(','); W_,H_,S_=int(O.get('w',520)),int(O.get('h',860)),int(O.get('s',12)); n=0
def lit(x): q=(0,0,1.15); return [area('key',(x-2.,-3.,3.3),(x,0,1.15),1.5,260,(1,.95,.89)),area('fill',(x+2.8,-2.6,1.3),(x,0,1.15),2.4,80,(.7,.82,1)),area('rR',(x+2.3,2.2,2.9),(x,0,1.15),.9,260,(.62,.8,1),2.2),area('rL',(x-2.6,2.,1.9),(x,0,1.15),.8,170,(.66,.82,1),2.2)]
for d in J:
    X=n*6.; n+=1; k=d.split(':'); nm=k[0]; 
    lit(X)
    if nm in('front','back','side','quarter'): fighter(k[1] if len(k)>1 else 'bind',float(k[2]) if len(k)>2 else 0,(X,0,0),dict(front=0,back=180,side=90,quarter=-34)[nm]); cam((X,-6.2,1.5),(X,0,1.12),78)
    elif nm=='close': fighter(k[1] if len(k)>1 else 'bind',float(k[2]) if len(k)>2 else 0,(X,0,0),-20); cam((X,-3.,1.75),(X,0,1.62),110)
    elif nm=='face': fighter(k[1],float(k[2]),(X,0,0),float(k[3])); z_=float(k[4]) if len(k)>4 else 1.72; cam((X,-1.7,z_),(X,0,z_),125)
    elif nm=='hip': fighter(k[1],float(k[2]),(X,0,0),float(k[3])); cam((X,-2.4,1.0),(X,0,.95),100)
    elif nm=='nape': fighter(k[1],float(k[2]),(X,0,0),float(k[3])); cam((X,-2.6,1.9),(X,0,1.42),95)
    elif nm=='game': fighter(k[1],float(k[2]),(X,0,0),float(k[3]) if len(k)>3 else -30,(.42,.018,.012) if len(k)>4 else None); cam((X,-6.3,7.6),(X,0,.95),60)
    shot(D+'l_%d.png'%(n-1),W_,H_,S_)
from PIL import Image
I=[Image.open(D+'l_%d.png'%i).convert('RGB') for i in range(n)]; s=Image.new('RGB',(sum(i.width for i in I),I[0].height)); x=0
for i in I: s.paste(i,(x,0)); x+=i.width
s.save(D+O.get('out','look')+'.png'); print('LOOKED')
