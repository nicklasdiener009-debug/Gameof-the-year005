"""Makes every texture from noise (nothing copied). tex.py OUT"""
import sys, numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, distance_transform_edt
O=sys.argv[1]; N=1024; rng=np.random.default_rng(4)
fy,fx=np.meshgrid(np.fft.fftfreq(N)*N,np.fft.fftfreq(N)*N,indexing='ij')
def noise(lo,hi,beta=1.6,ax=1.,ay=1.):
    k=np.hypot(fx*ax,fy*ay); a=np.where((k>=lo)&(k<=hi),1/np.maximum(k,1)**beta,0)
    n=np.real(np.fft.ifft2(a*np.exp(2j*np.pi*rng.random((N,N))))); return (n-n.mean())/n.std()
sm=lambda a,b,v:(lambda t:t*t*(3-2*t))(np.clip((v-a)/(b-a),0,1))
def vor(n,seed):
    r=np.random.default_rng(seed); p=r.random((n,2))*N; g=np.full((N,N),1e9); s=np.full((N,N),1e9); idx=np.zeros((N,N),int); Y,X=np.mgrid[0:N,0:N]
    for i,(a,b) in enumerate(p):
        dy=np.abs(Y-a); dx=np.abs(X-b); d=np.minimum(dy,N-dy)**2+np.minimum(dx,N-dx)**2; m=d<g; s=np.where(m,g,np.minimum(s,d)); idx[m]=i; g=np.where(m,d,g)
    return np.sqrt(g),np.sqrt(s),idx
def save(n,alb,h,rough,metal=0,strength=1.,ao=None):
    Image.fromarray((np.clip(alb,0,1)*255).astype(np.uint8)).save(f'{O}/{n}_a.png')
    gx=(np.roll(h,-1,1)-np.roll(h,1,1))*strength; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*strength; z=np.ones_like(h); l=np.sqrt(gx**2+gy**2+1)
    Image.fromarray((np.stack([-gx/l,gy/l,z/l],-1)*127.5+127.5).astype(np.uint8)).save(f'{O}/{n}_n.png')
    ao=np.ones_like(h) if ao is None else ao; Image.fromarray((np.clip(np.stack([ao,rough*np.ones_like(h),metal*np.ones_like(h)],-1),0,1)*255).astype(np.uint8)).save(f'{O}/{n}_o.png')
    # Smaller copies for far away: without them every distant wall sparkles.
    for k in 'ano': open(f'{O}/{n}_{k}.png.import','w').write('[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\ncompress/mode=2\ncompress/high_quality=true\ncompress/normal_map=%d\nmipmaps/generate=true\ndetect_3d/compress_to=0\n'%(1 if k=='n' else 2))
mix=lambda a,b,t:np.array(a)*(1-t[...,None])+np.array(b)*t[...,None]
# wood: fine fibres along x, soft year rings, a few thin cracks
f=noise(10,480,.75,14,1); g=noise(2,40,1.2,9,1); w=noise(1,6,1.5); broad=noise(1,30,1.1,8,1); ring=np.sin((np.mgrid[0:N,0:N][0]/N*2*np.pi*22)+w*1.8+g*1.1); crack=sm(2.1,2.9,noise(8,160,.7,34,1))
h=f*.32+ring*.14-crack*1.5; t=sm(-2.4,2.4,f*.55+ring*.35+broad*.7); save('wood',mix((.36,.245,.15),(.62,.46,.30),t)*(1-.6*crack[...,None]),h,.80+.05*f*.3-.03*ring,0,1.1,1-.5*crack)
# stone: pits, chips, stains
a=noise(2,500,1.15); b=noise(1,12,1.4); pit=sm(1.3,2.4,noise(20,160,.6)); save('stone',(mix((.47,.44,.39),(.72,.68,.60),sm(-2,2,a*.7+b*.6))*(1-.35*pit[...,None])+.05*sm(.8,2,noise(3,30,1.2))[...,None]*np.array([-.5,.2,-.8])),gaussian_filter(a,.8,mode='wrap')*.6-gaussian_filter(pit,1.,mode='wrap')*1.2,.88-.08*sm(0,2,b),0,1.2,1-.5*pit)
# iron: hammered, rust in the hollows
d1,d2,_=vor(260,3); ham=-np.exp(-(d1/26)**2); s=noise(3,480,1.0); ru=sm(.4,1.7,noise(2,60,1.1)+s*.35); scr=sm(1.7,2.6,noise(6,400,.6,40,1))
save('iron',mix(mix((.30,.31,.33),(.52,.53,.55),sm(-1.5,2,s))+.18*scr[...,None],(.34,.17,.085),ru*.75),ham*2.6+s*.22+ru*.35,.42+.42*ru-.12*scr,.95-.75*ru,1.)
# plaster, cloth, leather
a=noise(2,400,1.2); b=noise(1,8,1.4); ck=sm(2.0,2.6,noise(5,90,.8)); save('plaster',mix((.60,.51,.38),(.87,.80,.66),sm(-2.2,1.6,b+a*.35))*(1-.3*ck[...,None]),a*.8-ck*1.5,.93,0,1.1)
Y,X=np.mgrid[0:N,0:N]; wv=np.sin(X/N*2*np.pi*128)*np.where((Y//8)%2==0,1,-1); b=noise(1,40,1.3); save('cloth',np.ones((N,N,3))*(.80+.10*wv+.06*b)[...,None],wv*.5+b*.3,.95,0,.9)
d1,d2,_=vor(900,5); e=sm(0,9,d2-d1); b=noise(1,60,1.3); save('leather',mix((.20,.105,.055),(.42,.245,.135),sm(-2,2,b+e*.6)),e*1.4+b*.2,.62-.12*sm(0,2,b),0,1.2)
# ground: earth with set stones and puddles
d1,d2,ix=vor(330,7); r=np.random.default_rng(2).random(330)[ix]; st=sm(3,15,d2-d1)*(r>.52); a=noise(2,500,1.1); pud=sm(.7,1.5,noise(1,7,1.6))*(1-st)
al=mix(mix((.21,.155,.10),(.42,.325,.22),sm(-2,2,a)),(.47,.44,.39),st)*(.72+.45*r*st+.28*(1-st))[...,None]; al*=(1-.5*pud)[...,None]; save('ground',al,(st*5+a*.8)*(1-pud),np.clip(.93-.82*pud-.08*st,0,1),0,.9,.55+.45*sm(0,16,d2-d1))
a=noise(2,500,.9); b=noise(1,14,1.3); save('grass',mix((.10,.135,.045),(.34,.37,.15),sm(-2,2,a*.8+b*.7)),a,.96,0,1.6)
a=noise(2,200,1.2,1,1); save('water',np.ones((N,N,3))*np.array([.05,.10,.10]),a*1.2,.06,0,.8)
# leaf card, grass card, smoke, flame
def card(n,draw,sz=512): im=Image.new('RGBA',(sz,sz),(60,72,30,0)); draw(ImageDraw.Draw(im),im); im.save(f'{O}/{n}.png')
def leaves(d,im):
    r=np.random.default_rng(1)
    for _ in range(260): x,y=r.normal(256,92,2); l=r.uniform(16,34); t=r.uniform(0,6.28); c=r.uniform(.6,1.25); q=[(x+l*np.cos(t),y+l*np.sin(t)),(x+l*.4*np.cos(t+1.57),y+l*.4*np.sin(t+1.57)),(x-l*np.cos(t),y-l*np.sin(t)),(x+l*.4*np.cos(t-1.57),y+l*.4*np.sin(t-1.57))]; d.polygon(q,fill=(int(92*c),int(104*c),int(42*c),255))
def needles(d,im):
    r=np.random.default_rng(1)
    for x in range(20,492,9):
        s=1-x/560
        for sg in(-1,1): c=r.uniform(.6,1.2); d.line([(x,256),(x-24,256+sg*200*s*r.uniform(.6,1))],fill=(int(48*c),int(70*c),int(40*c),255),width=9)
    d.line([(0,256),(500,256)],fill=(60,42,28,255),width=9)
def blades(d,im):
    r=np.random.default_rng(1)
    for _ in range(70): x=r.uniform(60,450); t=x+r.normal(0,60); y=r.uniform(20,330); c=r.uniform(.6,1.3); d.polygon([(x-7,512),(x+7,512),(t,y)],fill=(int(100*c),int(112*c),int(44*c),255))
card('leaf',leaves); card('needle',needles); card('blade',blades)
yy,xx=np.mgrid[-1:1:512j,-1:1:512j]; rr=np.hypot(xx,yy); n=sm(-1.6,1.8,noise(2,60,1.3)[:512,:512]); al=np.clip(1-rr,0,1)**1.4*n; Image.fromarray((np.dstack([np.ones((512,512,3))*.9*(.75+.25*n[...,None]),al])*255).astype(np.uint8)).save(f'{O}/smoke.png')
v=(yy+1)/2; body=np.clip(1-np.abs(xx+.18*np.sin(v*9)*(1-v))/(.55*v**.7*(1.15-v**5)+1e-3),0,1)*sm(0,.3,v); Image.fromarray((np.dstack([np.ones_like(v),.35+.6*body*v,.06+.5*body**3*v,np.clip(body*1.5,0,1)])*255).clip(0,255).astype(np.uint8)).save(f'{O}/flame.png')
# banners: three coats of arms
def ban(n,A,B,G,k):
    im=Image.new('RGB',(512,1024),A); d=ImageDraw.Draw(im)
    if k==0: d.rectangle([256,0,512,1024],fill=B)
    if k==1: [d.polygon([(0,y),(256,y+130),(512,y),(512,y+100),(256,y+230),(0,y+100)],fill=B) for y in(40,660)]
    if k==2: [d.rectangle([(x)*128,y*128,x*128+128,y*128+128],fill=B) for x in range(4) for y in range(8) if (x+y)%2]; d.rectangle([60,300,452,720],fill=A)
    c=(256,500)
    if k!=1:
        for i in range(12): t=i*np.pi/6; q=[(c[0]+r*np.cos(t+o),c[1]+r*np.sin(t+o)) for r,o in((120,-.13),(172,-.09),(172,.09),(120,.13))]; d.polygon(q,fill=G)
        d.ellipse([c[0]-132,c[1]-132,c[0]+132,c[1]+132],fill=G); d.ellipse([c[0]-88,c[1]-88,c[0]+88,c[1]+88],fill=A); d.rectangle([c[0]-34,c[1]-46,c[0]+34,c[1]+56],fill=G); [d.rectangle([c[0]+x-10,c[1]-66,c[0]+x+10,c[1]-40],fill=G) for x in(-24,0,24)]
    else: d.polygon([(256,330),(360,430),(360,560),(256,650),(152,560),(152,430)],fill=G); d.rectangle([236,360,276,620],fill=A); d.rectangle([180,440,332,480],fill=A)
    d.rectangle([0,0,511,1023],outline=G,width=18); im.save(f'{O}/{n}.png')
ban('ban0',(116,22,28),(78,14,20),(206,160,62),0); ban('ban1',(28,52,92),(206,200,182),(212,170,72),1); ban('ban2',(38,76,48),(196,186,156),(224,190,92),2)
