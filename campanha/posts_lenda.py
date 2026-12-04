import numpy as np
import os
from PIL import Image, ImageDraw
import reel as R
from reel import G, INK, MUT, BG, FB, FR, font, text, symbol
exec(open('post_misterio.py').read().split("W,H=1080,1350")[0].split("OUT='capas'")[1])
W,H=1080,1350; OUT='../posts_lenda'; os.makedirs(OUT,exist_ok=True)
P=[
 ('2-os-primeiros-guardioes','OS PRIMEIROS GUARDIÕES',['A INVEJA','NA BEIRA','NÃO GRITA.','*ESPERA.'],(900,300)),
 ('3-o-pacto-das-aldeias','O PACTO DAS ALDEIAS',['CADA CAMINHO','TEM UM','GUARDIÃO.','*QUEM O QUISER','*SER, BATE-O.'],(200,1100)),
 ('4-os-registos-perdidos','OS REGISTOS PERDIDOS',['A GARDUNHA','NÃO PODE','FICAR SEM','*GUARDA.'],(600,1300)),
 ('5-quem-sera-o-guardiao','QUEM SERÁ O GUARDIÃO',['50 CAMINHOS.','*NENHUM','*TEM DONO.'],(100,200)),
]
for k,(slug,top,lines,(ox,oy)) in enumerate(P):
    p=base(W,H,ox,oy); corners(p)
    put(p,fit(top,58,INK,FR,track=6),90,170)
    s=250
    while s>60 and max(font(FB,s).getlength(l.lstrip('*')) for l in lines)>900: s-=4
    y=290
    for l in lines:
        put(p,text(l.lstrip('*'),s,G if l.startswith('*') else INK,FB),84,y); y+=int(s*1.12)
    d=ImageDraw.Draw(p); d.line([(90,1170),(420,1170)],fill=G+(255,),width=4)
    put(p,text('Quem será o Guardião?',52,INK,FB),90,1195)
    p.convert('RGB').save(f'{OUT}/guardioes-post-{slug}.png')
import shutil; shutil.copy('capas/post-misterio-a-serra-nunca-dorme.png',f'{OUT}/guardioes-post-1-a-serra-nunca-dorme.png')
fs=sorted(os.listdir(OUT)); sh=Image.new('RGB',(5*290+10,370),(10,10,10))
for i,f in enumerate(fs): sh.paste(Image.open(f'{OUT}/{f}').resize((280,350)),(10+i*290,10))
sh.save('../posts_lenda_preview.png'); print(fs)
