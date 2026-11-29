from pathlib import Path
from functools import lru_cache
import sys, subprocess, math, re, json, random, bisect
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageColor
from sleeve import extend_sleeve
from craft import S, xy, font, text, line, poly, ellipse, paper, asset, paste, over, rotated, canvas, withshadow, torn_strip, draw_tape
D=Path(__file__).parent
OLD=D
W,H,FPS=1080,1920,24
words=(D/'approved.txt').read_text().split()
def clean(x): return re.sub(r'[^a-z0-9]','',x.lower())
cleanwords=[clean(x) for x in words]
def wordindex(phrase):
    w=list(map(clean,phrase.split()))
    return next(i for i in range(len(words)) if cleanwords[i:i+len(w)]==w)
if (D/'aligned.json').exists():
    timing=json.loads((D/'aligned.json').read_text()); starts=[v[0] for v in timing]; ends=[v[1] for v in timing]
else:
    weights=[.65+.12*min(8,len(clean(w)))+(.64 if w.endswith(('.','?')) else .28 if w.endswith(',') else 0) for w in words]
    q=51.8/sum(weights); starts=[]; ends=[]; current=.16
    for w,wt in zip(words,weights):
        starts.append(current);current+=wt*q;ends.append(current-(.23 if w.endswith(('.','?')) else .03))
DUR=ends[-1]+1.35
def C(phrase):return starts[wordindex(phrase)]
def ease(x):
    x=max(0,min(1,x));return x*x*(3-2*x)
def ramp(t,a,b):return ease((t-a)/(b-a))
def lerp(a,b,u):return a+(b-a)*u
bg=Image.open(OLD/'desk.png').convert('RGBA').resize((W,H),Image.Resampling.LANCZOS)
def trim(a):
    bb=a.getchannel('A').point(lambda v:255 if v>65 else 0).getbbox()
    return a.crop(bb) if bb else a
def sized(img,w,h):
    return ImageOps.contain(img,xy((w,h)),Image.Resampling.LANCZOS)
tiles=Image.open(D/'pieces.png').convert('RGBA')
parts={}
for i,(key,w,h) in enumerate([('yeast',99,119),('sugar',80,76),('knife',220,187),('butter',61,58),('oven',258,249),('wheat',56,83)]):
    tw,th=tiles.size; col,row=i%3,i//3
    bit=tiles.crop((round(col*tw/3),round(row*th/2),round((col+1)*tw/3),round((row+1)*th/2)))
    parts[key]=sized(trim(bit),w,h)
    if key=='butter':
        pa=np.asarray(parts[key]).copy()
        for chan,inc in [(0,18),(1,23),(2,9)]:
            pa[:,:,chan]=np.minimum(255,pa[:,:,chan].astype('int16')+inc)
        parts[key]=withshadow(Image.fromarray(pa),1,2,1.0)
# Cut one real opening through the hero print so the blue cutting mat is visible.
hero=trim(Image.open(D/'toast.png').convert('RGBA'))
hw,hh=hero.size
hot=(.25,.35); a=hero.getchannel('A'); dr=ImageDraw.Draw(a); rr=random.Random(4)
outline=[]
for k in range(96):
    theta=2*math.pi*k/96
    r=1+.09*math.sin(3*theta)+.055*math.cos(5*theta)
    x=.068*math.cos(theta)*r;y=.039*math.sin(theta)*r
    outline.append((hw*(hot[0]+x),hh*(hot[1]+y-.24*x)))
dr.polygon(outline,fill=0);hero.putalpha(a)
toast=sized(hero,460,415);toast_shadow=withshadow(toast,3,8,5)
toastW=toast.width/S;toastH=toast.height/S
TX,TY=360,597
HX,HY=TX+(hot[0]-.5)*toastW,TY+(hot[1]-.5)*toastH

def panel_title():
    p=paper(520,100,'#fff3d5',16,1.9)
    for y in [29,57,83]:line(p,[(4,y),(513,y-.5)],'#dfcea7',.7)
    line(p,[(40,5),(38,96)],'#de9983',1.4)
    text(p,(70,48),'Why bread rises','wide',49,'#332d32','lm',361)
    over(p,parts['wheat'],450,8)
    over(p,rotated(draw_tape(67,18),5),16,0)
    return asset(p,1.3)
TITLE=panel_title()
def note(txt,color='#ffe396',size=32,width=330,angle=-2):
    return torn_strip(width,60,txt,color,angle,'hand',size,'#332e32')
LABELS={k:note(*params) for k,params in {
    'hook':('Where did this hole come from?','#ffe39b',31,452,-2),
    'air':('Tiny pockets of air','#f6de9a',33,320,2),
    'yeast':('yeast','#ffce9b',27,108,4),'sugar':('sugars','#ffdfab',26,116,-3),
    'gas':('Carbon dioxide','#cbe8e7',33,278,2),
    'web':('A stretchy gluten web','#ffdca0',32,351,-2),
    'start':('Starting height','#ffe4a5',26,193,2),
    'oven':('Baking sets the crumb','#f4d9a4',30,353,2),
    'end':('That hole was a bubble.','#ffcc83',34,401,-2),
    }.items()}
def irreg(cx,cy,rx,ry,angle=0):
    return [(cx+rx*math.cos(a)*(1+.025*math.sin(3*a+angle)+.018*math.cos(5*a)),cy+ry*math.sin(a)*(1+.042*math.sin(3*a+angle)+.019*math.cos(5*a))) for a in np.arange(0,2*math.pi,.055)]
def shaped(w,h,points,color,seed):
    p=paper(w,h,color,seed);am=Image.new('L',p.size,0);ImageDraw.Draw(am).polygon([xy(v) for v in points],fill=255);p.putalpha(am);return p
def cutellipse(w,h,color,seed):
    return shaped(w,h,irreg(w/2,h/2,w/2-4,h/2-4,seed),color,seed)
def ring(im,x,y,rx,ry,phase=0,width=2,color='#8b602c'):
    p=irreg(x,y,rx,ry,phase)
    line(im,p+[p[0]],color,width)
# The paper bowl uses a cut-away side so the dough and its initial height stay visible.
bowl_shape=[(17,37),(533,37),(516,107),(490,193),(468,243),(436,271),(398,286),(154,286),(115,270),(89,246),(65,191),(42,118)]
shell=shaped(550,305,bowl_shape,'#c4e5de',82)
sd=ImageDraw.Draw(shell)
line(shell,bowl_shape+[bowl_shape[0]],'#407b87',3)
for n in range(3):
    line(shell,[(37+n*5,65),(54+n*5,115),(76+n*5,159),(90+n*5,179)],'#dceddf',2.1)
line(shell,[(454,234),(473,215),(490,172),(504,129)],'#88b6b7',2)
for x in range(125,455,21):
    line(shell,[(x,269),(x-6,277)],'#8ab4b6',1.2)
for x in range(24,538,17):
    line(shell,[(x,37),(x+4,44)],'#87bcbe',1.15)
# Paint the changing mound on a transparent paper overlay.
BW,BH=550,305
specks=[(random.Random(i*7).uniform(0,1),random.Random(i*29+1).uniform(0,1),random.Random(i+4).uniform(.6,2.1)) for i in range(165)]
moundgrain=paper(BW,BH,'#e6af65',64)
pockets=[(.22,.40),(.37,.63),(.51,.34),(.61,.67),(.77,.4),(.49,.84),(.29,.78),(.68,.27),(.82,.68),(.16,.67)]
@lru_cache(maxsize=55)
def bowl(stage):
    v=stage/50
    img=canvas(BW,BH);over(img,shell,0,0)
    top=184-98*v
    def boundary(x):return top+22*((x-275)/215)**2+1.7*math.sin(x/24)
    left=94-27*v;right=550-left
    points=[(x,boundary(x)) for x in np.linspace(left,right,69)]+[(right-9,231),(433,249),(410,263),(380,269),(167,269),(138,260),(116,245),(left+6,226)]
    layer=moundgrain.copy();mask=Image.new('L',layer.size);ImageDraw.Draw(mask).polygon([xy(p) for p in points],fill=255);layer.putalpha(mask);over(img,layer,0,0)
    line(img,points[:69],'#fff0c3',4); line(img,[(x,y+4) for x,y in points[:69]],'#ad7843',1.3)
    for x0,y0,rad in specks:
        x=left+26+x0*(right-left-56); bot=251
        y=boundary(x)+7+y0*(bot-boundary(x)-11)
        ellipse(img,(x,y,x+rad*1.6,y+rad*.65),'#c19158')
    for j,(fx,fy) in enumerate(pockets):
        x=left+30+fx*(right-left-65);y=boundary(x)+fy*(250-boundary(x))
        rx=(3.8+v*7.2)*(1+.2*math.sin(j));ry=rx*.70
        poly(img,irreg(x,y,rx,ry,j),'#fbdba3')
        ring(img,x,y,rx,ry,j,1,'#a9753d')
    poly(img,irreg(275,36,259,13,8),'#8ec0be')
    rim=[(275+258*math.cos(a),36+13*math.sin(a)) for a in np.linspace(0,2*math.pi,151)]
    line(img,rim,'#4f8489',2.6)
    line(img,rim[:76],'#edf6df',4)
    line(img,[(x,y+3) for x,y in rim[:76]],'#629697',1.2)
    for y in range(65,225,26):
        leftedge=28+(y-44)*.34
        line(img,[(leftedge+7,y),(leftedge+20,y)],'#5b939b',1.8)
    return withshadow(img,3,6,3)
BOWLXY=(349,627);BOWLY=BOWLXY[1]-BH/2
# Enlarged pocket and a corrugated slit-paper web, registered in the same position.
lens=cutellipse(408,339,'#f2c985',21)
for x0,y0,sz in specks:
    x=18+372*x0;y=16+307*y0
    if ((x-203)/187)**2+((y-170)/149)**2<1:
        line(lens,[(x,y),(x+2*sz,y-1)],'#cf9c5c',1.1)
ring(lens,204,171,184,147,.6,1.6,'#b88850')
@lru_cache(maxsize=95)
def cross(idx,web):
    v=idx/29; ww=web/2
    p=lens.copy();cx=204;cy=170
    for j,(x,y) in enumerate([(89,96),(300,92),(97,244),(306,236)]):
        rx=[20,26,20,19][j]*(.7+.34*v);ry=rx*.71
        poly(p,irreg(x,y,rx,ry,j),'#fff0c8');ring(p,x,y,rx,ry,j,1.6,'#c99458')
    rx=40+58*v;ry=29+44*v
    poly(p,irreg(cx,cy,rx+5,ry+5,1),'#ab753c');poly(p,irreg(cx,cy-2,rx+1,ry,1),'#fff1ca')
    if ww:
        # Light and dark alternating folds make an accordion ring around the pocket.
        pts=[]
        for i in range(57):
            a=2*math.pi*i/56; alt=(i%2)*7;pts.append((cx+(rx+11+alt)*math.cos(a),cy+(ry+11+alt)*math.sin(a)))
        line(p,pts,'#ae653f',3.3 if web==2 else 1.9)
        for i in range(0,56,2):
            line(p,[pts[i],pts[i+1]],'#f8e7b5',3)
        for i in [3,10,20,27,31,42,47,52]:
            a=2*math.pi*i/56;x,y=pts[i];dx,dy=math.cos(a),math.sin(a)
            line(p,[(x,y),(x+10*dx-3*dy,y+10*dy+3*dx),(x+18*dx+4*dy,y+18*dy-4*dx),(x+29*dx,y+29*dy)],'#b67745',2.9)
    return withshadow(p,3,7,3.5)
CX,CY=360,614
def gas_token():
    p=cutellipse(44,40,'#a6d9e0',73)
    text(p,(22,18),'CO₂','cap',15,'#214763','mm',35)
    return withshadow(p,1,2,1.2)
chip=gas_token()
handfiles={'pinch':OLD/'hand.png','point':D/'pointing.png'}
hands={}
for pose,path in handfiles.items():
    hi=Image.open(path).convert('RGBA')
    hi=hi.resize(xy((535,237)),Image.Resampling.LANCZOS)
    hi, inset = extend_sleeve(hi, W + 40)
    # Tip measured in the uncropped camera reference.
    an=(25,164) if pose=='pinch' else (20,138)
    for side in [-1,1]:
        sp=hi if side==1 else ImageOps.mirror(hi)
        pad=14
        total=Image.new('RGBA',(sp.width+2*pad,sp.height+2*pad));sh=Image.new('RGBA',sp.size,(33,27,32));sh.putalpha(sp.getchannel('A').filter(ImageFilter.GaussianBlur(5)).point(lambda b:b*60//255))
        total.alpha_composite(sh,(pad+3,pad+8));total.alpha_composite(sp,(pad,pad))
        hands[pose,side]=total,(an[0] if side==1 else hi.width/S-an[0],an[1]+inset/S),pad
def showhand(fr,x,y,side=1,pose='pinch'):
    hand,anchor,pad=hands[pose,side];fr.alpha_composite(hand,(round((x-anchor[0])*S)-pad,round((y-anchor[1])*S)-pad))
def visit(t,a,b,x,y,side=1,pose='point'):
    if t<a-.40 or t>b+.46:return None
    u=ramp(t,a-.40,a)*(1-ramp(t,b,b+.46))
    return (x+side*(1-u)*565,y+(1-u)*82,side,pose)
def al(fr,sp,x,y,scale=1):
    if scale<.01:return
    if abs(scale-1)>.004:
        sp=sp.resize((max(1,round(sp.width*scale)),max(1,round(sp.height*scale))),Image.Resampling.BICUBIC)
    paste(fr,sp,x,y)
def cardin(fr,t,start,txt,x,y,side=1,travel=540):
    if t<start:return None
    f=ramp(t,start,start+.56);px=x+(1-f)*travel*side;py=y+22*(1-f)
    paste(fr,LABELS[txt],px,py)
    if t>start+.98:return
    leave=ramp(t,start+.58,start+.98)
    return px+side*(LABELS[txt].width/S*.39+leave*490),py+8+leave*75,side,'pinch'
def foldtoast(fr,f):
    if f<.012:return
    im=toast_shadow if f>.998 else toast_shadow.resize((max(2,int(toast_shadow.width*f)),toast_shadow.height),Image.Resampling.BICUBIC)
    # A left-side fold, with the original point of contact tracking the right edge.
    left=TX-toast_shadow.width/(2*S);paste(fr,im,left+im.width/(2*S),TY)
def inkline(fr,a,b,col='#a54934',width=3):
    line(fr,[(a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f+math.sin(f*8)*.9) for f in np.linspace(0,1,16)],col,width)
def caption(fr,t):
    i=bisect.bisect_right(starts,t)-1
    if i<0 or t>ends[i]+.12:return
    word=words[i]
    draw=ImageDraw.Draw(fr);f=font('cap',55);p=xy((357,1059))
    draw.text((p[0]+2,p[1]+4),word,font=f,fill='#223548',anchor='mm',stroke_width=4,stroke_fill='#263d54')
    draw.text(p,word,font=f,fill='white',anchor='mm',stroke_width=2,stroke_fill='#253d57')
cutA=C('When you mix');cutB=C('As the dough rests');cutC=C('You can see');cutD=C('In the oven');cutE=C('The next morning')
header_bg=bg.copy();paste(header_bg,TITLE,358,251)
def frame(t):
    fr=header_bg.copy();h=None
    if t<cutA+.68:
        if t>=cutA:paste(fr,bowl(0),*BOWLXY)
        f=1-ramp(t,cutA,cutA+.65);foldtoast(fr,f)
        if t<cutA:paste(fr,LABELS['hook'],355,875)
        h=visit(t,.37,min(C('How did'),cutA-.9),HX,HY,1,'point')
        if t>cutA-.35:
            gripx=TX-toast_shadow.width/(2*S)+toast_shadow.width/S*f-13
            h=visit(t,cutA,cutA+.6,gripx,TY+12,1,'pinch')
    elif t<cutB:
        paste(fr,bowl(0),*BOWLXY)
        h=cardin(fr,t,C('fold tiny'),'air',349,865,-1)
        if t>C('pockets of air')+.6:
            h=visit(t,C('air into'),C('air into')+.35,318,BOWLY+220,1,'point') or h
    elif t<cutC:
        # The pocket stays registered while the gas slip and hand travel to its centre.
        gas=C('carbon dioxide');into=C('into those pockets');gluten=C('Gluten forms');grow=C('pockets grow')+.3
        progress=.07+.50*ramp(t,gas,into+.35)+.43*ramp(t,gluten+1,grow)
        idx=round(29*progress); web=0 if t<gluten else (1 if t<gluten+.35 else 2)
        paste(fr,cross(idx,web),CX,CY)
        for key,x,at in [('yeast',128,C('yeast feeds')),('sugar',245,C('sugars and'))]:
            if t>=at-.50:
                u=ramp(t,at-.50,at+.14);yy=394-(1-u)*95
                paste(fr,parts[key],x,yy);paste(fr,LABELS[key],x+3,yy+66)
                if u<1:h=visit(t,at-.28,at-.03,x-21,yy-2,-1,'pinch')
        if t>=gas-.48:
            if t<gluten-.2:h=cardin(fr,t,gas-.48,'gas',365,860,1) or h
            for j,(dx,dy) in enumerate([(-29,-14),(8,15),(41,-15)]):
                at=gas-.20+j*(into-gas+.3)/3
                if t<at:continue
                u=ramp(t,at,at+.90); xx=lerp(125,CX+dx,u);yy=lerp(747+j*15,CY+dy,u)-18*math.sin(u*math.pi)
                paste(fr,chip,xx,yy)
                if j==2 and t<at+1.25:h=visit(t,at+.12,at+.92,xx-11,yy+6,-1,'point')
        if t>=gluten-.2:
            h=cardin(fr,t,gluten-.2,'web',351,856,1) or h
            ix=C('hold the gas')
            if ix-.5<t<grow+.5:
                u=ramp(t,ix,grow)
                ang=-.45+u*1.3;rad=56+50*progress
                h=visit(t,ix,grow,CX+rad*math.cos(ang),CY+.75*rad*math.sin(ang),1,'point') or h
    elif t<cutD:
        mark=C('Mark the height'); rise=C('and come back');done=C('past the mark')+.30
        v=ramp(t,rise,done);paste(fr,bowl(round(v*50)),*BOWLXY)
        if t>mark-.30:
            u=ramp(t,mark-.3,mark+.5);y=BOWLY+187
            inkline(fr,(150,y),(150+152*u,y),'#ac4736',4)
            paste(fr,LABELS['start'],163,839)
            inkline(fr,(165,802),(151,y+9),'#f8e9be',1.8)
            if t<mark+.95:h=visit(t,mark,mark+.56,152+152*u,y-3,-1,'point')
        if t>=rise-.4:
            # A pink paper tab on the rim pulls the expanding cross-section above the mark.
            x=440;y=BOWLY+178-95*v
            p=ramp(t,rise-.4,rise); tab=canvas(50,27);poly(tab,[(3,22),(4,8),(42,3),(47,15),(37,20)],'#db9769')
            al(fr,tab,x,y,p)
            h=visit(t,rise,done,x+15,y+6,1,'pinch') or h
    elif t<cutE:
        paste(fr,with_oven,317,590)
        f=ramp(t,cutD+.12,cutD+.95)
        al(fr,mini_toast,438+(1-f)*150,636+(1-f)*16)
        h=visit(t,cutD+.18,cutD+.91,468+(1-f)*150,665+(1-f)*16,1,'pinch')
        h=cardin(fr,t,cutD+.96,'oven',348,860,-1) or h
    else:
        u=ramp(t,cutE,cutE+.6)
        foldtoast(fr,u)
        if u<1:h=visit(t,cutE+.05,cutE+.48,TX-toast_shadow.width/(2*S)+toast_shadow.width/S*u-13,TY,1,'pinch')
        butter=C('spread butter');melts=C('melts right');end=C('bubble used')
        if t>=butter-.4:
            a=ramp(t,butter-.4,butter+.4);v=ramp(t,butter+.4,melts+.12);ret=ramp(t,melts+.45,melts+1.05)
            bx=lerp(494,HX,v)+(1-a)*350;by=lerp(654,HY,v)+(1-a)*105
            if t<=melts+.12:al(fr,parts['butter'],bx,by,.96)
            else:al(fr,parts['butter'],HX,HY,.96+.10*ramp(t,melts+.16,melts+.7))
            if ret<1:
                kx=bx+105+ret*400;ky=by+76+ret*130
                paste(fr,knife,kx,ky);h=(kx+74,ky+56,1,'pinch')
        h=cardin(fr,t,end-.15,'end',343,871,-1) or h
    if h:showhand(fr,*h)
    caption(fr,t)
    return fr.convert('RGB')
with_oven=withshadow(parts['oven'],3,5,3)
mini_toast=withshadow(sized(hero,146,135),2,3,2)
knife=withshadow(parts['knife'],2,4,2)
if __name__=='__main__':
    if 'sheet' in sys.argv:
        times=[.9,cutA+.35,C('tiny pockets')+.7,C('sugars and')+.4,C('into those')+.4,C('hold the gas')+.3,C('Mark the height')+1,C('risen past')+.4,cutD+1.3,C('spread butter')+.6,C('melts right')+.10,DUR-.29]
        sheet=Image.new('RGB',(4*215,3*382))
        for k,t in enumerate(times):
            fr=frame(t);fr.thumbnail((215,382),Image.Resampling.LANCZOS);sheet.paste(fr,((k%4)*215,(k//4)*382))
        sheet.save(D/'review.jpg',quality=90);print(DUR,times)
    else:
        ff=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(D/'picture.mp4')],stdin=subprocess.PIPE)
        for k in range(math.ceil(DUR*FPS)):ff.stdin.write(frame(k/FPS).tobytes())
        ff.stdin.close();sys.exit(ff.wait())
