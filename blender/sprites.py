"""Personnages du jeu : gendarmes mobiles, chefs de groupe, tireurs, manifestants.
Rendu en sprites depuis la caméra du jeu, avec ombre portée (shadow catcher)."""
import sys, os, math, json, bpy
sys.path.insert(0, os.path.dirname(__file__))
import lib

GM = dict(skin='#e8c09a', top='#1c2a4a', pants='#1c2a4a', shoes='#0d0d0d', armor='#141c30', gloves='#111111',
          helmet='#18243e', kneepads=True, back_text='GENDARMERIE', tw=0.5)
CHEF = dict(GM, helmet_band='#f2f2f2')
TIREUR = dict(GM, helmet_band='#e0b31a')
PI = dict(GM, helmet_band='#2f6fd0')     # renforts d'interpellation : sans bouclier, bande bleue au casque

PROTESTERS = [
    dict(skin='#f1c9a5', hair='#5b3a1e', top='#b8322a', pants='#2c3e66', hairstyle='short'),
    dict(skin='#8d5a3b', hair='#121212', top='#2f6fb0', pants='#c9b48a', hairstyle='short'),
    dict(skin='#e0ac7f', hair='#b8862f', top='#7a7f86', pants='#2c3e66', vest=1, hairstyle='long'),
    dict(skin='#c68a5c', hair='#2a1d14', top='#34495e', pants='#1f2a44', vest=1, hairstyle='beanie', cap='#8e2c2c'),
    dict(skin='#f1c9a5', hair='#888888', top='#ececec', pants='#3b3b3b', hairstyle='cap', cap='#1f3b73'),
    dict(skin='#5c3a24', hair='#121212', top='#3e6b3a', pants='#2b2b2b', hairstyle='beanie', cap='#e0a030', scarf='#c0392b'),
    dict(skin='#e0ac7f', top='#141414', pants='#141414', shoes='#0a0a0a', hairstyle='hood', gloves='#0a0a0a', bloc=1),
    dict(skin='#c68a5c', top='#1b1b1b', pants='#202020', shoes='#0a0a0a', hairstyle='hood', gloves='#0a0a0a', bloc=1, backpack='#2a2a2a'),
    dict(skin='#f1c9a5', hair='#a33a1c', top='#6b3fa0', pants='#2b2b38', hairstyle='long', sign=1),
    dict(skin='#8d5a3b', hair='#2a1d14', top='#e07b26', pants='#3a4a6b', hairstyle='short', sign=1),
    dict(skin='#e0ac7f', hair='#5b3a1e', top='#4a5560', pants='#2c3e66', vest=1, hairstyle='short', flag=1),
    dict(skin='#f1c9a5', hair='#2a1d14', top='#2b9ea0', pants='#1f2a44', hairstyle='long', backpack='#c0392b'),
]

def build(spec, role=None):
    P = lib.build_person(spec)
    if role == 'gm': lib.add_shield(P); lib.add_baton(P)
    if role == 'tireur': lib.add_launcher(P)
    if role == 'pi': lib.add_baton(P)
    if spec.get('sign'): lib.add_sign(P)
    if spec.get('flag'): lib.add_flag(P)
    if role is None:   # tout manifestant peut ramasser et lancer une pierre
        P['rock'] = lib.obj('rbox', (0.16, 0.12, 0.1), (0, 0.05, -0.68), lib.mat('pave', '#8d8d8d', 0.9), parent=P['armR'])
    return P

def rest(P):
    for k in ('hips', 'torso', 'legL', 'legR', 'armL', 'armR', 'head'):
        P[k].rotation_euler = (0, 0, 0)
    P['hips'].location = (0, 0, 0)

def pose(P, spec, kind, k, role=None, n=4):
    """kind : walk, chant, flee, cough, throw, idle, push, radio, order, fire."""
    rest(P)
    if 'rock' in P: P['rock'].hide_render = not (kind == 'throw' and k == 0)
    face = math.pi if role is None else 0.0          # les manifestants regardent la caméra
    # manifestants : walk (vers la caméra), walkU (de dos), walkR / walkL (de profil), flee (fuite de dos), fleeL (fuite de profil)
    P['root'].rotation_euler = (0, 0, {'flee': 0.0, 'walkU': 0.0, 'walkR': -math.pi / 2, 'walkL': math.pi / 2,
                                       'fleeL': math.pi / 2}.get(kind, face))
    ph = k * 2 * math.pi / max(4, n)
    if kind in ('walk', 'flee', 'walkU', 'walkR', 'walkL', 'fleeL'):
        a = 0.5 if kind in ('flee', 'fleeL') else 0.38
        P['legL'].rotation_euler.x = a * math.sin(ph); P['legR'].rotation_euler.x = -a * math.sin(ph)
        P['armL'].rotation_euler.x = -a * 0.9 * math.sin(ph); P['armR'].rotation_euler.x = a * 0.9 * math.sin(ph)
        P['hips'].location.z = 0.03 * abs(math.cos(ph))
        if kind in ('flee', 'fleeL'): P['torso'].rotation_euler.x = -0.18
    if kind == 'chant':
        up, low = (2.75, 0.25) if k == 0 else (2.35, 2.7)
        P['armR'].rotation_euler = (up, 0, 0.15); P['armL'].rotation_euler = (low, 0, -0.15)
        P['head'].rotation_euler.x = -0.15
    if kind == 'cough':
        P['torso'].rotation_euler.x = -0.45; P['head'].rotation_euler.x = -0.3
        P['armL'].rotation_euler = (2.0, 0, 0.5); P['armR'].rotation_euler = (2.0, 0, -0.5)
        P['legL'].rotation_euler.x = 0.2; P['legR'].rotation_euler.x = -0.1
    if kind == 'throw':
        if k == 0: P['armR'].rotation_euler = (-2.4, 0, 0.2); P['torso'].rotation_euler = (0.15, 0, -0.3); P['legL'].rotation_euler.x = 0.4
        else: P['armR'].rotation_euler = (1.9, 0, 0); P['torso'].rotation_euler = (-0.2, 0, 0.25); P['legR'].rotation_euler.x = -0.4
    # accessoires tenus à deux mains
    if spec.get('sign') and kind != 'cough':
        P['armL'].rotation_euler = (2.1, 0, -0.35); P['armR'].rotation_euler = (2.1, 0, 0.35)
        P['sign'].location.z = 0.95 + (0.06 if (kind == 'chant' and k == 1) else 0)
    if spec.get('flag') and kind != 'cough':
        P['armR'].rotation_euler = (2.6, 0, 0.1)
        for i, o in enumerate(P['flagparts']):
            o.location.x = 0.08 * math.sin(ph + i * 0.9)
            o.rotation_euler.z = 0.25 * math.sin(ph + i * 0.9)
    # forces de l'ordre
    if role == 'gm':
        P['armL'].rotation_euler = (1.15, 0, -0.05); P['armR'].rotation_euler = (0.3, 0, 0)
        if kind == 'push':
            P['torso'].rotation_euler.x = -0.32; P['legL'].rotation_euler.x = 0.55; P['legR'].rotation_euler.x = -0.35
            P['shield'].location.y = 0.5
        else:
            P['shield'].location.y = 0.36
        if kind == 'walk':
            P['legL'].rotation_euler.x = 0.35 * math.sin(ph); P['legR'].rotation_euler.x = -0.35 * math.sin(ph)
    if role == 'chef':
        if kind == 'order': P['armR'].rotation_euler = (1.65, 0, 0.1); P['armL'].rotation_euler = (2.4, 0, -0.5)
        else: P['armL'].rotation_euler = (2.4, 0, -0.6); P['armR'].rotation_euler = (0.2, 0, 0)
    if role == 'tireur':
        P['armL'].rotation_euler = (1.5, 0, -0.45); P['armR'].rotation_euler = (1.0, 0, 0.35)
        P['launcher'].rotation_euler = (math.radians(48 if kind == 'fire' else 32), 0, 0)
        if kind == 'fire': P['torso'].rotation_euler.x = 0.12
    # renforts PI : course vers la droite (run), vers la gauche (runL), en s'éloignant de la caméra (runU),
    # vers la caméra (runD) ; saisie (grab, grabL) ; conduite d'un interpellé (lead) ; attente (idle : vers la gauche,
    # idleR : vers la droite, idleU : face à la foule)
    if role == 'pi':
        if kind in ('run', 'runL', 'lead', 'runU', 'runD'):
            a = 0.38 if kind == 'lead' else 0.75
            P['legL'].rotation_euler.x = a * math.sin(ph); P['legR'].rotation_euler.x = -a * math.sin(ph)
            P['armL'].rotation_euler.x = -a * 0.9 * math.sin(ph); P['armR'].rotation_euler.x = a * 0.9 * math.sin(ph)
            P['hips'].location.z = (0.05 if kind != 'lead' else 0.03) * abs(math.cos(ph))
            if kind != 'lead': P['torso'].rotation_euler.x = -0.22
            else: P['armL'].rotation_euler = (1.0, 0, 0.35)
        if kind in ('grab', 'grabL'):
            P['armL'].rotation_euler = (1.45, 0, 0.15); P['armR'].rotation_euler = (1.3, 0, -0.1)
            P['torso'].rotation_euler.x = -0.18; P['legL'].rotation_euler.x = 0.45; P['legR'].rotation_euler.x = -0.3
        P['root'].rotation_euler.z = {'run': -math.pi / 2, 'grab': -math.pi / 2, 'idleR': -math.pi / 2,
                                      'runU': 0.0, 'idleU': 0.0, 'runD': math.pi}.get(kind, math.pi / 2)
    # interpellé emmené : marche vers la gauche, mains dans le dos
    if kind == 'led':
        a = 0.36
        P['legL'].rotation_euler.x = a * math.sin(ph); P['legR'].rotation_euler.x = -a * math.sin(ph)
        P['armL'].rotation_euler = (-0.45, 0, -0.2); P['armR'].rotation_euler = (-0.45, 0, 0.2)
        P['torso'].rotation_euler.x = -0.12; P['head'].rotation_euler.x = 0.25
        P['root'].rotation_euler.z = math.pi / 2

# ---------- aperçu dans le décor ----------
FORMATION = []
for g, gx in (('L', -6.2), ('R', 6.2)):
    for row, y in ((0, 7.2), (1, 8.4)):
        for c in (-2.9, 0, 2.9): FORMATION.append(('gm', gx + c, y))
    FORMATION.append(('chef', gx, 5.3)); FORMATION.append(('tireur', gx + 1.2, 4.7))

def place_preview(sc):
    import random
    r = random.Random(4)
    for role, x, y in FORMATION:
        spec = {'gm': GM, 'chef': CHEF, 'tireur': TIREUR}[role]
        P = build(spec, role); pose(P, spec, 'idle', 0, role); P['root'].location = (x, y, 0)
    for i in range(70):
        spec = PROTESTERS[i % len(PROTESTERS)]
        P = build(spec); pose(P, spec, r.choice(['walk', 'chant']), r.randrange(2))
        P['root'].location = (r.uniform(-9, 9), 10.9 + (i // 12) * 1.3 + r.uniform(0, 0.6) + (25 if i > 55 else 0), 0)

# ---------- rendu des sprites ----------
SCALE = 1.5      # sprites rendus 2x plus fins que l'image de fond
REF = {'p': 15.0, 'g': 7.5}

def render_sprites(out, samples=24, only=None, kinds=None):
    sc = lib.reset()
    sc.cycles.samples = samples
    sc.render.film_transparent = True
    sc.render.resolution_percentage = int(SCALE * 100)
    sc.render.use_border = True; sc.render.use_crop_to_border = True
    sc.render.use_persistent_data = True
    catcher = lib.obj('plane', (30, 30, 1), (0, 12, 0), lib.mat('sol', '#808080', 0.9))
    catcher.is_shadow_catcher = True
    os.makedirs(out, exist_ok=True)
    mp = os.path.join(out, 'meta.json')
    meta = json.load(open(mp)) if os.path.exists(mp) else {}
    jobs = []
    jobs.append(('gm', GM, 'gm', [('idle', 1), ('push', 1), ('walk', 8)]))
    jobs.append(('chef', CHEF, 'chef', [('idle', 1), ('order', 1), ('walk', 8)]))
    jobs.append(('tireur', TIREUR, 'tireur', [('idle', 1), ('fire', 1), ('walk', 8)]))
    jobs.append(('pi', PI, 'pi', [('idle', 1), ('run', 8), ('runL', 8), ('grab', 1), ('lead', 8),
                                  ('idleR', 1), ('idleU', 1), ('grabL', 1), ('runU', 8), ('runD', 8)]))
    for i, spec in enumerate(PROTESTERS):
        acts = [('walk', 8), ('chant', 2), ('flee', 8), ('cough', 1)]
        if not (spec.get('sign') or spec.get('flag')): acts.append(('throw', 2))
        if spec.get('bloc'): acts.append(('led', 8))
        acts.append(('walkU', 8))
        if not (spec.get('sign') or spec.get('flag')): acts += [('walkR', 8), ('walkL', 8), ('fleeL', 8)]
        jobs.append(('p%d' % i, spec, None, acts))
    for name, spec, role, acts in jobs:
        if only and name not in only: continue
        # repartir d'une scène propre pour chaque personnage
        for o in list(bpy.data.objects):
            if o.name.startswith(('cam', 'soleil', 'plane')): continue
            bpy.data.objects.remove(o, do_unlink=True)
        P = build(spec, role)
        cat = 'g' if role else 'p'
        Y = REF[cat]
        P['root'].location = (0, Y, 0)
        # fenêtre de rendu fixe par catégorie (ombre comprise), alignée sur les pieds
        x0, y0, _ = lib.project((-1.5, Y - 1.2, 0)); x1, _, _ = lib.project((1.5, Y - 1.2, 0))
        _, ytop, _ = lib.project((0, Y + 2.6, 2.9))
        _, ybot, _ = lib.project((0, Y - 1.0, 0))
        ax, ay, s_ref = lib.project((0, Y, 0))
        bx0, bx1 = max(0, math.floor(ax - (x1 - x0) * 0.5)), min(lib.IW, math.ceil(ax + (x1 - x0) * 0.45))
        by0, by1 = max(0, math.floor(ytop)), min(lib.IH, math.ceil(ybot))
        sc.render.border_min_x, sc.render.border_max_x = bx0 / lib.IW, bx1 / lib.IW
        sc.render.border_min_y, sc.render.border_max_y = 1 - by1 / lib.IH, 1 - by0 / lib.IH
        for kind, n in acts:
            if kinds and kind not in kinds: continue
            for k in range(n):
                pose(P, spec, kind, k, role, n)
                fn = '%s_%s%d.png' % (name, kind, k)
                sc.render.filepath = os.path.join(out, fn)
                bpy.ops.render.render(write_still=True)
                m = {'file': fn, 'ax': (ax - bx0) * SCALE, 'ay': (ay - by0) * SCALE, 'sref': s_ref * SCALE}
                if spec.get('sign') and kind != 'walkU':   # pancarte vue de dos : pas de slogan
                    bpy.context.view_layer.update()
                    corners = []
                    for c in ((0.45, 0.85), (-0.45, 0.85), (0.45, 0.35)):
                        w = P['sign'].matrix_world @ lib.Vector((c[0], 0.045, c[1]))
                        sx, sy, _ = lib.project(w)
                        corners.append([(sx - bx0) * SCALE, (sy - by0) * SCALE])
                    m['board'] = corners
                meta['%s_%s%d' % (name, kind, k)] = m
                print('sprite', fn, flush=True)
        json.dump(meta, open(mp, 'w'), indent=0)
    json.dump(meta, open(os.path.join(out, 'meta.json'), 'w'), indent=0)

if __name__ == '__main__':
    a = dict(x.split('=') for x in sys.argv[sys.argv.index('--') + 1:]) if '--' in sys.argv else {}
    render_sprites(a.get('out', 'sprites_out'), int(a.get('samples', 24)), a.get('only', '').split(',') if a.get('only') else None,
                   a.get('kinds', '').split(',') if a.get('kinds') else None)
