import os, numpy as np
from PIL import Image, ImageDraw
import reel as R
from reel import G, INK, MUT, BG, FB, FR, font, text, symbol
OUT='capas'
def fit(s,size,color=INK,f=FB,maxw=900,track=0):
    while size>20 and (font(f,size).getlength(s)+track*(len(s)-1))>maxw: size-=2
    return text(s,size,color,f,track=track)
def base(w,h,ox,oy):
    fr=Image.new('RGBA',(w,h),BG+(255,)); fr.alpha_composite(R.CONT.crop((ox,oy,ox+w,oy+h)))
    n=np.random.default_rng(7).integers(0,256,(h,w),dtype=np.uint8)
    fr.alpha_composite(Image.fromarray(np.dstack([n,n,n,np.full((h,w),18,np.uint8)]),'RGBA')); return fr
def corners(fr,m=48,L=40):
    d=ImageDraw.Draw(fr); w,h=fr.size; c=G+(180,)
    for x,y,sx,sy in [(m,m,1,1),(w-m,m,-1,1),(m,h-m,1,-1),(w-m,h-m,-1,-1)]:
        d.line([(x,y+L*sy),(x,y),(x+L*sx,y)],fill=c,width=3)
def put(fr,im,x,y):
    fr.alpha_composite(im,(int(x),int(y)))
W,H=1080,1350
p=base(W,H,260,520); corners(p)
put(p,fit('DIZ-SE NO SOPÉ DA SERRA',58,INK,FR,track=6),90,170)
for i,(ln,c) in enumerate([('QUE A',INK),('GARDUNHA',INK),('NUNCA',G),('DORME.',G)]):
    put(p,fit(ln,260 if i==1 else 250,c),84,260+i*215)
d=ImageDraw.Draw(p); d.line([(90,1170),(420,1170)],fill=G+(255,),width=4)
put(p,text('Quem será o Guardião?',52,INK,FB),90,1195)
p.convert('RGB').save(f'{OUT}/post-misterio-a-serra-nunca-dorme.png'); print('ok')
