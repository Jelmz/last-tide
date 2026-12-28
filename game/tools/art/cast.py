# The four fighters. python cast.py mill|lamp|sea|fossil
from figure import *
import figure as kit
TW=-1.35
def weap(k,d='R',**q): M,p=wield(k,d,**q); return M,p,(lambda P:p+np.asarray(P,float)@M.T)
def legs(k,mat): trousers(k,mat,.008,fold=.0)
def boot(k,mat,trim,top=.35,cuff=.02): # sleek tall boots with a turned cuff
    boots(k,mat,top,cuff=False,straps=0,sole=mat); k.shell(trim,np.where(k.tl>0,cuff-np.abs((k.tl-(1.0+top))*.4),-1),.024,relax=5,thick=.012)
def sleeve(k,mat,t0,t1,off,flare=0.0,sd='LR',**q): m=sum(k.arm[d] for d in sd)>.3; k.shell(mat,np.where(m,np.minimum(k.ta-t0,t1-k.ta)*.27,-1),off+flare*sm(t0,t1,k.ta),relax=6,**dict(dict(thick=.008,fold=.004,ff=8),**q))
def neckskin(k): k.skin(body='skin',head='skin',show=np.where((k.ishead>.72)|(k.isleg>.3)|((k.torso>.9)&(k.z<k.nk[2]-.2)),-1,1))
def buckle(k,z,y,mat='gold',r=.04,joint='Pelvis',sides=6): k.lathe([(0,.016),(r*.55,.016),(r*.62,.006),(r*.9,.008),(r,-.004),(r,-.02)],mat,joint,at=V3(0,y,z),rot=rotv([1,0,0],PI/2),sides=sides)
def ammon(k,mat,c,M,r,joint,turns=2.6): spiral(k,mat,c,M,r,turns,joint,tube=.5,ribs=11,seg=30)
import more; from more import spiral
def front(k,z,w=.04): return k.P[(np.abs(k.z-z)<.03)&(np.abs(k.P[:,0])<w)&(k.isarm<.3)][:,1].min()
def strand(k,h,mat,az,z0,z1,tail,w,g0=.07,g1=.2,daz=0.0,n0=5,W=None,**q): # a lock that follows the skull and then leaves it
    P=list(h.path(az,z0,z1,g0,g1,daz,n0)); [P.append(P[-1]+np.array(t,float)*h.H) for t in tail]; lock(k,mat,P,w*h.H,c=h.c,W=W,**q)

def mill():
    k=restyle('m',leg=1.13,arm=1.1,thigh=1.0,waist=.86,neck=.95); k.inflate(.018*k.torso*sm(k.Pv[2]+.18,k.nk[2]-.16,k.z)*sm(k.nk[2]+.02,k.nk[2]-.06,k.z)); k.params(); pv,nk=k.Pv[2],k.nk[2]; M,p,X=weap(k,palm=.03)
    neckskin(k); h=Head(k,.164,jaw=1.08,lift=.130); h.build()
    legs(k,'navy'); boot(k,'black','gold',.42); 
    f=np.minimum(np.where(k.isarm>.05,(.12-k.ta)*.27,1),k.z-pv+.04); f=np.minimum(f,nk-.03+.55*(k.P[:,1]-k.nk[1])-k.z); k.shell('black',np.where(k.isleg>.75,-1,f),.008,relax=3,thick=.006)
    # chest harness
    g=V3(0,0,nk-.21)
    for sg in (-1,1): n=unit(V3(sg*.7,0,1)); k.shell('leather',np.where((k.z<pv+.12)|(k.isleg>.1),-1,np.minimum(.021-np.abs((k.P-g)@n),.42-k.isarm-k.isneck)),.022,relax=10,thick=.012)
    y=front(k,nk-.21)-.036; k.lathe([(0,.02),(.018,.02),(.024,.008),(.05,.008),(.056,.0),(.056,-.02)],'gold','Spine2',at=V3(0,y,nk-.21),rot=rotv([1,0,0],PI/2),sides=20)
    for i in range(8): a=i/8*2*PI; k.lathe([(0,.008),(.012,.008),(.014,-.016)],'gold','Spine2',at=V3(math.cos(a)*.06,y,nk-.21+math.sin(a)*.06),rot=rotv([1,0,0],PI/2),sides=4)
    # long sleeveless coat, open in front, cream lined
    f=np.minimum(np.where(k.isarm>.05,(.03-k.ta)*.27,1),k.z-pv+.02); f=np.minimum(f,np.where(k.P[:,1]<.02,(np.abs(k.P[:,0])-.095-.10*sm(nk-.3,nk,k.z)*0)*1.0,1)); f=np.minimum(f,nk+.0-k.z+.3*(k.P[:,1]-k.nk[1])); k.shell('coat',np.where(k.isleg>.75,-1,f),.026,relax=10,thick=.014,inner='lining',drape=.5,rim=('gold',.005))
    skirt(k,'team',pv+.07,.30,.182,.148,.17,cols=12,segs=5,name='cape',arc=(-.36,.36),amp=.018,folds=7,thick=.014,inner='lining',rim=('gold',.0055),parent='Pelvis')
    band(k,'leather',np.minimum(.04-np.abs(k.z-pv-.07),.5-k.isarm),.036); band(k,'gold',np.minimum(.011-np.abs(k.z-pv-.01-.3*k.P[:,0]),.5-k.isarm),.05,thick=.008); buckle(k,pv+.07,front(k,pv+.07)-.052,r=.055)
    skirt(k,'team',pv+.05,.42,.19,.152,.05,cols=3,segs=4,name='sash',arc=(.455,.545),amp=.004,folds=5,thick=.008)
    # fur collar: big soft points
    r=np.random.default_rng(12)
    for lay in range(4):
        for a in np.linspace(.50,2*PI-.50,34):
            a+=r.normal(0,.04); q=np.array([math.sin(a)*(.150+.055*abs(math.sin(a))),-math.cos(a)*.125+k.nk[1]+.02,nk-.045+.05*lay*.55-.03*math.cos(a)]); d=unit((q-V3(0,k.nk[1]+.02,0))*[1,1,0]); sd=V3(-d[1],d[0],0)*r.normal(0,.35); L=r.uniform(.075,.125)*(1.12-.1*lay); d2=unit(d+sd); b=q+d*(.030-.014*lay)
            lock(k,'fur',[b-d*.03,b+d2*L*.45+V3(0,0,.028),b+d2*L*.95+V3(0,0,-.005),b+d2*L*1.2+V3(0,0,-.055*r.uniform(.5,1.4))],r.uniform(.017,.030),th=.7,joint='Spine2',n=8,sides=6,root=.9,belly=.2,sharp=1.1)
    # scarf and its two long tails
    a=np.linspace(0,2*PI,33); 
    for j,(z,r) in enumerate(((.02,.092),(.055,.083))): k.tube(np.stack([np.sin(a)*r,-np.cos(a)*r*.98+k.nk[1]-.008,nk+z+.012*np.sin(a+j*2)-.016*np.cos(a)*-1*0-.02*(np.cos(a)>0)*np.cos(a)],1),.031,'team',joint='Neck',closed=True,sides=9)
    for i,(x,dx) in enumerate(((.05,.12),(-.02,-.05))): rag(k,k.rope([(V3(x,k.nk[1]+.10,nk+.04),V3(dx,.55,-.75))],f'rag{i}','Spine2',.135,5)[0],'team',.12,0)
    # iron shoulder and gauntlet on the sword arm
    pauldron(k,'R','iron','gold',.135,4,0,drop=.05); sleeve(k,'iron',1.1,1.5,.022,.006,'R',fold=0,rim=('gold',.005)); sleeve(k,'iron',1.42,1.88,.016,.012,'R',fold=0,rim=('gold',.005)); wraps(k,'cream',1.05,1.9,.004,6,'L'); wraps(k,'cream',.35,.6,.004,3,'L'); gloves(k,'black',1.8,cuff=False)
    # hair: ash white, swept back in big spikes
    line=lambda a: np.where(a<.95,.40-.10*np.cos(a*3.2),np.where(a<1.35,.30-(a-.95)*1.1,np.where(a<1.75,-.14-.3*(a-1.35)/.4,-.5))); h.cap('hair_mill',line,.05)
    r=np.random.default_rng(3); U=lambda *v: np.array(v,float)
    def spike(az,z,d,L,w,curl=(0,0,0),lift=.05): # a big straight spike rooted on the skull, leaning back
        p=h.at(az,z,lift); o=unit(p-h.c); d=unit(np.array(d,float)); q=p+d*L*.5*h.H+o*.05*h.H; L*=1.42; lock(k,'hair_mill',[p-o*.10*h.H-d*.10*h.H,p+(d*.22+o*.06)*L*h.H,p+d*L*.55*h.H+o*.05*h.H,p+d*L*h.H+np.array(curl)*1.3*h.H],w*1.05*h.H,th=.6,c=h.c,n=16,root=.9,belly=.12,sharp=1.05,sides=8)
    for sg in (-1,1):
        for az,z,d,L,w,c in ((.12,.62,(.12,.35,1.0),.95,.24,(0,.25,0)),(.42,.56,(.38,.35,.95),.90,.25,(.05,.25,0)),(.75,.46,(.62,.45,.75),.85,.25,(.05,.25,0)),(1.10,.30,(.75,.8,.42),.85,.24,(0,.2,-.05)),
                           (.25,.84,(.16,.75,.85),1.10,.28,(0,.3,-.05)),(.85,.74,(.50,.85,.62),1.05,.28,(0,.3,-.1)),(1.45,.52,(.70,1.0,.30),1.0,.27,(-.05,.2,-.1)),
                           (1.9,.72,(.42,1.0,.45),1.10,.29,(0,.2,-.15)),(2.6,.80,(.18,1.0,.55),1.15,.29,(0,.25,-.15)),(1.75,.10,(.55,1.0,-.05),.90,.27,(-.08,.1,-.2)),(2.25,.36,(.40,1.0,.10),1.05,.29,(0,.1,-.2)),(2.85,.42,(.12,1.0,.15),1.10,.29,(0,.1,-.2)),
                           (1.95,-.25,(.35,.9,-.45),.80,.26,(-.1,0,-.2)),(2.55,-.10,(.22,1.0,-.30),.95,.28,(0,0,-.2)),(2.95,-.35,(.05,.9,-.6),.85,.27,(0,0,-.2))): spike(sg*az,z,U(sg*d[0],d[1],d[2]),L*r.uniform(.92,1.08),w,U(sg*c[0],c[1],c[2]))
        strand(k,h,'hair_mill',sg*1.28,.35,-.22,[(sg*.02,-.06,-.26),(sg*-.05,-.07,-.18)],.13,.05,.08,th=.45)
    strand(k,h,'hair_mill',.20,.72,.52,[(.10,-.22,-.10),(.16,-.08,-.36)],.12,.10,.15,th=.45); strand(k,h,'hair_mill',-.16,.72,.54,[(-.10,-.20,-.06),(-.13,-.08,-.26)],.10,.10,.15,th=.45); strand(k,h,'hair_mill',.42,.70,.50,[(.16,-.16,.0),(.12,-.05,-.28)],.09,.10,.15,th=.45)
    # the sail blade
    z=np.linspace(-.42,.36,8); k.tube(X(np.stack([z*0,z*0,z],1)),.019,'leather',joint='weapon',sides=10); k.lathe([(0,-.06),(.03,-.045),(.036,-.01),(.022,.02),(.02,.03)],'gold','weapon',at=X([[0,0,-.43]])[0],rot=M,sides=8)
    blade(k,'gold',[(-.17,.33),(-.13,.42)],[(.19,.31),(.17,.42)],.07,X,'weapon'); blade(k,'iron',[(-.055,.40),(-.05,1.0),(-.045,1.78),(-.02,1.98)],[(.035,.40),(.035,1.0),(.03,1.78),(.0,2.0)],.05,X,'weapon')
    for j in range(4): a,b=.47+j*.345,.47+j*.345+.315; w0,w1=.27+.035*j,.285+.035*j; blade(k,'sail',[(.03,a),(.03,b)],[(w0,a+.02),(w1,b-(.03 if j<3 else .10))],.026,X,'weapon'); blade(k,'steel',[(w0-.012,a+.0),(w1-.012,b+.005-(0 if j<3 else .07))],[(w0+.062,a+.05),(w1+.066,b-.015-(0 if j<3 else .12))],.034,X,'weapon',edge=.8)
    for j in range(5): a=.455+j*.345-(.0 if j<4 else .0); w=.275+.035*min(j,3.4); blade(k,'gold',[(-.06,a-.016),(-.06,a+.016)],[(w,a-.016),(w,a+.016)],.052,X,'weapon')
    m=Mover(k); st=dict(fR=(-.16,.2,0,-.5),fL=(.12,-.2,0,.2),hip=(0,0,-.1)); two=lambda g,a,b:dict(hR=a,gR=g,hL=b,gL=g,cR=1.,cL=.95)
    m.anim('hero',[(0,dict(fR=(-.14,.1,0,-.45),fL=(.12,-.08,0,.35),hip=(.02,0,-.035),yaw=-.12,twist=.1,look=.05,hR=(-.36,-.05,-.40),gR=(-.42,-.62,-.66),cR=1.,hL=(.27,-.06,-.36),aL=(-.6,-.2,-.3),gL=(.2,-1,.3),cL=.95,eL=(1,.6,-.2))),(1,dict())])
    m.anim('fight',[(0,dict(st,lean=.2,twist=-.35,look=.1,**two((-.75,.35,.45),(-.32,-.12,-.18),(-.12,-.33,-.26)))),(1,{})])
    m.mocap('idle',f'{CA}/m_idle_breathe_01.npz',lambda ph:dict(hR=(-.36,-.05,-.40),gR=(-.42,-.62,-.66),cR=1.,hL=(.33,-.05,-.42),gL=(0,-1,.1),cL=.75),lean=.06,drop=.02); m.mocap('run',f'{CA}/m_run_fast_01.npz',lambda ph:dict(hR=(-.30,.10+.03*math.sin(ph*2*PI),-.36),gR=(-.25,.75,.35),cR=1.,cL=.7),lean=.18)
    m.anim('whirl',[(0,dict(st,hip=(0,0,-.17),lean=.2,twist=-.5,fR=(-.2,.14,0,-.6),fL=(.2,-.14,0,.4),**two((-.93,-.32,.02),(-.34,-.33,-.28),(-.02,-.43,-.26)),look=-.3)),(.5,{})])
    r=dict(hR=(-.36,-.05,-.40),gR=(-.42,-.62,-.66),cR=1.,hL=(.33,-.05,-.42),gL=(0,-1,.1),cL=.75)
    m.anim('slice',[(0,dict(st,**two((-.2,-.4,.9),(-.3,-.2,-.3),(-.18,-.3,-.42)))),(.2,dict(yaw=-.45,twist=-.75,lean=-.12,look=.35,hip=(-.05,.06,-.17),**two((-.45,.72,.5),(-.3,.02,.16),(-.14,-.2,.16)),ease='out')),(.3,dict(yaw=-.5,twist=-.85,hip=(-.05,.07,-.2))),(.38,dict(yaw=.35,twist=.55,lean=.5,look=-.25,hip=(.04,-.16,-.26),**two((.35,-.93,-.2),(-.02,-.5,-.24),(.14,-.38,-.3)),ease='in')),(.46,dict(yaw=.5,twist=.85,lean=.55,hip=(.05,-.18,-.29),**two((.93,-.2,-.35),(.16,-.4,-.36),(.26,-.24,-.38)),ease='out')),(.60,dict(yaw=.52,twist=.88)),(.80,dict(st,yaw=0.,twist=0.,lean=.1,look=0.,**two((-.2,-.4,.9),(-.3,-.2,-.3),(-.18,-.3,-.42))))])
    m.anim('vault',[(0,dict(st,hip=(0,0,-.32),lean=.5,**two((-.3,.75,.5),(-.3,.1,-.1),(-.12,-.12,-.12)))),(.13,dict(hip=(0,0,.1),lean=-.3,nod=.2,fR=(-.05,.35,.5,0,.6),fL=(.05,-.25,.55,0,-.2),**two((-.1,.9,.35),(-.2,-.05,.36),(.02,-.1,.36)),ease='out')),(.36,dict(lean=-.38)),(.5,dict(st,hip=(0,-.05,-.42),lean=.75,nod=-.1,fR=(-.22,.3,0,-.5),fL=(.18,-.28,0,.3),**two((.05,-.92,-.35),(-.1,-.42,-.36),(.08,-.32,-.42)),ease='in')),(.6,{})])
    common(m,st,r,None); paint('mill',None,(196,120,96),(240,150,40),lash=(40,30,34),h=.165,w=.20,ex=.325,slant=.16,brow=.05,browang=.24,browz=.165,mouth='grin',scar=True,blush=.0,browc=(120,108,112)); return k

def lamp():
    k=restyle('m',leg=1.14,arm=.80,thigh=.82,waist=.80,neck=.72); k.inflate(-.012*k.torso-.0*k.isarm); 
    k.params(); pv,nk=k.Pv[2],k.nk[2]; M,p,X=weap(k); M=M@rotv([0,0,1],TW); X=lambda P:p+np.asarray(P,float)@M.T; neckskin(k); h=Head(k,.163,jaw=.94,lift=.130); h.build(ears=False)
    legs(k,'night'); boot(k,'black','gold',.18); gloves(k,'black',1.72,cuff=False)
    f=np.minimum(np.where(k.isarm>.05,(1.86-k.ta)*.27,1),k.z-pv+.02); k.shell('violet',np.where(k.isleg>.75,-1,np.minimum(f,nk+.03-k.z)),.016,relax=6,thick=.01,fold=.0,drape=.35); sleeve(k,'gold',1.68,1.80,.03,0,fold=0); sleeve(k,'violet',1.40,1.74,.024,.018,fold=0)
    # double-breasted front with gold buttons and piping
    yf=lambda z:front(k,z)-.024
    k.shell('night',np.where((k.isleg>.3)|(k.isarm>.2),-1,np.minimum(np.minimum(.062+.12*sm(pv+.12,nk-.12,k.z)*.55-np.abs(k.P[:,0]),(-k.N[:,1]-.2)*.1),np.minimum(k.z-pv-.06,nk-.03-k.z))),.03,relax=8,thick=.012,rim=('gold',.0045))
    for i in range(4):
        for sg in (-1,1): z=pv+.15+i*.09; x=sg*(.035+.010*i); y=k.P[(np.abs(k.z-z)<.025)&(np.abs(k.P[:,0]-x)<.025)][:,1].min()-.046; k.lathe([(0,.010),(.011,.007),(.014,-.004)],'gold','Spine1' if i<2 else 'Spine2',at=V3(x,y,z),rot=rotv([1,0,0],PI/2),sides=10)
    skirt(k,'violet',pv+.10,.34,.158,.128,.20,cols=14,segs=5,name='cape',arc=(-.40,.40),amp=.014,folds=8,thick=.012,inner='amber',rim=('gold',.005),back=.04)
    band(k,'black',np.minimum(.03-np.abs(k.z-pv-.09),.5-k.isarm),.034); buckle(k,pv+.09,front(k,pv+.09)-.05,r=.045,sides=4)
    # short shoulder cape and high yellow scarf
    mantle(k,'team',.13,.040,drop=.50,rag=.0,fold=.006,rim=('gold',.006)); a=np.linspace(0,2*PI,33)
    for j,(z,r,q) in enumerate(((.005,.112,.040),(.05,.098,.037),(.09,.090,.030))): k.tube(np.stack([np.sin(a)*r,-np.cos(a)*r*1.0+k.nk[1]-.012,nk+z+.014*np.sin(a*1+j*2.2)],1),q,'team',joint='Neck',closed=True,sides=9)
    for i,(x,dx) in enumerate(((-.06,-.16),(.03,.06))): rag(k,k.rope([(V3(x,k.nk[1]+.11,nk+.03),V3(dx,.5,-.8))],f'rag{i}','Spine2',.12,5)[0],'team',.105,0)
    # hair: ink blue, chin length, lit cyan at the ends
    line=lambda a: np.where(a<1.0,.36,np.where(a<1.4,.36-(a-1.0)*2,-.55)); h.cap('hair_lamp',line,.05); r=np.random.default_rng(5)
    for i,(az,z1,w,t) in enumerate(((-.92,.0,.20,(-.03,-.05,-.42)),(-.62,.12,.19,(.02,-.07,-.32)),(-.34,.16,.19,(.05,-.06,-.27)),(-.06,.10,.21,(.07,-.05,-.36)),(.24,.18,.18,(.03,-.07,-.24)),(.52,.14,.18,(-.04,-.06,-.30)),(.86,.0,.20,(.02,-.05,-.40)))): strand(k,h,'hair_lamp',az,.93,z1+.12,[t,(t[0]*1.6,.03,t[2]*.55)],w,.05,.13,th=.35)
    for sg in (-1,1):
        for i,(az,L) in enumerate(((1.12,1.0),(1.42,1.15),(1.75,1.0))): strand(k,h,'hair_lamp',sg*az,.8,-.1,[(sg*.10,-.03,-.42*L),(sg*-.04,-.10,-.45*L),(sg*-.10,-.05,-.18)],.23,.07,.17,th=.4)
    for i in range(9): az=2.0+i/8*(2*PI-4.0); x=math.sin(az); strand(k,h,'hair_lamp',az,.7,-.2,[(x*.12,.10,-.34),(x*.15,.10+.05*(i%2),-.26)],.27,.07,.18,th=.45)
    strand(k,h,'hair_lit',-1.0,.6,-.05,[(-.08,-.05,-.42),(.03,-.09,-.42),(.05,0,-.2)],.12,.13,.24,th=.4)
    # the hat: tall, crooked, wide brimmed, with a lit gauge on the band
    o=h.c+V3(-.012,.012,h.H*.60); T=rotv([0,1,0],-.20)@rotv([1,0,0],-.10); br=lambda u,v: o+np.stack([np.cos(u*2*PI)*(.115+.165*v),np.sin(u*2*PI)*(.125+.165*v),.034*np.cos(u*4*PI)*v**1.5*1.3+.03*v*v-.012],-1)@T.T
    k.grid('night',br,64,10,joint='Head',closed=True,thick=.013,inner='amber',rim=('gold',.0065))
    cz=[(.128,-.02),(.121,.05),(.113,.14),(.118,.24),(.136,.33),(.142,.345),(.12,.352),(.0,.345)]; n_=len(cz); a=np.linspace(0,2*PI,29); V=np.array([[ [math.cos(q)*r_*1.0+.05*(z/.35)**2,math.sin(q)*r_*1.06,z] for q in a[:-1]] for r_,z in cz[:-1]]); loft(k,'night_s',o+V@T.T,joint='Head')
    hb=np.array([[[math.cos(q)*r_+.05*(z/.35)**2,math.sin(q)*r_*1.06,z] for q in a[:-1]] for r_,z in ((.131,.012),(.133,.02),(.128,.075),(.124,.082))]); loft(k,'team',o+hb@T.T,joint='Head',cap=False)
    k.lathe([(0,.022),(.024,.02),(.03,.0)],'glow','Head',at=o+T@V3(.0,-.142,.052),rot=T@rotv([1,0,0],PI/2),sides=16); k.lathe([(.029,.018),(.038,.016),(.042,-.006)],'gold','Head',at=o+T@V3(.0,-.142,.052),rot=T@rotv([1,0,0],PI/2),sides=16)
    for i in range(2): fe=[(.10,.05,.06),(.17,.08+.02*i,.16+.05*i),(.20,.16+.04*i,.30+.05*i),(.16+.03*i,.26+.05*i,.40+.02*i)]; lock(k,'hair_lit' if i else 'team',o+np.array(fe)@T.T,.032,th=.2,c=o,joint='Head',n=14)
    # lantern staff
    def lant(at,R3,jt,s):
        f=lambda pr:[(a_*s,b*s) for a_,b in pr]; k.lathe(f([(0,-.11),(.03,-.10),(.062,-.085),(.066,-.07),(.05,-.06)]),'gold',jt,at,R3,8); k.lathe(f([(.05,.065),(.074,.07),(.05,.10),(.022,.135),(.012,.16),(0,.17)]),'gold',jt,at,R3,8); k.lathe(f([(0,-.06),(.042,-.055),(.050,0),(.042,.062),(0,.066)]),'glow',jt,at,R3,14)
        for i in range(4): a_=i/4*2*PI+.4; k.tube(at+(np.array([[.057*math.cos(a_),.057*math.sin(a_),-.07],[.062*math.cos(a_),.062*math.sin(a_),0],[.057*math.cos(a_),.057*math.sin(a_),.07]])*s)@R3.T,.006*s,'gold',joint=jt,sides=5)
    z=np.linspace(-.95,1.0,8); k.tube(X(np.stack([z*0,z*0,z],1)),.0145,'wood',joint='weapon',sides=8); a=np.linspace(0,4.3,26); k.tube(X(np.stack([.15-.15*np.cos(a),a*0,1.0+.17*np.sin(a)],1)),np.linspace(.017,.006,26),'gold',joint='weapon',sides=8)
    for zz in (-.95,-.2,.2,.98): k.lathe([(.016,-.03),(.024,-.02),(.026,0),(.024,.02),(.016,.03)],'gold','weapon',at=X([[0,0,zz]])[0],rot=M,sides=8)
    lant(X([[.215,0,1.0-.09]])[0],M,'weapon',1.35)
    for i,(x,yy,s) in enumerate(((-.175,-.09,.62),(.19,-.07,.62),(.13,-.15,.5))): t=V3(x,yy,pv+.06); k.joint(f'hang{i}_0','Pelvis',t); k.joint(f'hang{i}_1',f'hang{i}_0',t-V3(0,0,.16)); k.chains.append(f'hang{i}'); lant(t-V3(0,0,.12),np.eye(3),f'hang{i}_0',s)
    m=Mover(k); st=dict(fR=(-.08,.16,0,-.4),fL=(.06,-.16,0,.15),hip=(0,0,-.07)); rest=dict(hR=(-.31,-.26,-.16),gR=(-.12,-.05,1),cR=1.,hL=(.27,-.1,-.42),gL=(0,-1,.1),cL=.5)
    m.anim('hero',[(0,dict(fR=(-.05,.06,0,-.4),fL=(.03,-.10,0,.30),hip=(-.03,0,-.02),side=.06,yaw=.1,look=-.08,nod=.02,twist=-.08,**dict(rest,hL=(.17,-.34,-.10),gL=(.9,.1,.5),aL=(0,-.3,.9),cL=.25))),(1,{})])
    m.mocap('idle',f'{CA}/m_idle_neutral_01.npz',lambda ph:rest,lean=.05,drop=.01); m.mocap('run',f'{CA}/m_run_neutral_01.npz',lambda ph:dict(hR=(-.3,-.14+.05*math.sin(ph*2*PI),-.3),gR=(-.15,-.55,.8),cR=1.),lean=.2)
    m.anim('cast',[(0,dict(st,**rest)),(.15,dict(hL=(.2,.02,.12),lean=-.08,twist=-.25,cL=.7,ease='out')),(.27,dict(hL=(.06,-.45,-.38),gL=(1,0,.2),aL=(0,0,-1),lean=.45,twist=.3,hip=(0,-.08,-.2),cL=0.,nod=.1,ease='in')),(.6,dict(st,**rest,lean=.05,twist=0.,nod=0.,aL=(0,0,0)))])
    m.anim('cast2',[(0,dict(st,**rest)),(.13,dict(hL=(.36,.16,-.02),gL=(0,-1,.2),twist=.6,lean=-.10,hip=(0,.04,-.08),ease='out')),(.24,dict(hL=(-.04,-.52,-.02),gL=(0,0,1),twist=-.5,lean=.34,hip=(0,-.10,-.17),cL=0.,ease='in')),(.34,dict(lean=.3)),(.6,dict(st,**rest,lean=.05,twist=0.))])
    common(m,st,rest,None); paint('lamp',None,(118,68,58),(70,220,240),lash=(24,18,34),h=.20,w=.205,ex=.33,slant=.10,brow=.030,browang=.10,browz=.185,mouth='smirk',blush=.10,browc=(30,26,56),lower=True); return k

def sea():
    k=restyle('f',leg=1.17,arm=.86,thigh=.90,waist=.86,neck=.80,smoothit=9); pv,nk=k.Pv[2],k.nk[2]; M,p,X=weap(k); M=M@rotv([0,0,1],TW); X=lambda P:p+np.asarray(P,float)@M.T; neckskin(k); h=Head(k,.162,jaw=.88,lift=.128); h.build(ears=False)
    legs(k,'deep'); boot(k,'pearl','gold',.30)
    k.shell('teal',np.where((k.isleg>.75)|(k.isarm>.42),-1,np.minimum(k.z-pv+.02,nk+.035-k.z)),.010,relax=14,thick=.008); k.shell('gold',np.where((k.isarm>.5),-1,.010-np.abs(k.z-nk-.030)),.02,relax=6,thick=.007)
    k.shell('pearl',np.where((k.isleg>.3)|(k.isarm>.2),-1,np.minimum(np.minimum(.035+.055*sm(pv+.16,nk-.05,k.z)-np.abs(k.P[:,0]),(-k.N[:,1]-.1)*.1),np.minimum(k.z-pv-.10,nk-.0-k.z))),.019,relax=14,thick=.008,rim=('gold',.004)); y=front(k,nk-.09)-.03; k.lathe([(0,.022),(.016,.018),(.024,.004),(.026,-.01)],'glow_sea','Spine2',at=V3(0,y,nk-.085),rot=rotv([1,0,0],PI/2),sides=8,squash=(1,1.35))
    # layered skirts like breaking waves
    skirt(k,'deep',pv+.11,.16,.142,.122,.27,cols=12,segs=5,name='skirt',amp=.030,folds=9,thick=.008,inner='foam',rim=('foam',.007)); skirt(k,'team',pv+.115,.42,.150,.130,.23,cols=12,segs=4,name='over',arc=(-.41,.41),amp=.024,folds=8,thick=.009,inner='foam',rim=('gold',.0055)); skirt(k,'pearl',pv+.115,.36,.162,.150,.285,cols=3,segs=4,name='sash',arc=(.445,.555),amp=.004,folds=5,thick=.009,rim=('gold',.005))
    band(k,'gold',np.minimum(.022-np.abs(k.z-pv-.115+.25*np.abs(k.P[:,0])),.5-k.isarm),.022,thick=.01); band(k,'team',np.minimum(.022-np.abs(k.z-pv-.07+.3*np.abs(k.P[:,0])),.5-k.isarm),.034,thick=.008); buckle(k,pv+.105,front(k,pv+.11)-.034,r=.034)
    # sleeves that open like shells, and shell shoulder plates
    for d,sg in (('L',1),('R',-1)):
        A,B=k.jp(f'{d} Forearm'),k.jp(f'{d} Hand'); ax=unit(B-A); s0=unit(np.cross(ax,[0,1,0])); s1=np.cross(ax,s0); L=np.linalg.norm(B-A)
        def f(u,v,A=A,ax=ax,s0=s0,s1=s1,L=L): a=u*2*PI; r_=.040+.085*v**1.6*(1+.10*np.cos(a*7)); dr=.10*v**2; return A+np.outer(L*(-.30+v*1.22),ax)+(np.cos(a)*r_)[:,None]*s0+(np.sin(a)*r_)[:,None]*s1+np.outer(dr,[0,.25,-1.])
        def Wf(u,v,d=d): w=np.zeros((len(u),len(k.names))); e=sm(.12,.34,v); w[:,k.j(f'{d} Forearm')]=e; w[:,k.j(f'{d} UpperArm')]=1-e; return w
        k.grid('teal',lambda u,v,f=f:f(1-u,v),44,18,W=Wf,closed=True,thick=.007,inner='foam',rim=('gold',.0045)); sleeve(k,'team',.42,.56,.012,0,d,fold=0)
        for i in range(3):
            c=k.jp(f'{d} UpperArm')+V3(sg*(.012+.030*i),-.004,.030-.034*i); 
            def g(u,v,c=c,sg=sg,i=i): a=(u-.5)*PI*1.05; b=.15+v*1.15; r_=(.086-.006*i)*(1+.05*np.cos(a*13)*v); return c+np.stack([sg*np.sin(b)*r_*np.cos(a*.9)*1.0,np.sin(a)*r_*1.02*np.sin(b)**.4,np.cos(b)*r_*.95],-1)
            k.grid('pearl' if i%2==0 else 'coral',g,40,10,joint=f'{d} UpperArm',thick=.008,rim=('gold',.0035))
    # hair: a long tide, dark at the crown and bright at the ends
    line=lambda a: np.where(a<.95,.42,np.where(a<1.4,.42-(a-.95)*2,-.55)); h.cap('hair_sea',line,.05); r=np.random.default_rng(8)
    for az,z1,w,t in ((-.88,.02,.17,(-.06,-.05,-.36)),(-.62,.14,.18,(-.03,-.07,-.28)),(-.36,.20,.17,(-.02,-.07,-.22)),(-.12,.16,.17,(.02,-.06,-.26)),(.14,.20,.17,(.02,-.07,-.24)),(.38,.18,.17,(.02,-.07,-.24)),(.62,.12,.18,(.03,-.07,-.30)),(.88,.02,.17,(.06,-.05,-.36))): strand(k,h,'hair_sea',az,.93,z1+.10,[t,(t[0]*1.2,.02,t[2]*.5)],w,.05,.13,th=.32)
    for sg in (-1,1): strand(k,h,'hair_sea',sg*1.15,.8,.0,[(sg*.10,-.05,-.5),(sg*.02,-.12,-.6),(sg*.03,-.10,-.6),(sg*-.05,.02,-.5)],.17,.08,.16,th=.4,n=20); strand(k,h,'hair_sea',sg*1.42,.8,-.1,[(sg*.12,0,-.4),(sg*.04,-.04,-.4),(sg*-.05,0,-.25)],.24,.08,.18,th=.4)
    tops=[(h.c+V3(x,.13+.02*(1-abs(x)*8),-.02),(lambda q,x=x:V3(x*2.4*q+.02*math.sin(q*7+x*9),.03+.20*q+.05*math.sin(q*5),-.95*q))) for x in (-.105,-.052,0,.052,.105)]; ids=k.rope(tops,'hair','Head',.1,6)
    for i in range(20):
        lay=i%2; x=(i+.5)/20*2-1; az=PI-x*1.55; row=ids[int(np.clip(round((x+1)*2),0,4))]; J=[k.JP[q] for q in row]; ph=r.uniform(0,6); P=list(h.path(az,.86,.0,.07,.17+.05*lay,0,4)); 
        for q in range(1,7): w_=.05*q/6; P.append(J[q]+V3((x*2-round(x*2))*.055+.03*math.sin(ph+q*1.1),.035*lay-.012+.018*math.cos(ph+q*1.3),r.uniform(-.02,.02)))
        lock(k,'hair_sea' if i%5 else 'hair_foam',P,.052,th=.45,c=h.c+V3(0,-.3,-.5),W=ropeW(k,row),n=30,belly=.5,root=.6)
    # coral crown
    a=np.linspace(-1.75,1.75,40); k.tube(np.array([h.at(q,.50+.10*math.cos(q),.20) for q in a]),.0085,'gold',joint='Head',sides=7)
    def cor(P0,d,L,r_,lv): P1=P0+d*L*.55+r.normal(0,.008,3); P2=P1+unit(d+V3(0,0,.35)+r.normal(0,.12,3))*L*.45; k.tube(spline([P0,P1,P2],7),np.linspace(r_,r_*.62,7),'coral',joint='Head',sides=7); k.lathe([(r_*.62,-.002),(r_*.72,.004),(0,r_*.8)],'coral','Head',at=P2,rot=np.eye(3),sides=7); (lv>0) and [cor(P1,unit(d+s*unit(np.cross(d,[0,1,0]))*.75+V3(0,-.05,.12)),L*.55,r_*.72,lv-1) for s in (-1,1)]
    for sg in (-1,1): cor(h.at(sg*1.05,.60,.2),unit(V3(sg*.62,.10,.95)),.21,.015,1); cor(h.at(sg*.55,.66,.2),unit(V3(sg*.30,-.02,1)),.125,.011,0)
    k.lathe([(0,.02),(.012,.014),(.019,0),(.012,-.012),(0,-.014)],'glow_sea','Head',at=h.at(0,.60,.25),rot=rotv([1,0,0],PI/2-.3),sides=6,squash=(1,1.5))
    for sg in (-1,1): k.lathe([(0,.03),(.008,.01),(.012,-.012),(0,-.026)],'coral','Head',at=h.at(sg*1.55,-.55,.26),sides=6) # earrings
    # trident: coral grown over a gold shaft
    z=np.linspace(-1.0,.82,8); k.tube(X(np.stack([z*0,z*0,z],1)),.0135,'deep',joint='weapon',sides=8); 
    for zz in (-.25,.2,.80): k.lathe([(.014,-.03),(.022,-.018),(.025,0),(.022,.018),(.014,.03)],'gold','weapon',at=X([[0,0,zz]])[0],rot=M,sides=8)
    for sg in (-1,1): t=np.linspace(0,1,14); q=np.stack([sg*(.135*np.sin(np.minimum(t*1.9,1.57))+.012*np.maximum(0,t-.7)),t*0,.80+.36*t**1.15],1); k.tube(X(q),.0165*(1-.35*t),'coral',joint='weapon',sides=8,flat=.7); blade(k,'pearl',[(sg*.147-.030,1.13),(sg*.147-.034,1.20),(sg*.147-.002,1.35)],[(sg*.147+.030,1.13),(sg*.147+.034,1.20),(sg*.147+.002,1.35)],.026,X,'weapon')
    blade(k,'pearl',[(-.022,.86),(-.044,1.10),(-.036,1.26),(-.002,1.52)],[(.022,.86),(.044,1.10),(.036,1.26),(.002,1.52)],.032,X,'weapon'); k.lathe([(0,.026),(.022,.012),(.026,0),(.022,-.012),(0,-.026)],'glow_sea','weapon',at=X([[0,0,.86]])[0],rot=M,sides=10)
    for i in range(2): rag(k,k.rope([(X([[0,.02*(i*2-1),.78]])[0],M@V3(.25*(i*2-1),.2,-1))],f'rag{i}','weapon',.09,4)[0],'team',.05,0)
    m=Mover(k); st=dict(fR=(-.04,.12,0,-.3),fL=(.03,-.12,0,.1),hip=(0,0,-.03)); rest=dict(hR=(-.30,-.24,-.14),gR=(-.10,-.02,1),cR=1.,hL=(.22,-.16,-.32),gL=(.2,-1,.2),cL=.25)
    m.anim('hero',[(0,dict(fR=(.02,.05,0,-.35),fL=(-.03,-.08,0,.25),hip=(.025,0,-.012),side=-.05,yaw=-.08,look=.12,twist=.06,**dict(rest,hL=(.20,-.30,-.06),gL=(.5,-.5,.7),aL=(.35,-.5,.6),cL=.12))),(1,{})])
    m.mocap('idle',f'{CA}/f_idle_breathe_01.npz',lambda ph:rest,lean=.02,drop=.0); m.mocap('run',f'{CA}/f_run_neutral_01.npz',lambda ph:dict(hR=(-.28,-.16+.04*math.sin(ph*2*PI),-.24),gR=(-.1,-.5,.85),cR=1.),lean=.16)
    m.anim('cast',[(0,dict(st,**rest)),(.2,dict(hR=(-.24,-.06,.22),gR=(-.05,.2,1),hL=(.30,-.12,.28),cL=0.,lean=-.18,nod=-.2,ease='out')),(.32,dict(hR=(-.12,-.48,.0),gR=(0,-.75,.6),hL=(.2,-.46,-.05),lean=.26,nod=.1,hip=(0,-.06,-.13),ease='in')),(.7,dict(st,**rest,lean=0.,nod=0.))])
    m.anim('cast2',[(0,dict(st,**rest)),(.18,dict(hR=(-.32,-.16,-.04),hL=(.34,-.16,-.12),lean=.24,nod=.2,hip=(0,0,-.18),ease='out')),(.32,dict(hR=(-.34,-.08,.40),gR=(-.1,0,1),hL=(.36,-.08,.44),gL=(0,-1,0),cL=0.,lean=-.24,nod=-.35,hip=(0,0,.03),ease='in')),(.44,dict(lean=-.2)),(.7,dict(st,**rest,lean=0.,nod=0.))])
    common(m,st,rest,None); paint('sea',None,(150,88,74),(255,176,60),lash=(24,30,44),h=.245,w=.205,ex=.33,ez=-.14,slant=.05,brow=.020,browang=.03,browz=.215,mouth='smile',blush=.20,browc=(26,58,72),lip=(176,84,82)); return k

def fossil():
    k=restyle('m',leg=1.20,arm=.78,thigh=.80,waist=.82,neck=.72); k.inflate(-.014*k.torso); k.params(); pv,nk=k.Pv[2],k.nk[2]; M,p,X=weap(k); M=M@rotv([0,0,1],TW); X=lambda P:p+np.asarray(P,float)@M.T; neckskin(k); h=Head(k,.161,jaw=.90,lift=.130); h.build(ears=False)
    legs(k,'black'); boot(k,'black','gold',.3); gloves(k,'black',1.75,cuff=False)
    k.shell('plum',np.where(k.isleg>.75,-1,np.minimum(np.where(k.isarm>.05,(1.2-k.ta)*.27,1),np.minimum(k.z-pv+.02,nk+.05-k.z))),.018,relax=8,thick=.01,drape=.4); skirt(k,'plum',pv+.11,.05,.152,.126,.20,cols=10,segs=5,name='skirt',amp=.022,folds=9,thick=.010,inner='black',rim=('gold',.006))
    for d,sg in (('L',1),('R',-1)): # wide sleeves
        A,B=k.jp(f'{d} Forearm'),k.jp(f'{d} Hand'); ax=unit(B-A); s0=unit(np.cross(ax,[0,1,0])); s1=np.cross(ax,s0); L=np.linalg.norm(B-A)
        def f(u,v,A=A,ax=ax,s0=s0,s1=s1,L=L): a=u*2*PI; r_=.050+.085*v**1.3; dr=.15*v**2; return A+np.outer(L*(-.45+v*1.30),ax)+(np.cos(a)*r_)[:,None]*s0+(np.sin(a)*r_)[:,None]*s1+np.outer(dr,[0,.2,-1.])*(1+.25*np.cos(a*3)[:,None])
        def Wf(u,v,d=d): w=np.zeros((len(u),len(k.names))); e=sm(.18,.42,v); w[:,k.j(f'{d} Forearm')]=e; w[:,k.j(f'{d} UpperArm')]=1-e; return w
        k.grid('plum',lambda u,v,f=f:f(1-u,v),40,18,W=Wf,closed=True,thick=.009,inner='violet_in',rim=('gold',.0065))
    # stole with rib-like bars, belt
    for q,a in enumerate((.445,.555)): skirt(k,'cream',pv+.13,.16,.172,.150,.225,cols=2,segs=5,name='sash%d'%q,arc=(a-.032,a+.032),amp=.002,folds=4,thick=.010,rim=('gold',.0045))
    for sg in (-1,1): k.shell('cream',np.where((k.isleg>.3)|(k.isarm>.25),-1,np.minimum(np.minimum(.026-np.abs(k.P[:,0]*sg-.030-.055*sm(pv+.15,nk-.02,k.z)),(-k.N[:,1]+.15)*.1),np.minimum(k.z-pv-.10,nk+.02-k.z))),.036,relax=10,thick=.010,rim=('gold',.0045))
    for i in range(4): z=nk-.14-i*.062; w_=.075-.008*i; y=front(k,z)-.052; t=np.linspace(-1,1,13); k.tube(np.stack([t*w_,y+.030*t*t,z-.020*t*t+.008],1),.0105*(1-.55*t*t),'bone',joint='Spine2' if i<2 else 'Spine1',sides=7,flat=.8)
    band(k,'black',np.minimum(.032-np.abs(k.z-pv-.10),.5-k.isarm),.044); buckle(k,pv+.10,front(k,pv+.10)-.062,r=.046,sides=8)
    # the cope: a great wet cloak
    skirt(k,'team',nk+.0,.07,.205,.125,.30,cols=11,segs=6,name='cape',arc=(-.31,.31),parent='Spine2',amp=.034,folds=8,c=(0,k.nk[1]),back=.12,thick=.013,inner='violet_in',rim=('gold',.0075))
    mantle(k,'cope',.10,.050,drop=.60,rag=.0,fold=.004,rim=('gold',.0075)); mantle(k,'cream',.0,.064,drop=.17,rag=.0,fold=.0,rim=('gold',.005))
    def col(u,v): a=(u-.5)*2*PI*.80+PI/2; r_=.095+.075*v**1.2; return np.stack([np.cos(a)*r_,k.nk[1]+.01+np.sin(a)*r_*.95,nk+.0+v*(.15+.05*np.sin(a))],-1)
    k.grid('cope',lambda u,v:col(1-u,v),40,10,joint='Spine2',thick=.011,inner='violet_in',rim=('gold',.006))
    y=front(k,nk-.09)-.085; ammon(k,'gold',V3(0,y,nk-.085),rotv([1,0,0],PI/2),.05,'Spine2',2.2)
    # halo: a great ammonite rib ring behind the shoulders
    b=V3(0,k.nk[1]+.20,nk+.17); 
    a=np.linspace(0,2*PI,49); k.tube(b+np.stack([np.cos(a)*.27,a*0,np.sin(a)*.27],1),.011,'gold',joint='Spine2',closed=True,sides=7)
    for i in range(14): a_=i/14*2*PI+PI/14; L=.17 if i%2 else .10; d=V3(math.cos(a_),0,math.sin(a_)); s=V3(-d[2],0,d[0]); 
    for i in range(14):
        a_=i/14*2*PI+PI/14; L=.18 if i%2 else .10; d=V3(math.cos(a_),0,math.sin(a_)); s=V3(-d[2],0,d[0]); lock(k,'bone',[b+d*.265,b+d*(.27+L*.5)+s*.010,b+d*(.27+L)+s*.05],.021,th=.7,c=b,joint='Spine2',n=9,sides=8,root=.8,belly=.2)
    # hair: long, silver, straight; one side falls over the face
    line=lambda a: np.where(a<1.0,.44,np.where(a<1.4,.44-(a-1.0)*2,-.55)); h.cap('hair_flood',line,.045); r=np.random.default_rng(4)
    for az,z1,w,t in ((-.80,.0,.20,(-.03,-.06,-.62)),(-.50,.08,.21,(.0,-.07,-.55)),(-.20,.20,.17,(-.04,-.07,-.32)),(.16,.24,.16,(.05,-.07,-.24)),(.46,.18,.16,(.07,-.07,-.30)),(.78,.02,.18,(.05,-.05,-.46))): strand(k,h,'hair_flood',az,.90,z1+.10,[t,(t[0]*1.2,.03,t[2]*.5)],w,.05,.13,th=.32)
    ids=k.rope([(h.c+V3(sg*.115,-.015,-.06),V3(sg*.12,-.10,-1)) for sg in (-1,1)],'hairs','Head',.105,5); idb=k.rope([(h.c+V3(x,.12,-.03),(lambda q,x=x:V3(x*.9*q,.02+.09*q,-.80*q))) for x in (-.08,0,.08)],'hair','Head',.1,5)
    for sg,row in zip((-1,1),ids):
        for j,(az,w) in enumerate(((1.02,.18),(1.30,.23),(1.58,.24))): P=list(h.path(sg*az,.85,-.05,.06,.16,0,4)); J=[k.JP[q] for q in row]; [P.append(J[q]+V3(sg*(j-1)*.004,(j-1)*.040,-.02*j)) for q in range(1,6)]; lock(k,'hair_flood',P,w*h.H*1.15,th=.4,c=h.c+V3(0,.0,-.4),W=ropeW(k,row),n=26,belly=.55,root=.6)
    for i in range(10): x=(i+.5)/10*2-1; az=PI-x*1.3; row=idb[int(np.clip(round(x+1),0,2))]; J=[k.JP[q] for q in row]; P=list(h.path(az,.85,.0,.06,.15,0,4)); [P.append(J[q]+V3((x-round(x))*.10,.02*(i%2),0)) for q in range(1,6)]; lock(k,'hair_flood',P,.05,th=.4,c=h.c+V3(0,-.3,-.4),W=ropeW(k,row),n=24,belly=.55,root=.6)
    # the mitre: two tall leaves, split at the sides
    o=h.c+V3(0,.010,h.H*.52); T=rotv([1,0,0],-.12)
    def mit(u,v,g=0.0): a=u*2*PI; pk=np.abs(np.sin(a))**1.5; h_=v*(.10+.30*pk); w=1+.16*np.sin(np.minimum(1,v*1.2)*PI*.5)-.18*v**3; return o+np.stack([np.cos(a)*(.121+g)*w,np.sin(a)*(.128+g)*(1-.45*v**1.8),h_],-1)@T.T
    k.grid('plum',lambda u,v:mit(1-u,v),72,24,joint='Head',thick=.014,inner='violet_in',rim=('gold',.0085),closed=True)
    for sg in (.25,.75): k.grid('cream',lambda u,v,sg=sg:mit(sg+(u-.5)*.085*(1-.55*v),.10+v*.82,.012),6,18,joint='Head',thick=.006,rim=('gold',.0045))
    a=np.linspace(0,1,49)
    for v_,r_ in ((.05,.017),(.20,.0065)): k.tube(mit(a,a*0+v_,.008),r_,'gold',joint='Head',sides=8,closed=True)
    q=mit(np.array([.75]),np.array([.20]),.022)[0]; k.lathe([(0,.022),(.018,.016),(.024,0)],'glow_flood','Head',at=q,rot=T@rotv([1,0,0],PI/2),sides=8,squash=(1,1.3))
    # crozier with an ammonite in the crook
    z=np.linspace(-1.05,1.02,40); k.tube(X(np.stack([z*0,z*0,z],1)),.0145,'bone',joint='weapon',sides=8)
    for zz in (-.6,-.15,.22,.80): k.lathe([(.015,-.03),(.024,-.018),(.029,0),(.024,.018),(.015,.03)],'gold','weapon',at=X([[0,0,zz]])[0],rot=M,sides=8)
    t=np.linspace(0,1,56); a=-.05+t*7.6; r_=.185*(1-t)**.85+.03; k.tube(X(np.stack([.215-np.cos(a)*r_,t*0,1.02+np.sin(a)*r_],1)),.024*(1-.5*t),'gold',joint='weapon',sides=9); k.lathe([(0,-.045),(.038,-.022),(.046,0),(.038,.022),(0,.045)],'glow_flood','weapon',at=X([[.215,0,1.02]])[0],rot=M,sides=12)
    for i in range(7): a_=.25+i*.45; r1=.185*(1-(a_+.05)/7.6)**.85+.03; c_=np.array([.215-math.cos(a_)*r1,0,1.02+math.sin(a_)*r1]); d=np.array([-math.cos(a_),0,math.sin(a_)]); lock(k,'bone',X([c_+d*.012,c_+d*.045+[0,0,.01],c_+d*.085+[0,0,.03]]),.014,th=.7,c=X([[.215,0,1.02]])[0],joint='weapon',n=7,sides=7,root=.9,belly=.2)
    for i in range(2): rag(k,k.rope([(X([[0,.02*(i*2-1),.78]])[0],M@V3(.22*(i*2-1),.2,-1))],f'rag{i}','weapon',.10,4)[0],'team',.055,0)
    m=Mover(k); st=dict(fR=(-.04,.1,0,-.3),fL=(.03,-.12,0,.1),hip=(0,0,-.03)); rest=dict(hR=(-.38,-.20,-.12),gR=(-.12,-.02,1),cR=1.,hL=(.16,-.33,-.14),gL=(.1,-.2,1),cL=.2)
    m.anim('hero',[(0,dict(fR=(0,.04,0,-.3),fL=(0,-.06,0,.2),yaw=.0,look=-.42,nod=.05,**dict(rest,hL=(.20,-.36,-.10),gL=(.9,.1,.3),aL=(.2,-.5,.8),cL=.15))),(1,{})])
    m.mocap('idle',f'{CA}/m_idle_breathe_01.npz',lambda ph:rest,lean=.02,drop=.0); m.mocap('run',f'{CA}/m_run_neutral_01.npz',lambda ph:dict(hR=(-.32,-.2+.04*math.sin(ph*2*PI),-.18),gR=(-.05,-.45,.9),cR=1.,hL=(.27,-.05-.06*math.sin(ph*2*PI),-.3),gL=(.1,-1,.2)),lean=.2)
    m.anim('cast',[(0,dict(st,**rest)),(.2,dict(hR=(-.30,.10,.30),gR=(-.2,-.5,.8),hL=(.20,-.42,.16),gL=(0,0,1),twist=-.4,lean=-.16,nod=-.08,hip=(0,.05,-.05),cL=.1,ease='out')),(.33,dict(hR=(-.05,-.5,.1),gR=(.02,-1,.15),hL=(.34,.08,-.1),twist=.4,lean=.3,hip=(0,-.1,-.13),nod=.08,ease='in')),(.5,{}),(.8,dict(st,**rest,twist=0.,lean=0.,nod=0.))])
    m.anim('cast2',[(0,dict(st,**rest)),(.22,dict(hR=(-.38,-.2,.38),gR=(-.12,.05,1),hL=(.38,-.22,.44),gL=(0,-1,0),cL=0.,lean=-.28,nod=-.35,hip=(0,.03,.03),ease='out')),(.36,dict(hR=(-.2,-.48,-.26),gR=(0,-.2,1),hL=(.24,-.52,-.22),gL=(0,-.2,1),lean=.5,nod=.25,hip=(0,-.05,-.24),ease='in')),(.5,dict(lean=.42)),(.8,dict(st,**rest,lean=.05,nod=0.))])
    common(m,st,rest,None); paint('fossil',None,(186,152,172),(186,96,255),lash=(44,28,58),h=.175,w=.205,ex=.33,slant=.10,brow=.022,browang=.12,browz=.18,mouth='flat',blush=.0,browc=(120,112,136),glow=True,lower=True); return k
if __name__=='__main__':
    import sys,time; w=kit.WHO
    for n in w: t=time.time(); skin.R.bit_generator.state=np.random.default_rng(5).bit_generator.state; k=globals()[n](); k.write(OUT+n+'.glb'); print(n,sum(k.tris().values()),len(k.names),round(time.time()-t,1),flush=True)
