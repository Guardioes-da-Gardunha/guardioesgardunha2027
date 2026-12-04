import math, random, sys, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
BG = (20, 24, 22); G = (143, 181, 115); INK = (232, 237, 230); MUT = (167, 178, 170)
FB = '/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyreheroscn-bold.otf'
FR = '/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyreheroscn-regular.otf'
_fc = {}
def font(p, s):
    k = (p, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(p, s)
    return _fc[k]

def clamp(x): return 0.0 if x < 0 else 1.0 if x > 1 else x
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def eio(x): x = clamp(x); return 4*x*x*x if x < .5 else 1 - (-2*x+2)**3/2

# ---------- text sprites ----------
_tc = {}
def text(s, size, color=INK, f=FB, track=0):
    k = (s, size, color, f, track)
    if k in _tc: return _tc[k]
    fo = font(f, size)
    if track == 0:
        l, t, r, b = fo.getbbox(s)
        im = Image.new('RGBA', (r - l + 4, b - t + 4), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((-l + 2, -t + 2), s, font=fo, fill=color)
    else:
        widths = [fo.getlength(c) for c in s]
        tw = int(sum(widths) + track * (len(s) - 1)) + 4
        l, t, r, b = fo.getbbox('ÃQgÇ')
        im = Image.new('RGBA', (tw, b - t + 4), (0, 0, 0, 0))
        d = ImageDraw.Draw(im); x = 2
        for c, w in zip(s, widths):
            d.text((x, -t + 2), c, font=fo, fill=color); x += w + track
    _tc[k] = im
    return im

def fit(s, size, color=INK, f=FB, maxw=912):
    while size > 20 and font(f, size).getlength(s) > maxw: size -= 4
    return text(s, size, color, f)

def put(fr, im, x, y, a=1.0, anchor='l', scale=1.0):
    if a <= 0: return
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    if anchor == 'c': x = x - im.width // 2
    elif anchor == 'r': x = x - im.width
    if a < 1:
        im = im.copy(); al = im.getchannel('A').point(lambda v: int(v * a)); im.putalpha(al)
    fr.alpha_composite(im, (int(x), int(y)))

def rise(fr, im, x, y, t0, t, anchor='l', dy=70, dur=0.55):
    p = eo((t - t0) / dur)
    if p <= 0: return
    put(fr, im, x, y + (1 - p) * dy, p, anchor)

# ---------- background: contours + grain ----------
def bezier(p0, p1, p2, p3, n=24):
    return [((1-u)**3*p0[0]+3*(1-u)**2*u*p1[0]+3*(1-u)*u*u*p2[0]+u**3*p3[0],
             (1-u)**3*p0[1]+3*(1-u)**2*u*p1[1]+3*(1-u)*u*u*p2[1]+u**3*p3[1]) for u in [i/n for i in range(n+1)]]

S2 = 2
CW, CH = 1500, 2600
def make_contours():
    im = Image.new('RGBA', (CW*S2, CH*S2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, cy = CW*0.62*S2, CH*0.40*S2
    for k in range(1, 34):
        pts = []
        for i in range(161):
            a = i/160*math.pi*2
            w = 1+0.10*math.sin(2*a+0.9+k*0.07)+0.06*math.sin(4*a+2.2+k*0.11)+0.035*math.sin(7*a+0.3+k*0.17)
            r = k*58*w*S2
            pts.append((cx+math.cos(a)*r*1.15, cy+math.sin(a)*r*0.95))
        bold = k % 5 == 0
        d.line(pts, fill=G+(int(255*(0.36 if bold else 0.15)),), width=int((2.6 if bold else 1.4)*S2), joint='curve')
    return im.resize((CW, CH), Image.LANCZOS)
CONT = make_contours()
rng = np.random.default_rng(7)
GRAIN = []
for i in range(4):
    n = rng.integers(0, 256, (H, W), dtype=np.uint8)
    a = np.full((H, W), 20, np.uint8)
    GRAIN.append(Image.fromarray(np.dstack([n, n, n, a]), 'RGBA'))
BASE = Image.new('RGBA', (W, H), BG + (255,))

def background(t):
    fr = BASE.copy()
    ox = int(160 + 70*math.sin(t*0.22)); oy = int(260 + t*14)
    fr.alpha_composite(CONT.crop((ox, oy, ox+W, oy+H)))
    return fr

def finish(fr, t):
    fr.alpha_composite(GRAIN[int(t*FPS) // 2 % 4])
    # corner marks
    d = ImageDraw.Draw(fr); c = G + (180,)
    for (x, y, sx, sy) in [(48, 120, 1, 1), (W-48, 120, -1, 1), (48, H-120, 1, -1), (W-48, H-120, -1, -1)]:
        d.line([(x, y+40*sy), (x, y), (x+40*sx, y)], fill=c, width=3)
    return fr

# ---------- symbol ----------
def symbol(size, col=G, bg=BG):
    s = 4; S = size*s; k = S/140
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    P = lambda x, y: (x*k, y*k)
    d.line([P(14, 132), P(126, 10)], fill=col, width=int(7*k)); d.line([P(126, 132), P(14, 10)], fill=col, width=int(7*k))
    for (x, y) in [(126, 10), (14, 10)]:
        d.ellipse([P(x-6, y-6), P(x+6, y+6)], fill=col)
    sh = [P(70, 20), P(118, 34)] + [P(*p) for p in bezier((118, 72), (118, 102), (97, 121), (70, 132))] \
         + [P(*p) for p in bezier((70, 132), (43, 121), (22, 102), (22, 72))[1:]] + [P(22, 34)]
    sh = [P(70, 20), P(118, 34), P(118, 72)] + sh[3:]
    d.polygon(sh, fill=bg)
    d.line(sh + sh[:2], fill=col, width=int(8*k), joint='curve')
    d.polygon([P(36, 102), P(56, 68), P(66, 83), P(78, 59), P(104, 102)], fill=col)
    return im.resize((size, size), Image.LANCZOS)

# ---------- dots ----------
def dot_sprites(dm):
    s = 4; D = dm*s
    ring = Image.new('RGBA', (D, D), (0, 0, 0, 0)); ImageDraw.Draw(ring).ellipse([s, s, D-s, D-s], outline=G+(150,), width=3*s)
    fill = Image.new('RGBA', (D, D), (0, 0, 0, 0)); ImageDraw.Draw(fill).ellipse([s, s, D-s, D-s], fill=G+(255,))
    return ring.resize((dm, dm), Image.LANCZOS), fill.resize((dm, dm), Image.LANCZOS)
DM = 66; RING, FILL = dot_sprites(DM)
order = list(range(50)); random.Random(3).shuffle(order)
LIT = {c: 0.75 + i*0.042 for i, c in enumerate(order)}

# ---------- scenes ----------
LABEL = text('SERRA DA GARDUNHA · 2027', 34, G, FR, track=7)
SC = [3.6, 3.2, 3.9, 3.3, 3.8]
STARTS = [sum(SC[:i]) for i in range(len(SC))]
TOTAL = sum(SC)

def s1(fr, t):
    put(fr, LABEL, 90, 250, eo(t/0.4))
    rise(fr, fit('CINQUENTA', 230), 84, 330, 0.05, t)
    rise(fr, fit('CAMINHOS.', 230, G), 84, 560, 0.22, t)
    gap = 26; gx = (W - (10*DM + 9*gap))//2; gy = 900
    for i in range(50):
        r, c = divmod(i, 10); x = gx + c*(DM+gap); y = gy + r*(DM+gap)
        a = eo((t - 0.35 - c*0.03 - r*0.03)/0.4)
        put(fr, RING, x, y, a)
        p = (t - LIT[i]) / 0.22
        if p > 0:
            sc = 1 + 0.35*math.sin(math.pi*clamp(p)) if p < 1 else 1
            im = FILL if sc == 1 else FILL.resize((int(DM*sc), int(DM*sc)), Image.LANCZOS)
            put(fr, im, x + (DM - im.width)//2, y + (DM - im.height)//2, clamp(p*2))
    n = sum(1 for i in range(50) if t >= LIT[i])
    put(fr, text('%02d / 50' % n, 48, MUT, FR, track=4), W - 90, 1400, eo((t-0.5)/0.4), 'r')

SYM = symbol(300)
def s2(fr, t):
    p = eo(t/0.7)
    put(fr, SYM, W//2, 360 + (1-p)*40, p, 'c', scale=0.82 + 0.18*p)
    rise(fr, fit('UM GUARDIÃO', 200), W//2, 800, 0.35, t, 'c')
    rise(fr, fit('EM CADA.', 200, G), W//2, 1010, 0.55, t, 'c')
    put(fr, text('QUEM GUARDA O CAMINHO, GUARDA O BORDÃO', 30, MUT, FR, track=5), W//2, 1290, eo((t-1.0)/0.5), 'c')

PROF = [(0, 1160), (70, 1135), (110, 1110), (170, 1090), (250, 1135), (330, 1080), (420, 950), (500, 1010), (580, 910),
        (680, 790), (760, 850), (840, 710), (920, 580), (1000, 620), (1080, 600)]
def prof_pts(frac):
    segs = [math.dist(PROF[i], PROF[i+1]) for i in range(len(PROF)-1)]; L = sum(segs)*frac
    out = [PROF[0]]
    for i, s in enumerate(segs):
        if L >= s: out.append(PROF[i+1]); L -= s
        else:
            a, b = PROF[i], PROF[i+1]; out.append((a[0]+(b[0]-a[0])*L/s, a[1]+(b[1]-a[1])*L/s)); break
    return [(x, y*0.62 + 780) for x, y in out]
def s3(fr, t):
    rise(fr, fit('QUEM TEM O', 150), 84, 280, 0.0, t)
    rise(fr, fit('MELHOR TEMPO', 150), 84, 440, 0.15, t)
    green = t > 1.9
    rise(fr, fit('GUARDA O BORDÃO.', 150, G), 84, 600, 1.9, t)
    # profile (supersampled band)
    frac = eio((t - 0.3)/2.6)
    if frac > 0:
        s = 2; band = Image.new('RGBA', (W*s, 820*s), (0, 0, 0, 0)); d = ImageDraw.Draw(band)
        pts = prof_pts(frac); off = 1100
        full = [(x*s, (y-off)*s) for x, y in prof_pts(1.0)]
        area = [(x*s, (y-off)*s) for x, y in pts] + [(pts[-1][0]*s, 820*s), (0, 820*s)]
        d.polygon(area, fill=(42, 49, 46, 255))
        d.line([(x*s, (y-off)*s) for x, y in pts], fill=G+(255,), width=5*s, joint='curve')
        hx, hy = pts[-1]; r = 16*s
        d.ellipse([hx*s-r, (hy-off)*s-r, hx*s+r, (hy-off)*s+r], fill=G+(255,))
        band = band.resize((W, 820), Image.LANCZOS); fr.alpha_composite(band, (0, off))
    # running clock
    secs = max(0.0, t - 0.3) * 137.0
    clock = '%02d:%02d.%d' % (int(secs//60) % 60, int(secs) % 60, int(secs*10) % 10)
    put(fr, text('TEMPO', 30, MUT, FR, track=6), 90, 900, eo((t-0.3)/0.4))
    put(fr, text(clock, 110, G if green else INK), 84, 945, eo((t-0.3)/0.4))

def s4(fr, t):
    rise(fr, fit('E QUALQUER', 170), 84, 380, 0.0, t)
    rise(fr, fit('PESSOA PODE', 170), 84, 560, 0.15, t)
    t0 = 0.75
    if t >= t0:
        p = clamp((t - t0)/0.28); sc = 1.28 - 0.28*eo(p)
        im = fit('ROUBÁ-LO.', 300, G)
        put(fr, im, 84 - (sc-1)*im.width/2, 790 - (sc-1)*im.height/2, clamp(p*3), scale=sc)
        fl = max(0.0, 1 - (t - t0)/0.35)
        if fl > 0:
            fr.alpha_composite(Image.new('RGBA', (W, H), G + (int(70*fl),)))
    put(fr, fit('Bate o tempo do Guardião e o caminho passa a ser teu.', 46, MUT, FR), 90, 1180, eo((t-1.3)/0.5))

SYM2 = symbol(240)
def s5(fr, t):
    p = eo(t/0.6)
    put(fr, SYM2, W//2, 330 + (1-p)*30, p, 'c')
    rise(fr, fit('GUARDIÕES', 190), W//2, 640, 0.2, t, 'c')
    rise(fr, fit('DA GARDUNHA', 190, G), W//2, 840, 0.35, t, 'c')
    lw = int(560*eo((t-0.7)/0.6))
    if lw > 0: ImageDraw.Draw(fr).line([(W//2 - lw//2, 1100), (W//2 + lw//2, 1100)], fill=G+(200,), width=3)
    put(fr, text('INSCRIÇÕES A 16 DE DEZEMBRO', 46, INK, FB, track=6), W//2, 1150, eo((t-0.9)/0.5), 'c')

SCENES = [s1, s2, s3, s4, s5]
def frame(gt):
    i = max(j for j in range(len(STARTS)) if STARTS[j] <= gt + 1e-9)
    t = gt - STARTS[i]
    fr = background(gt)
    SCENES[i](fr, t)
    return finish(fr, gt).convert('RGB')

if __name__ == '__main__':
    mode = sys.argv[1]
    out = os.path.dirname(os.path.abspath(__file__))
    if mode == 'preview':
        for gt in map(float, sys.argv[2:]):
            frame(gt).save(os.path.join(out, 'p_%05.2f.png' % gt))
    else:
        i = int(sys.argv[2]); n = round(SC[i]*FPS)
        tmp = os.path.join(out, 'scene%d.tmp.mp4' % i)
        ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H),
                               '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast',
                               '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp], stdin=subprocess.PIPE)
        for f in range(n):
            ff.stdin.write(frame(STARTS[i] + f/FPS).tobytes())
        ff.stdin.close()
        if ff.wait() == 0: os.replace(tmp, os.path.join(out, 'scene%d.mp4' % i))
        else: sys.exit(1)
