# What differs between the fighters on the way into the game.
CFG=dict(
 hy=dict(src='hyd',mod='hydro',gl='lamp',glovemod='hydro',crew=('lining','mantle','sash0','sash1','band','hlining'),
   drop=('cornea','water','glass','t_glass','arc','hair_','brows','lashes','needle','winding'),
   hair=dict(dark=(.070,.0135,.0050),light=(.360,.088,.026),tip=(.420,.115,.036)),budget=88000,lift=.034,
   drapes=('mantle','mantle_lining','mclasp','mchain'),loosely=('hat_brim','hat_lining','hat_crown','coat','coat_lining','mantle','mantle_lining','yoke','sash0','sash1','sleeve_L','sleeve_R'),both=('sash0','sash1','jabot'),care=dict(head=2.2,iris1=3.,storm=1.4,hat_brim=.5,hat_lining=.4,hat_crown=.6),
   sheet=dict(head=2.6,iris=2.4,sclera=1.6,lash=.5,liner=.8,bolts=.12,locks=.75,corset=1.3,mantle=1.25,mantle_lining=.6,hat_lining=.7,coat_lining=.6,coat=.95,storm=1.2,t_storm=1.,sole=.5,thigh=.7,jabot=.9),
   soft=dict(skin=1.,sclera=.4,locks=.35,linen=.25),soften=dict(sleeve_L=9,sleeve_R=9,yoke=10,thigh_L=12,thigh_R=12,mantle=16,mantle_lining=16,glove_L=1,glove_R=1)),
)
S='/tmp/claude-0/s/971233067352/scratchpad/'
CFG['se']=dict(src='sea',mod='sea',gl='sea',glovemod='parts',caps=False,crew=('wingL','wingR','wing_inL','wing_inR'),drop=('cornea','brows','lashes','hair_','scales','spot','coral_cap','grip_cap','claw_cap','rib_cap','keel_cap','thimbl'),
   strands=[('ragL%d'%i,4,u) for i,u in enumerate(('L_UpperArm','L_UpperArm','L_Forearm'))]+[('ragR%d'%i,4,u) for i,u in enumerate(('R_UpperArm','R_UpperArm','R_Forearm'))],
   hair=dict(dark=(.200,.215,.205),light=(.760,.745,.690),tip=(.560,.660,.620),rough=.38),budget=66000,lift=0.,
   drapes=(),loosely=('gown','bell','frill','wingL','wingR','wing_inL','wing_inR','feet'),both=('frill',),care=dict(head=2.0,iris=3.,feet=.35,nautilus=1.3,coral=.8,haft=.7,glove_L=.8,glove_R=.8),
   sheet=dict(head=2.2,iris=2.4,sclera=1.6,lash=.5,liner=.8,locks=1.0,bodice=1.8,feet=.35,beads=.8,wing_in=.6,gown=.9,bell=1.,frill=.6,nautilus=1.3,rib=1.2,keel=1.3,coral=.8),
   soft=dict(skin=1.,sclera=.4,bellfilm=.5,frillfilm=.6,hair=.35,locks=.35),soften=dict(glove_L=1,glove_R=1,bodice=4))

_front=lambda c:(c[:,1]<.03)|(c[:,2]>.93)
CFG['fl']=dict(bared=('legs','robe'),opens=dict(cope=.55),cut=dict(tunic=_front,tunic_in=_front),lined=dict(cope_in='cope',sleeve_inL='sleeveL',sleeve_inR='sleeveR',tunic_in='tunic'),src='flood',mod='flood',gl='fossil',glovemod='parts',caps=False,crew=('cope_in','sleeve_inL','sleeve_inR','stole1','stole-1'),drop=('cornea','brows','lashes','stubble','fringe','tassel','beard_','side','hair_','pour','thimbl','stone_cap','lead_cap','crocket_cap','foam_cap','wick','clapper','drip_cap','run_cap','cord_cap','rope_cap','pier_cap','arch_cap','trib_cap','bez_cap','barnacles'),
   strands=[('hangL0',3,'L_Hand')]+[('ragL%d'%i,3,'L_Forearm') for i in range(1)]+[('ragR%d'%i,3,'R_Forearm') for i in range(1)],
   hair=dict(dark=(.085,.095,.075),light=(.330,.325,.270),tip=(.200,.215,.170),rough=.36),budget=72000,lift=0.,
   drapes=('candle','drip','run','tray','drop','flame_','amice'),loosely=('legs','robe','robe_top','tunic','tunic_in','cope','cope_in','amice','sleeveL','sleeveR','sleeve_inL','sleeve_inR','hood','undersleeve_L','undersleeve_R','rope'),both=(),care=dict(head=4.2,iris=3.,mitre_in=.2,stone=.75,lead=.45,light=.55,rope=.45,tchain=.6,mchain=.6,robe=.8,robe_top=.6,tunic_in=.5,crocket=.5,glove_L=1.8,glove_R=1.8),
   sheet=dict(legs=.6,head=2.6,iris=2.4,sclera=1.6,lash=.5,liner=.8,locks=.65,hood=1.4,mitre=1.5,mitre_in=.4,cope=1.,cope_in=.55,sleeve_in=.55,tunic_in=.4,robe=.8,robe_top=.8,orphrey=1.5,stole=2.6,stole1=2.6,light=1.2,rope=.7),
   soft=dict(skin=1.,sclera=.4,locks=.35,wax=.8),soften=dict(glove_L=1,glove_R=1,robe_top=8,amice=8,undersleeve_L=3,undersleeve_R=3))
