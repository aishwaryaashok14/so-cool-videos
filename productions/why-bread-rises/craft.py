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
def font(n, sz):
    filename, index = F[n]
    pixels = round(sz * S)
    if Path(filename).is_file():
        return ImageFont.truetype(filename, pixels, index=index)
    fallback = {
        "hand": "DejaVuSans-Oblique.ttf", "marker": "DejaVuSans-Bold.ttf",
        "wide": "DejaVuSans-Bold.ttf", "note": "DejaVuSans-Oblique.ttf",
        "type": "DejaVuSerif.ttf", "typebold": "DejaVuSerif-Bold.ttf",
        "cap": "DejaVuSans-Bold.ttf",
    }
    return ImageFont.truetype(fallback[n], pixels)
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
