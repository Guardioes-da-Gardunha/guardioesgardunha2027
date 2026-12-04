import os, numpy as np
from PIL import Image, ImageDraw
import reel as R
from reel import G, INK, MUT, BG, FB, FR, font, text, symbol
exec(open('post_misterio.py').read().split("W,H=1080,1350")[0].split("OUT='capas'")[1])
W,H=1080,1350
OUT='../carrossel_reel1'; os.makedirs(OUT,exist_ok=True)
def slide(n,total,lines,cap=None,top=None,ox=0,oy=0,size=170):
    p=base(W,H,ox,oy); corners(p)
    if top: put(p,fit(top,58,INK,FR,track=6),90,170)
    # fit all lines to the same size
    s=size
    while s>50 and max(font(FB,s).getlength(l.lstrip('*')) for l in lines)>900: s-=4
    y=300 if top else 340
    for l in lines:
        c=G if l.startswith('*') else INK
        put(p,text(l.lstrip('*'),s,c,FB),84,y); y+=int(s*1.12)
    if cap:
        d=ImageDraw.Draw(p); d.line([(90,1090),(420,1090)],fill=G+(255,),width=4)
        t=cap; ss=44
        words=t.split(); rows=[]; cur=''
        for w_ in words:
            if font(FR,ss).getlength((cur+' '+w_).strip())>880: rows.append(cur); cur=w_
            else: cur=(cur+' '+w_).strip()
        rows.append(cur)
        for i,r in enumerate(rows): put(p,text(r,ss,MUT,FR),90,1115+i*58)
    if total>1: put(p,text(f'{n}/{total}',32,INK,FR,track=4),W-90-60,H-100)
    p.convert('RGB').save(f'{OUT}/guardioes-misterio-{n:02d}.png')
S=[
 dict(top='DIZ-SE NO SOPÉ DA SERRA',lines=['QUE A','GARDUNHA','*NUNCA','*DORME.'],size=250,ox=260,oy=520),
 dict(top='DIZEM OS MAIS VELHOS',lines=['Quem sobe','à noite','*nunca sobe','*sozinho.'],size=190,ox=700,oy=200),
 dict(top='O SINO DA CAPELA',lines=['Toca sem','ninguém lá.','*O sacristão','*jura que','*não é ele.'],size=150,ox=100,oy=900),
 dict(top='NO SOPÉ DA SERRA',lines=['Os cães','ladram','para o cume.','*Os donos','*fingem que','*não ouvem.'],size=125,ox=500,oy=1400),
 dict(top='QUEM LÁ VIVE',lines=['Já não','pergunta.','*Dorme com','*um olho','*aberto.'],size=150,ox=900,oy=700),
 dict(lines=['A serra','guarda tudo.','*Falta quem','*a guarde.'],size=200,ox=200,oy=1200),
]
for i,s_ in enumerate(S,1): slide(i,7,**s_)
# slide 6
p=base(W,H,300,1000); corners(p)
put(p,symbol(300),(W-300)//2,150)
put(p,fit('Quem será',150),(W-font(FB,150).getlength('Quem será'))//2,540)
t=fit('o Guardião?',150,G); put(p,t,(W-t.width)//2,690)
t=fit('GUARDIÕES DA GARDUNHA',48,INK,FR,track=6); put(p,t,(W-t.width)//2,1000)
t=fit('INSCRIÇÕES A 16 DE DEZEMBRO',40,G,FR,track=6); put(p,t,(W-t.width)//2,1080)
put(p,text('7/7',32,INK,FR,track=4),W-150,H-100)
p.convert('RGB').save(f'{OUT}/guardioes-misterio-07.png')
# contact sheet
ims=[Image.open(f'{OUT}/guardioes-misterio-{i:02d}.png').resize((360,450)) for i in range(1,8)]
sh=Image.new('RGB',(1500,930),(10,10,10))
for i,im in enumerate(ims): sh.paste(im,(10+(i%4)*370,10+(i//4)*460))
sh.save('../carrossel_reel1/_preview.png'); print('ok')
