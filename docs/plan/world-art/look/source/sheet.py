import sys; from PIL import Image, ImageDraw, ImageFont
D='./'; F=lambda n,s: ImageFont.truetype('fonts/'+n,s); B=lambda s:F('AlegreyaSans-Bold.ttf',s); M=lambda s:F('AlegreyaSans-Medium.ttf',s)
W=1600; im=Image.new('RGB',(W,3170),(34,32,30)); d=ImageDraw.Draw(im); L=(240,232,214)
d.text((W/2,60),'How the game could look',font=F('Cinzel%5Bwght%5D.ttf',60),fill=(255,250,235),anchor='mm')
im.paste(Image.open(D+'factory.png').convert('RGB'),(0,130)); im.paste(Image.open(D+'style.png').convert('RGB'),(0,1210))
d.text((40,1170),'A factory at work',font=B(42),fill=L,anchor='lm'); d.text((40,2250),'Left: a wall that gets fed. Right: a wall that crumbles.',font=B(42),fill=L,anchor='lm')
y=2350; d.text((40,y),'Roof: what the building does',font=B(42),fill=L,anchor='lm')
for i,(c,t) in enumerate([('#c2a25c','digs or drives'),('#4d6274','fire and metal'),('#5f8a56','wood and cloth'),('#a85a45','assembles or stores')]):
    x=40+i*390; d.polygon([(x,y+112),(x+45,y+52),(x+90,y+112)],fill=c); d.text((x+104,y+88),t,font=M(34),fill=L,anchor='lm')
y=2540; d.text((40,y),'Signal arm: is it running?',font=B(42),fill=L,anchor='lm')
import math
for i,(a,c,t) in enumerate([(55,'#f4ecd6','up: working'),(0,'#e2b23c','level: waiting'),(-55,'#c8404f','down: blocked'),(None,'#777','no arm, lamp: no power')]):
    x=60+i*390; py=y+92; d.line([x,py+36,x,py-46],fill='#8a5f3a',width=10)
    if a is None: d.ellipse([x-15,py-60,x+15,py-30],fill='#ff8a3c')
    else: s=math.radians(a); d.line([x,py-20,x+68*math.cos(s),py-20-68*math.sin(s)*.72],fill=c,width=18)
    d.text((x+(82 if a is not None else 30),py),t,font=M(34),fill=L,anchor='lm')
y=2750; d.text((40,y),'Weapon and loot tiers: colour plus a count of studs',font=B(42),fill=L,anchor='lm')
for i,(c,t) in enumerate([('#9e9e9c','Worn'),('#68a85c','Forged'),('#528ed0','Fine'),('#9c68c8','Masterwork'),('#e8b84a','Royal')]):
    x=95+i*312; py=y+125; d.polygon([(x-13,py),(x+13,py),(x+13,py+165),(x,py+195),(x-13,py+165)],fill='#c9ced2'); d.line([x,py+4,x,py+175],fill='#8f979d',width=4)
    d.rounded_rectangle([x-52,py-13,x+52,py+5],6,fill=c); d.rectangle([x-9,py+5-62,x+9,py-13],fill='#54392a'); d.ellipse([x-16,py-80,x+16,py-48],fill=c)
    for q in range(i+1): d.polygon([(x+48+q*25,py+88),(x+59+q*25,py+101),(x+48+q*25,py+114),(x+37+q*25,py+101)],fill=c)
    d.text((x+36,py+50),t,font=B(36),fill=L,anchor='lm')
d.text((40,3130),'A sketch made with simple shapes. Not from the game engine.',font=M(34),fill=(190,180,164),anchor='lm'); im.save(D+'look.png')
