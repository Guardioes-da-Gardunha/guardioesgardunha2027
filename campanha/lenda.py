import math, random, sys, os, subprocess
from PIL import Image, ImageDraw
import reel as R
from reel import W, H, FPS, G, INK, MUT, BG, FB, FR, font, text, put, rise, eo, clamp, background, finish, symbol

MAXW = 912
_lt = {}
def ltext(s, size, color=INK, f=FB):
    k = (s, size, color, f)
    if k in _lt: return _lt[k]
    fo = font(f, size); asc, desc = fo.getmetrics()
    w = int(fo.getlength(s)) + 8
    im = Image.new('RGBA', (w, asc + desc + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((2, 2), s, font=fo, fill=color)
    _lt[k] = im; return im
def _greedy(s, fo, maxw):
    words = s.split(); lines = []; cur = ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if fo.getlength(t) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines
def wrap(s, size, f=FB, maxw=MAXW):
    fo = font(f, size); best = _greedy(s, fo, maxw); m = maxw
    while m > 200:
        m -= 20; c = _greedy(s, fo, m)
        if len(c) > len(best): break
        best = c
    return best

def layout(paras, size):
    size = min(size, 150)
    for txt, _ in paras:
        while size > 116 and font(FB, size).getlength(txt) > MAXW: size -= 2
    out = []
    for txt, c in paras:
        for ln in wrap(txt, size): out.append((ln, c))
    return out, size

SYM_S = symbol(150); SYM_M = symbol(230); SYM_XS = symbol(64)
COVER = [['A SERRA QUE', 'NUNCA DORME'], ['OS PRIMEIROS', 'GUARDIÕES'], ['O PACTO', 'DAS ALDEIAS'], ['OS REGISTOS', 'PERDIDOS'], ['QUEM SERÁ', 'O GUARDIÃO?']]
CHAPS = ['A serra que nunca dorme', 'Os primeiros guardiões', 'O pacto das aldeias', 'Os registos perdidos', 'Quem será o Guardião?']

def beat_text(fr, t, b, top=None):
    lines, size = layout(b['lines'], b.get('size', 140))
    lh = int(size * 1.08)
    cap = wrap(b['cap'], 46, FR) if b.get('cap') else []
    block = len(lines) * lh + (40 + len(cap) * 58 if cap else 0)
    y = top if top is not None else int(900 - block / 2)
    for i, (ln, c) in enumerate(lines):
        rise(fr, ltext(ln, size, c), 84, y + i * lh, 0.08 + i * 0.14, t, dy=60)
    y += len(lines) * lh + 40
    t0 = 0.3 + len(lines) * 0.14
    for j, ln in enumerate(cap):
        put(fr, ltext(ln, 46, MUT, FR), 90, y + j * 58, eo((t - t0) / 0.5))
    return y

def g_lights(fr, t):
    rnd = random.Random(11)
    for k in range(14):
        x = rnd.uniform(120, 960); y = rnd.uniform(260, 560); ph = rnd.uniform(0, 6); sp = rnd.uniform(2, 4)
        a = clamp(t / 0.6) * (0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * sp + ph)))
        r = rnd.uniform(4, 9)
        dx = (t * rnd.uniform(-30, 30))
        im = Image.new('RGBA', (60, 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.ellipse([30 - r * 2.4, 30 - r * 2.4, 30 + r * 2.4, 30 + r * 2.4], fill=G + (50,)); d.ellipse([30 - r, 30 - r, 30 + r, 30 + r], fill=INK + (255,))
        put(fr, im, x + dx - 30, y - 30, a)

VILLAGES = ['Alpedrinha', 'Castelo Novo', 'Alcongosta', 'Souto da Casa', 'Louriçal do Campo', 'São Vicente da Beira', 'Fundão']
def b_villages(fr, t, b):
    put(fr, text('ONDE O GRANITO DEIXAVA', 34, G, FR, track=7), 90, 330, eo(t / 0.4))
    for i, v in enumerate(VILLAGES):
        p = eo((t - 0.25 - i * 0.22) / 0.45)
        if p > 0:
            ImageDraw.Draw(fr).line([(84, 452 + i * 104), (84 + int(40 * p), 452 + i * 104)], fill=G + (255,), width=4)
            put(fr, text(v.upper(), 86, INK), 150 + (1 - p) * 40, 412 + i * 104, p)
    put(fr, text('Gente honesta, lutadora e teimosa como as pedras.', 46, MUT, FR), 90, 1170, eo((t - 2.0) / 0.5))

def b_broken(fr, t, b):
    s = 3; Wd, Hd = 700, 420; im = Image.new('RGBA', (Wd * s, Hd * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    p = eo((t - 0.25) / 0.5)
    # one bordao, snapped in the middle: two halves pulling apart and tilting
    L = 300; ang = math.radians(-30)
    for sgn in (-1, 1):
        tilt = sgn * math.radians(14) * p
        a = ang + tilt
        cx = 350 + sgn * 30 * p; cy = 210 + 18 * p
        x1, y1 = cx + sgn * 8 * math.cos(a), cy + sgn * 8 * math.sin(a)
        x2, y2 = cx + sgn * L * math.cos(a), cy + sgn * L * math.sin(a)
        d.line([(x1 * s, y1 * s), (x2 * s, y2 * s)], fill=G + (255,), width=16 * s)
        if sgn == 1: d.ellipse([(x2 - 16) * s, (y2 - 16) * s, (x2 + 16) * s, (y2 + 16) * s], fill=G + (255,))
    im = im.resize((Wd, Hd), Image.LANCZOS)
    put(fr, im, W // 2, 230, eo(t / 0.3), 'c')
    beat_text(fr, t, b, top=720)

def b_dots(fr, t, b):
    DM = 58; gap = 22; gx = (W - (10 * DM + 9 * gap)) // 2; gy = 300
    for i in range(50):
        r, c = divmod(i, 10); x = gx + c * (DM + gap); y = gy + r * (DM + gap)
        put(fr, R.RING.resize((DM, DM), Image.LANCZOS), x, y, eo((t - c * 0.03) / 0.4))
        if b.get('lit', True) and t > 0.4 + R.LIT[i] * 0.55: put(fr, R.FILL.resize((DM, DM), Image.LANCZOS), x, y, 1)
    beat_text(fr, t, b, top=760)

def b_symbol(fr, t, b):
    p = eo(t / 0.6); put(fr, SYM_M, W // 2, 300 + (1 - p) * 30, p, 'c', scale=0.85 + 0.15 * p)
    beat_text(fr, t, b, top=640)

def b_plus8(fr, t, b):
    p = clamp(t / 0.3); sc = 1.3 - 0.3 * eo(p)
    im = text('+8', 520, G)
    put(fr, im, W // 2 - (sc - 1) * 0, 300 - (sc - 1) * im.height / 2, clamp(p * 3), 'c', scale=sc)
    fl = max(0.0, 1 - t / 0.35)
    if fl > 0: fr.alpha_composite(Image.new('RGBA', (W, H), G + (int(60 * fl),)))
    rise(fr, ltext('PONTOS', 120, INK), W // 2, 860, 0.3, t, 'c')
    put(fr, ltext('por cada Guardião de Todos os Tempos batido.', 46, MUT, FR), W // 2, 1010, eo((t - 0.7) / 0.5), 'c')

def b_lights(fr, t, b):
    g_lights(fr, t); beat_text(fr, t, b, top=700)

def b_cover(fr, t, b, n):
    put(fr, SYM_S, 84, 260, eo(t / 0.5))
    put(fr, text('A LENDA DOS GUARDIÕES', 36, G, FR, track=7), 90, 470, eo((t - 0.1) / 0.4))
    lines = COVER[n - 1]
    sz = 190
    while any(font(FB, sz).getlength(l) > MAXW for l in lines): sz -= 6
    for i, ln in enumerate(lines):
        rise(fr, R.fit(ln, sz, INK if i < len(lines) - 1 else G), 84, 540 + i * 200, 0.15 + i * 0.15, t)
    lw = int(300 * eo((t - 0.7) / 0.6))
    if lw: ImageDraw.Draw(fr).line([(84, 580 + len(lines) * 200), (84 + lw, 580 + len(lines) * 200)], fill=G + (255,), width=4)

def b_end(fr, t, b, n):
    p = eo(t / 0.6); put(fr, SYM_M, W // 2, 300 + (1 - p) * 30, p, 'c')
    y = 640
    for i, (ln, c) in enumerate(b.get('lines', [])):
        for j, w in enumerate(wrap(ln, 104)):
            rise(fr, ltext(w, 104, c), W // 2, y, 0.15 + i * 0.2, t, 'c'); y += 116
    y += 70
    put(fr, text('GUARDIÕES DA GARDUNHA', 40, G, FB, track=8), W // 2, y, eo((t - 0.7) / 0.5), 'c')
    put(fr, text('INSCRIÇÕES A 16 DE DEZEMBRO', 40, INK, FR, track=6), W // 2, y + 64, eo((t - 0.9) / 0.5), 'c')

def b_plain(fr, t, b): beat_text(fr, t, b)

KIND = {'plain': b_plain, 'villages': b_villages, 'broken': b_broken, 'dots': b_dots, 'symbol': b_symbol, 'plus8': b_plus8, 'lights': b_lights}

def P(*a):  # paragraphs: str -> ink, '*str' -> green
    return [(s[1:], G) if s.startswith('*') else (s, INK) for s in a]

REELS = {
1: [
  dict(k='cover', d=3.0),
  dict(k='plain', lines=P('Diz-se no sopé da serra', '*que a Gardunha nunca dorme.')),
  dict(k='lights', lines=P('Luzes a cruzar o céu', 'por cima do Posto de Vigia.'), size=120, cap='Uns dizem que eram OVNIs. Outros, que era o Ti Zé a voltar da taberna.'),
  dict(k='plain', lines=P('Contrabandistas', 'que nunca, mas nunca,', '*deixavam pegadas.')),
  dict(k='villages', d=4.4),
  dict(k='plain', lines=P('As cerejas sumiam', '*na véspera da apanha.'), cap='Os ladrões só deixavam os caroços.'),
  dict(k='plain', lines=P('Os vigias, lá no cume,', 'já não chegavam.', '*Até porque estavam sentados.')),
  dict(k='end', lines=P('Quem será', '*o Guardião?'), d=3.6)],
2: [
  dict(k='cover', d=3.0),
  dict(k='plain', lines=P('Os mais intrépidos', 'pegaram no bordão', '*e fizeram-se ao caminho.')),
  dict(k='plain', lines=P('Subiram a pique.', 'Desceram a correr.', '*De noite e de dia.')),
  dict(k='symbol', lines=P('Passaram a chamar-se', '*Guardiões da Gardunha.'), size=120),
  dict(k='plain', lines=P('A maior honra das aldeias.', '*E a mais perigosa.')),
  dict(k='plain', lines=P('A inveja na Beira', 'não grita.', '*Espera.'), size=160),
  dict(k='broken', lines=P('Uma jeropiga envenenada.', 'Um bordão partido em dois.', '*Cerejas com veneno.'), size=100, cap='A guardiã sobreviveu. Tinha dado as cerejas ao cão. O cão não.', d=4.6),
  dict(k='plain', lines=P('Ninguém aceitava comida', 'de outro candidato.', '*Nem uma bifana.')),
  dict(k='end', lines=P('Quem será', '*o Guardião?'), d=3.6)],
3: [
  dict(k='cover', d=3.0),
  dict(k='plain', lines=P('Para acabar com a matança,', '*juntaram-se os decanos.'), cap='No adro, com vinho que cada um trazia de casa. Por precaução.'),
  dict(k='plain', lines=P('Das histórias à lareira', 'saiu uma lista', '*de caminhos especiais.')),
  dict(k='plain', lines=P('Os que separavam', 'quem tinha pernas', '*de quem tinha só lábia.')),
  dict(k='symbol', lines=P('Cada caminho tem um guardião.', '*Quem o quiser ser, só tem de o bater.'), size=110),
  dict(k='plain', lines=P('Sem venenos.', 'Sem empurrões.', '*Sem jeropiga oferecida.')),
  dict(k='plain', lines=P('Só as pernas, o fôlego', '*e a serra como testemunha.'), cap='E a aldeia inteira a ver. Com farnel, claro. Cada um o seu.'),
  dict(k='end', lines=P('Quem será', '*o Guardião?'), d=3.6)],
4: [
  dict(k='cover', d=3.0),
  dict(k='plain', lines=P('A tradição adormeceu.', '*Os guardiões envelheceram.')),
  dict(k='plain', lines=P('As aldeias esvaziaram.', '*Os registos perderam-se.'), cap='Nos papéis que arderam. Nas memórias que se foram com os avós.'),
  dict(k='plain', lines=P('Hoje ninguém sabe', 'quem guardou cada caminho.', '*Nem em quanto tempo.')),
  dict(k='plain', lines=P('E a serra voltou', '*a precisar de guarda.')),
  dict(k='lights', lines=P('Os perigos já não vêm', 'só da raia nem do céu.', '*Ninguém sabe de onde vêm.')),
  dict(k='plain', lines=P('A Gardunha', '*não pode ficar sem guarda.')),
  dict(k='end', lines=P('Quem será', '*o Guardião?'), d=3.6)],
5: [
  dict(k='cover', d=3.0),
  dict(k='dots', lines=P('50 caminhos.', '*Nenhum tem dono.'), lit=False, cap='Estrada, estradão, calçada romana e trilho.'),
  dict(k='plain', lines=P('Quem marcar o primeiro tempo', '*torna-se o primeiro Guardião.')),
  dict(k='plain', lines=P('Quem o bater,', '*rouba-lhe o bordão.'), size=150),
  dict(k='symbol', lines=P('Talvez um só', '*guarde a serra inteira.')),
  dict(k='plain', lines=P('Talvez sejam muitos,', '*cada um no seu caminho.')),
  dict(k='plain', lines=P('Na Noite dos Guardiões,', '*a serra fica a saber.')),
  dict(k='end', lines=P('Pega no teu bordão.', '*Quem será o Guardião?'), d=3.8)],
}

def dur(b):
    if 'd' in b: return b['d']
    words = sum(len(s.split()) for s, _ in b.get('lines', [])) + len(b.get('cap', '').split())
    return max(2.6, min(4.6, 1.5 + words * 0.24))

def frame(n, bi, t, gt):
    b = REELS[n][bi]
    fr = background(gt)
    if b['k'] == 'cover': b_cover(fr, t, b, n)
    elif b['k'] == 'end': b_end(fr, t, b, n)
    else:
        KIND[b['k']](fr, t, b)
        put(fr, SYM_XS, 84, 200, 1)
        put(fr, text('A LENDA · %s' % CHAPS[n - 1].upper(), 30, G, FR, track=6), 166, 220, 1)
    return finish(fr, gt).convert('RGB')

def starts(n):
    ds = [dur(b) for b in REELS[n]]; return [sum(ds[:i]) for i in range(len(ds))], ds

if __name__ == '__main__':
    out = os.path.dirname(os.path.abspath(__file__))
    if sys.argv[1] == 'preview':
        for arg in sys.argv[2:]:
            n, bi, t = arg.split(':'); n, bi, t = int(n), int(bi), float(t)
            st, ds = starts(n)
            frame(n, bi, t, st[bi] + t).save(os.path.join(out, 'L%d_%d.png' % (n, bi)))
    elif sys.argv[1] == 'list':
        for n in REELS:
            st, ds = starts(n); print(n, len(ds), round(sum(ds), 1))
    else:
        n, bi = int(sys.argv[2]), int(sys.argv[3]); st, ds = starts(n)
        nf = round(ds[bi] * FPS); tmp = os.path.join(out, 'l%d_%02d.tmp.mp4' % (n, bi))
        ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H),
                               '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast',
                               '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp], stdin=subprocess.PIPE)
        for f in range(nf):
            ff.stdin.write(frame(n, bi, f / FPS, st[bi] + f / FPS).tobytes())
        ff.stdin.close()
        if ff.wait() == 0: os.replace(tmp, os.path.join(out, 'l%d_%02d.mp4' % (n, bi)))
        else: sys.exit(1)
