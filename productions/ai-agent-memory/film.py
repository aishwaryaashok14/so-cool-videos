from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
import math, random, json, bisect, subprocess, sys, wave
import numpy as np
from functools import lru_cache

D=Path(__file__).parent
S=1.5; W,H=1080,1920; FPS=25
INK='#162742'; BLUE='#164881'; RED='#bd462e'; FOLDER='#ce9242'
F={'hand':('/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf',0),
   'marker':('/System/Library/Fonts/MarkerFelt.ttc',0),'wide':('/System/Library/Fonts/MarkerFelt.ttc',1),
   'note':('/System/Library/Fonts/Noteworthy.ttc',1),'type':('/System/Library/Fonts/Supplemental/AmericanTypewriter.ttc',0),
   'typebold':('/System/Library/Fonts/Supplemental/AmericanTypewriter.ttc',2),
   'cap':('/System/Library/Fonts/Avenir Next.ttc',8)}
@lru_cache(None)
def font(n,sz): return ImageFont.truetype(F[n][0],round(sz*S),index=F[n][1])
def xy(p): return tuple(round(x*S) for x in p)
def canvas(w,h):return Image.new('RGBA',xy((w,h)),(0,0,0,0))
def line(im,points,color,w=1):
    ImageDraw.Draw(im).line([xy(p) for p in points],fill=color,width=max(1,round(w*S)),joint='curve')
def ellipse(im,box,fill,outline=None,width=1):ImageDraw.Draw(im).ellipse(xy(box),fill=fill,outline=outline,width=round(width*S))
def text(im,p,txt,n,sz,color=INK,anchor='lm',maxw=None):
    while maxw and font(n,sz).getlength(txt)>maxw*S and sz>8:sz-=.5
    ImageDraw.Draw(im).text(xy(p),txt,fill=color,font=font(n,sz),anchor=anchor,stroke_width=0)
def poly(im,pts,col):ImageDraw.Draw(im).polygon([xy(p) for p in pts],fill=col)
def over(im,other,x,y):im.alpha_composite(other,xy((x,y)))
def paper(w,h,col,seed=10,rip=1.75):
    from PIL import ImageColor
    rng=random.Random(seed);nr=np.random.default_rng(seed)
    arr=np.empty((round(h*S),round(w*S),4),np.uint8); HH,WW=arr.shape[:2]
    grain=nr.normal(0,2.3,(HH,WW)).astype(np.float32)
    wash=np.array(Image.fromarray(nr.integers(0,255,(10,9),dtype=np.uint8)).resize((WW,HH),Image.Resampling.BICUBIC),dtype=np.float32)/48-2.7
    for k,c in enumerate(ImageColor.getrgb(col)):arr[:,:,k]=np.clip(c+grain+wash,0,255)
    arr[:,:,3]=255
    im=Image.fromarray(arr);mask=Image.new('L',(WW,HH));md=ImageDraw.Draw(mask)
    pts=[(x,2+rng.uniform(-rip,rip)) for x in range(3,w-3,4)]+[(w-3+rng.uniform(-rip,rip),y) for y in range(3,h-3,4)]+[(x,h-3+rng.uniform(-rip,rip)) for x in range(w-4,2,-4)]+[(3+rng.uniform(-rip,rip),y) for y in range(h-4,2,-4)]
    md.polygon([xy(p) for p in pts],fill=255);im.putalpha(mask);return im
def rotated(im,deg):return im.rotate(deg,Image.Resampling.BICUBIC,expand=True)
def withshadow(im,dx=3,dy=5,blur=2.5,strength=105):
    pad=round((abs(dx)+abs(dy)+blur*4)*S)
    out=Image.new('RGBA',(im.width+2*pad,im.height+2*pad))
    am=Image.new('L',out.size);am.paste(im.getchannel('A'),(pad+round(dx*S),pad+round(dy*S)))
    am=am.filter(ImageFilter.GaussianBlur(blur*S)).point(lambda v:v*strength//255)
    layer=Image.new('RGBA',out.size,(24,21,23));layer.putalpha(am);out.alpha_composite(layer);out.alpha_composite(im,(pad,pad))
    return out
def asset(im,tilt=0):return withshadow(rotated(im,tilt))
def paste(im,sp,x,y):
    im.alpha_composite(sp,(round(x*S-sp.width/2),round(y*S-sp.height/2)))
def torn_strip(w,h,label,col,tilt=0,n='hand',sz=30,ink=INK):
    p=paper(w,h,col,round(w+h),1.4);text(p,(w/2,h/2-1),label,n,sz,ink,'mm',w-19);return asset(p,tilt)
def draw_tape(w,h):
    im=paper(w,h,'#d0be8c',w+h,1.5)
    for j in range(6,h,5):line(im,[(4,j),(w-4,j-.7)],'#c3af80',.45)
    im.putalpha(im.getchannel('A').point(lambda x:int(x*.76)));return im
def staple(im,x,y):
    line(im,[(x+1,y+1),(x+17,y+1)],'#614b38',2.6);line(im,[(x,y),(x+16,y)],'#cdc9bb',2)

# The permanent title and its printed robot form one clippable piece of desk ephemera.
title=canvas(685,254)
slip=paper(545,187,'#fff5db',7,2.2)
for y in range(26,183,24):line(slip,[(3,y),(539,y+.3)],'#dccdb0',.65)
line(slip,[(27,4),(26,183)],'#dfa393',1.3)
text(slip,(45,58),'How do AI agents','hand',49,INK,maxw=422)
text(slip,(41,122),'remember?','wide',66,INK,maxw=402)
line(slip,[(47,161),(118,158),(218,159),(306,155),(376,154)],RED,3.2)
slip=rotated(slip,1.2);over(title,slip,5,40)
robot=Image.open(D/'robot.png').convert('RGBA');robot=robot.crop(robot.getbbox());robot.thumbnail(xy((222,225)),Image.Resampling.LANCZOS)
title.alpha_composite(robot,(round(464*S),round(9*S)));over(title,rotated(draw_tape(72,23),-8),52,32)
TITLE=asset(title,.6)
def day(label,tilt):
    im=paper(232,61,'#ffcf66',len(label),1.0)
    text(im,(116,31),label,'typebold',31,INK,'mm')
    line(im,[(24,51),(206,50)],'#b76f32',.8);return asset(im,tilt)
MON=day('Monday',2.5);FRI=day('Friday',-2.5)
def speech(lines,color,seed,angle):
    p=paper(300,122,color,seed,1.7)
    text(p,(18,35),'“','typebold',51,RED)
    text(p,(50,39),lines[0],'hand',33,INK,maxw=230)
    text(p,(48,85),lines[1],'hand',35,INK,maxw=234)
    return asset(p,angle)
SAID=speech(['Three bullets.','Blockers first.'],'#fff0af',11,2)
ASK=speech(['How did the','launch go?'],'#ffe5ce',14,-1.7)
current=torn_strip(240,47,'in this chat','#c7e7e9',-3,sz=28)
# An actual file pocket is built in two layers. Its front occludes an inserted index slip.
folder=canvas(276,197)
flat=paper(272,173,'#c8944f',33,1.0);over(folder,flat,2,20)
poly(folder,[(6,30),(7,9),(23,5),(91,7),(102,20),(268,23),(271,49)],'#d2a05c')
line(folder,[(9,31),(18,14),(88,14),(99,24)],'#9f773e',.9)
back=asset(folder,1)
face=canvas(276,197)
p=paper(272,111,'#deaf70',34,1.3);over(face,p,2,82)
line(face,[(7,87),(70,90),(108,94),(141,96),(170,93),(211,88),(267,86)],'#ad804b',2)
line(face,[(7,190),(48,156)],'#bf8f57',.8);line(face,[(269,191),(236,157)],'#bf8f57',.8)
lab=paper(213,67,'#f6e9cb',19,1.4)
text(lab,(107,22),'Long-term memory','hand',25,INK,'mm',198)
text(lab,(107,48),'your profile','type',15,BLUE,'mm')
over(face,rotated(lab,-1),33,106)
front=asset(face,1)
card=paper(245,101,'#ffd15e',128,1.2)
for y in (38,65,89):line(card,[(12,y),(234,y)],'#d9aa4c',.7)
text(card,(122,25),'3 bullets','hand',30,INK,'mm')
text(card,(122,60),'blockers first','hand',29,INK,'mm')
idx=asset(card,-1.5)
copy=torn_strip(265,60,'3 bullets · blockers first','#ffd15e',1.7,sz=25)
def facts_asset():
 p=paper(293,106,'#e1ebe5',41,1.2);text(p,(18,20),'LAUNCH NOTES','typebold',16,BLUE)
 line(p,[(16,35),(277,35)],'#7e9d9a',.8)
 text(p,(17,53),'Beta live  /  fix in review','hand',21,INK,maxw=257)
 text(p,(18,82),'Login bug still open','hand',22,INK,maxw=257)
 staple(p,245,17);return asset(p,-2.5)
facts=facts_asset()
def report(count):
 p=paper(310,166,'#fff7e4',53,1.4)
 for y in [59,88,118,149]:line(p,[(15,y),(288,y-.5)],'#e0d1ad',.7)
 text(p,(18,25),'Weekly update','typebold',23,INK,maxw=245)
 for j,st in enumerate(['Login bug still open','Beta is live','Fix in review'][:count]):
    y=63+j*34
    if j==0:
      poly(p,[(14,y-10),(255,y-13),(257,y+11),(17,y+13)],'#ffdd88')
    ellipse(p,(21,y-3,27,y+3),RED if j==0 else INK)
    text(p,(39,y),st,'hand',24,INK,maxw=251)
 return asset(p,2)
reports=[report(i) for i in range(4)]
summary=torn_strip(550,70,'One preference. Two chats.','#ffad84',-1.3,'hand',40)
# The tiny turned-arrow is drawn frame by frame to trace the handoff between columns.
def arrow(t,im):
 if t<30.0:return
 f=min(1,(t-30)/1.25);pts=[]
 for i in range(72):
    u=i/71
    x=273+167*u
    y=678-28*math.sin(math.pi*u)-41*u
    pts.append((x,y))
 for n in range(0,min(71,round(71*f)),9):
    line(im,pts[n:min(n+5,round(71*f)+1)],'#fff1af',2)
 if f>.96:line(im,[(429,635),(441,636),(435,646)],'#fff1af',2.4)
def ease(x): return (1-math.cos(math.pi*max(0,min(1,x))))/2
def smooth(a,b,t):return ease((t-a)/(b-a))
def blend(a,b,f):return a+(b-a)*f
bg=Image.open(D/'desk.png').convert('RGB').resize((W,H),Image.Resampling.LANCZOS).convert('RGBA')
# Both entrances use the same photographed skin, cuff and lighting.
handbase=Image.open(D/'hand.png').convert('RGBA')
hands={}
for side in (-1,1):
 hi=handbase if side==1 else ImageOps.mirror(handbase)
 hi=hi.resize(xy((600,265)),Image.Resampling.LANCZOS)
 sh=hi.getchannel('A').filter(ImageFilter.GaussianBlur(8)).point(lambda x:x*83//255)
 hi2=Image.new('RGBA',(hi.width+30,hi.height+38));ss=Image.new('RGBA',hi.size,(48,39,40));ss.putalpha(sh)
 hi2.alpha_composite(ss,(10,18));hi2.alpha_composite(hi,(0,0))
 hands[side]=hi2
def hand_at(frame,cx,cy,side):
 left=cx-(38 if side==1 else 562);top=cy-191
 frame.alpha_composite(hands[side],xy((left,top)))
# Gesture visits a prop's nearest outer corner; the cuff stays anchored to the edge.
def drag(frame,t,start,end,sprite,x,y,side,travel=200,dy=90,offset=0):
 if t<start:return None
 f=smooth(start,end,t)
 edge=(720-x if side==1 else x)+sprite.width/(2*S)+8
 dx=(1-f)*max(travel,edge)*side; yy=(1-f)*dy
 paste(frame,sprite,x+dx,y+yy)
 if t>end+.40:return None
 lift=smooth(end+.06,end+.40,t)
 return (x+dx+side*(offset or min(88,sprite.width/S*.29))+side*lift*465,y+yy+3+lift*93,side)
def point(t,arrive,leave,x,y,side):
 if t<arrive-.42 or t>leave+.5:return None
 amt=smooth(arrive-.42,arrive,t)*(1-smooth(leave,leave+.5,t))
 return (x+(1-amt)*side*535,y+(1-amt)*75,side)
def folderpos(t):return 179,767
def cardpos(t):
 # Lower the strip into the file after the handwriting has become readable.
 a=smooth(20.72,21.68,t); b=smooth(22.05,22.48,t)
 return blend(-100,179,a),blend(605,681,a)+14*b
words=json.loads((D/'words.json').read_text());starts=[w['start'] for w in words]
@lru_cache(None)
def cap_img(w):
 f=font('cap',43)
 l,t,r,b=f.getbbox(w,anchor='mm')
 cw=max(9,r-l+40);ch=round(76*S);im=Image.new('RGBA',(cw,ch))
 p=(cw/2,ch/2)
 sh=Image.new('RGBA',im.size)
 ImageDraw.Draw(sh).text((p[0]+2,p[1]+4),w,font=f,anchor='mm',fill=(6,23,58,190),stroke_width=3,stroke_fill=(9,27,65,150))
 im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2.3)))
 ImageDraw.Draw(im).text(p,w,font=f,anchor='mm',fill='#fffefa',stroke_width=1,stroke_fill='#c6d8e4')
 return im
def compose(t):
 out=bg.copy(); touches=[]
 def add(*args):
    r=drag(out,t,*args)
    if r:touches.append(r)
 def gest(*args):
    r=point(t,*args)
    if r:touches.append(r)
 # Set the opening card onto the mat, then slide it up to free the workspace.
 f=smooth(3.58,4.80,t);g=smooth(0,.70,t)
 tx=360+(1-g)*52;ty=blend(505,246,f)+(1-g)*22
 paste(out,TITLE,tx,ty)
 if t<1.23:
    a=smooth(.62,1.20,t);touches.append((tx+205+a*400,ty+44+a*104,1))
 if 3.27<t<5.01:
    enter=smooth(3.27,3.58,t);leave=smooth(4.68,5.01,t)
    touches.append((tx+212+(1-enter+leave)*330,ty+32,1))
 add(4.72,5.32,MON,181,394,-1,194,52)
 add(6.35,7.43,SAID,184,508,-1,254,85)
 gest(9.20,9.79,158,547,-1)
 add(11.18,12.30,current,174,607,-1,233,41)
 gest(13.64,14.65,215,586,-1)
 fx,fy=folderpos(t)
 if t>=17.7:
    a=smooth(17.70,19.19,t);pfx=fx-(1-a)*344;pfy=fy+(1-a)*90
    paste(out,back,pfx,pfy)
    if t>=20.72:
       xx,yy=cardpos(t);paste(out,idx,xx,yy)
       if t<=22.78:
         lift=smooth(22.46,22.78,t);touches.append((xx-57-lift*416,yy-18+lift*32,-1))
    paste(out,front,pfx,pfy)
    if t<=19.6:
       lift=smooth(19.20,19.6,t);touches.append((pfx-75-lift*440,pfy+34+lift*65,-1))
 add(23.64,24.47,FRI,539,394,1,220,45)
 add(25.42,26.50,ASK,538,507,1,235,65)
 gest(28.95,29.82,168,682,-1)
 arrow(t,out)
 if t>=30.70:
    cf=smooth(30.70,32.39,t)
    cx=blend(181,535,cf);cy=blend(680,623,cf)-math.sin(cf*math.pi)*50
    paste(out,copy,cx,cy)
    if t<=32.78:
       lift=smooth(32.38,32.78,t);touches.append((cx+77+lift*465,cy+lift*72,1))
 add(33.94,35.55,facts,534,748,1,266,79)
 gest(36.55,37.52,586,628,1)
 count=0 if t<39.68 else 1 if t<41.39 else 2 if t<42.12 else 3
 add(38.15,39.52,reports[count],534,911,1,275,54)
 gest(40.10,40.68,631,888,1)
 if t>41.2 and t<42.85:
    gest(41.60,42.40,631,922+28*smooth(41.70,42.23,t),1)
 add(45.76,47.01,summary,345,1051,-1,329,70)
 # Captions remain above the hand, in a dedicated clear zone.
 if touches:hand_at(out,*touches[-1])
 j=bisect.bisect_right(starts,t)-1
 if j>=0:
    w=words[j]
    until=(starts[j+1] if j+1<len(words) and words[j+1]['seg']==w['seg'] else w['end']+.12)
    if t<until:paste(out,cap_img(w['text']),360,1144)
 return out.convert('RGB')
def sheet():
 moments=[.92,5.62,9.68,15.40,21.7,26.99,31.70,35.95,40.56,43.63,47.28,50.7]
 grid=Image.new('RGB',(4*245,3*455),'#f3f0e8');dr=ImageDraw.Draw(grid)
 for i,t in enumerate(moments):
    frm=compose(t).resize((240,426),Image.Resampling.LANCZOS)
    x=(i%4)*245;y=(i//4)*455
    grid.paste(frm,(x,y));dr.text((x+9,y+429),f'{t:.1f}s',fill=INK)
 grid.save(D/'sheet.jpg',quality=85);compose(49.4).resize((540,960)).save(D/'end.jpg',quality=90)
if __name__=='__main__':
 if '--review' in sys.argv:sheet();sys.exit()
 outname=sys.argv[1]
 with wave.open(str(D/'vo.wav')) as a:duration=a.getnframes()/a.getframerate()
 p=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',str(D/'mix.wav'),'-map','0:v','-map','1:a','-c:v','libx264','-preset','veryfast','-threads','5','-crf','20','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','aac','-b:a','160k','-movflags','+faststart',outname],stdin=subprocess.PIPE)
 for k in range(math.ceil(duration*FPS)):
    p.stdin.write(compose(k/FPS).tobytes())
    if k%250==0:print('frame',k,flush=True)
 p.stdin.close()
 if p.wait():raise SystemExit('ffmpeg failed')
