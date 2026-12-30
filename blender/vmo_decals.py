"""Décors de carrosserie du véhicule de maintien de l'ordre (Iveco Daily, livrée gendarmerie mobile),
dessinés d'après photos : bandes jaunes, bandeau GENDARMERIE, grenade, plaque d'unité, vitres teintées.
Les images sont transparentes sauf les marquages ; elles sont posées sur la carrosserie bleue par lib.build_truck.
Usage : python3 vmo_decals.py <dossier>   (appelé automatiquement par lib.build_truck si besoin)"""
import sys, os, math
from PIL import Image, ImageDraw, ImageFont

PX = 400                                   # pixels par mètre
YEL, YEL2 = (255, 216, 0, 255), (205, 160, 0, 255)
BLUE, BLUED = (15, 79, 208, 255), (12, 46, 130, 255)
WHITE, GLASS = (246, 247, 250, 255), (14, 24, 40, 255)
TINT = (10, 40, 120, 255)                  # vitres arrière teintées bleu
SEAM = (12, 34, 82, 255)
FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')
def font(sz, bold=True):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
              '/usr/share/fonts/truetype/freefont/FreeSansBold.ttf'):
        if os.path.exists(f): return ImageFont.truetype(f, sz)
    return ImageFont.load_default()

def grenade(h):
    """Grenade à flamme de la gendarmerie, jaune, hauteur h px (image carrée h x h)."""
    S = 4; W = h * S; im = Image.new('RGBA', (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx = W / 2; r = W * 0.17; by = W - r - W * 0.02            # bombe
    tongues = []
    n = 7
    for i in range(n):
        t = (i - (n - 1) / 2) / ((n - 1) / 2)                    # -1 .. 1
        ang = t * 0.62; L = W * (0.62 - 0.12 * abs(t) ** 1.6); wd = W * 0.085
        bx0, by0 = cx + t * W * 0.06, by - r * 0.85
        pts = []
        for k in range(21):                                     # flamme : goutte effilée, pointe recourbée vers l'extérieur
            u = k / 20; s = math.sin(math.pi * u) ** 0.8 * wd * (1 - u * 0.55)
            a = ang * (0.6 + 0.6 * u)
            px, py = bx0 + math.sin(a) * L * u, by0 - math.cos(a) * L * u
            pts.append((px - math.cos(a) * s, py - math.sin(a) * s))
        for k in range(20, -1, -1):
            u = k / 20; s = math.sin(math.pi * u) ** 0.8 * wd * (1 - u * 0.55)
            a = ang * (0.6 + 0.6 * u)
            px, py = bx0 + math.sin(a) * L * u, by0 - math.cos(a) * L * u
            pts.append((px + math.cos(a) * s, py + math.sin(a) * s))
        tongues.append(pts)
    for pts in tongues: d.polygon(pts, fill=YEL)
    for pts in tongues: d.line(pts + [pts[0]], fill=YEL2, width=int(W * 0.008))
    d.rectangle((cx - r * 0.42, by - r * 1.05, cx + r * 0.42, by - r * 0.75), fill=YEL, outline=YEL2, width=int(W * 0.008))
    d.ellipse((cx - r, by - r, cx + r, by + r), fill=YEL, outline=YEL2, width=int(W * 0.01))
    d.arc((cx - r * 0.7, by - r * 0.7, cx + r * 0.7, by + r * 0.7), 200, 290, fill=(255, 245, 160, 255), width=int(W * 0.012))
    return im.resize((h, h), Image.LANCZOS)

def plate(lab, w):
    """Plaque d'unité : carré blanc à triangle bleu, numéro de groupe."""
    S = 3; W = w * S; im = Image.new('RGBA', (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W - 1, W - 1), fill=WHITE, outline=YEL, width=int(W * 0.04))
    d.polygon([(W * .04, W * .2), (W * .04, W * .96), (W * .8, W * .96)], fill=BLUED)
    d.text((W * .68, W * .3), lab, font=font(int(W * .42)), fill=BLUED, anchor='mm')
    d.text((W * .3, W * .78), '11/1', font=font(int(W * .17)), fill=WHITE, anchor='mm')
    return im.resize((w, w), Image.LANCZOS)

def band(d, x0, x1, ytop, scale=1.0):
    """Double bande jaune (épaisse + fine) de x0 à x1, sous ytop (px)."""
    d.rectangle((x0, ytop, x1, ytop + 0.075 * PX * scale), fill=YEL)
    d.rectangle((x0, ytop + 0.105 * PX * scale, x1, ytop + 0.13 * PX * scale), fill=YEL)

def label_box(im, cx, cy, h, tagline=False):
    d = ImageDraw.Draw(im); f = font(int(h * 0.62)); tw = d.textlength('GENDARMERIE', font=f)
    w = tw + h * 0.6
    d.rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2 + (h * .45 if tagline else 0)), fill=BLUED)
    d.text((cx, cy), 'GENDARMERIE', font=f, fill=WHITE, anchor='mm')
    if tagline:
        d.text((cx, cy + h * .62), 'NOTRE ENGAGEMENT, VOTRE SÉCURITÉ', font=font(int(h * .2), False), fill=WHITE, anchor='mm')
    return w

def rear(lab, Wd, z0, z1):
    """Face arrière (portes), largeur Wd m, de z0 à z1 m."""
    w, h = int(Wd * PX), int((z1 - z0) * PX); im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    Z = lambda z: (z1 - z) * PX
    # bandeau du haut
    band(d, 0, w, Z(2.5)); label_box(im, w / 2, Z(2.5) + 0.04 * PX, 0.13 * PX)
    # grand cadre jaune arrondi sur les portes
    m = 0.1 * PX
    d.rounded_rectangle((m, Z(2.2), w - m, Z(0.78)), radius=0.14 * PX, outline=YEL, width=int(0.045 * PX))
    # joint des portes, poignée
    d.rectangle((w / 2 - 2, Z(2.47), w / 2 + 2, h), fill=SEAM)
    d.rounded_rectangle((w / 2 - 0.2 * PX, Z(1.32), w / 2 - 0.06 * PX, Z(1.25)), radius=6, fill=(18, 20, 26, 255))
    # grenade sur la porte gauche, plaque d'unité en haut à gauche
    g = grenade(int(0.62 * PX)); im.alpha_composite(g, (int(w * 0.25 - g.width / 2), int(Z(1.78) - g.height / 2)))
    p = plate(lab, int(0.36 * PX)); im.alpha_composite(p, (int(0.14 * PX), int(Z(2.36))))
    return im

def side(lab, front_right, L, z0, z1):
    """Flanc (de y=0 à y=L m, arrière -> avant), vu de l'extérieur : avant à droite si front_right."""
    w, h = int(L * PX), int((z1 - z0) * PX); im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    X = lambda y: (y if front_right else L - y) * PX
    Z = lambda z: (z1 - z) * PX
    xs = lambda a, b: (min(X(a), X(b)), max(X(a), X(b)))
    # vitres teintées de la partie arrière, grenade sur la seconde
    for (a, b) in ((0.35, 1.85), (1.95, 3.3)):
        x0, x1 = xs(a, b); d.rounded_rectangle((x0, Z(2.2), x1, Z(1.45)), radius=0.08 * PX, fill=TINT, outline=SEAM, width=3)
    g = grenade(int(0.62 * PX)); gx = X(2.62); im.alpha_composite(g, (int(gx - g.width / 2), int(Z(1.83) - g.height / 2)))
    # porte coulissante : joints et rail de poignée
    for y in (2.0, 3.45):
        d.rectangle((X(y) - 2, Z(2.26), X(y) + 2, Z(0.6)), fill=SEAM)
    x0, x1 = xs(2.45, 3.3); d.rounded_rectangle((x0, Z(1.36), x1, Z(1.31)), radius=5, fill=(165, 172, 182, 255))
    # cabine : vitre de portière, joint, poignée, autocollant angles morts
    pts = [(X(3.75), Z(1.52)), (X(4.75), Z(1.52)), (X(4.75), Z(2.0)), (X(4.35), Z(2.28)), (X(3.75), Z(2.28))]
    d.polygon(pts, fill=GLASS, outline=(40, 46, 56, 255))
    d.rectangle((X(3.7) - 2, Z(2.3), X(3.7) + 2, Z(0.6)), fill=SEAM)
    x0, x1 = xs(3.82, 3.98); d.rounded_rectangle((x0, Z(1.4), x1, Z(1.35)), radius=4, fill=(18, 20, 26, 255))
    sx = X(4.55); d.rectangle((sx - 0.05 * PX, Z(1.32), sx + 0.05 * PX, Z(1.12)), fill=(245, 200, 20, 255), outline=(20, 20, 20, 255), width=2)
    d.rectangle((sx - 0.035 * PX, Z(1.18), sx + 0.035 * PX, Z(1.14)), fill=(210, 30, 30, 255))
    # double bande basse : droite le long de la caisse, remonte vers l'avant (sous la vitre de portière)
    def swoop(zc, th):
        top, bot = [], []
        for k in range(61):
            y = L * k / 60; u = min(1, max(0, (y - 3.4) / 1.25)); zz = zc + 0.36 * (u * u * (3 - 2 * u))
            top.append((X(y), Z(zz + th / 2))); bot.append((X(y), Z(zz - th / 2)))
        d.polygon(top + bot[::-1], fill=YEL)
    swoop(1.0, 0.075); swoop(0.9, 0.028)
    # double bande haute et bandeau GENDARMERIE
    band(d, 0, w, Z(2.5))
    label_box(im, X(2.15), Z(2.5) + 0.05 * PX, 0.16 * PX, tagline=True)
    return im

def hood():
    """Capot : grenade (vue de dessus/avant) et liseré jaune."""
    w, h = int(1.6 * PX), int(0.7 * PX); im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    g = grenade(int(0.42 * PX)).rotate(180)   # flamme vers le pare-brise; im.alpha_composite(g, (int(w / 2 - g.width / 2), int(h / 2 - g.height / 2)))
    return im

def build(out, Wd=2.2, L=4.85, z0=0.55, z1=2.62):
    os.makedirs(out, exist_ok=True)
    for lab in ('B1', 'B2'):
        rear(lab, Wd - 0.08, z0, z1).save(os.path.join(out, 'rear_%s.png' % lab))
        side(lab, True, L, z0, z1).save(os.path.join(out, 'sideR_%s.png' % lab))
        side(lab, False, L, z0, z1).save(os.path.join(out, 'sideL_%s.png' % lab))
    hood().save(os.path.join(out, 'hood.png'))

if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else 'vmo')
