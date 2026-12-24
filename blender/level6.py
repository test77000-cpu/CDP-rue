"""Niveau 6 (repli ordonné) : décor sans les camions garés et camions tournés vers le bas de l'écran.
Usage : python level6.py -- out=<dossier> samples=64
Produit bg_notr.png (bande du bas du décor, sans camions) et truck6_B1.png / truck6_B2.png (camions seuls,
avec leur ombre portée), puis pack_level6.py les assemble dans assets/."""
import sys, os, math, json, bpy
sys.path.insert(0, os.path.dirname(__file__))
import lib
args = dict(a.split('=') for a in sys.argv[sys.argv.index('--') + 1:]) if '--' in sys.argv else {}
out, samples = args.get('out', '../render6'), int(args.get('samples', 64))
os.makedirs(out, exist_ok=True)
# camions du niveau 6 : au milieu de l'avenue, avant vers la caméra, arrière (portes) vers la foule
X6, REAR6, LEN6 = 4.6, 7.0, 6.4      # écartés : entre les colonnes de gendarmes (3,3 m et 6,2 m)
DOOR6 = (1.6, 2.8)                     # porte latérale (y du monde), juste derrière la cabine, côté intérieur
TRUCKS6 = [(-X6, 'B1'), (X6, 'B2')]
BAND = 400                                   # hauteur (px) de la bande du bas à refaire sans camions
what = args.get('what', 'all')
if what in ('all', 'bg'):
    sc = lib.reset(); sc.cycles.samples = samples
    lib.build_city()
    sc.render.film_transparent = False
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.use_border = True; sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_max_x = 0, 1
    sc.render.border_min_y, sc.render.border_max_y = 0, BAND / lib.IH
    sc.render.filepath = out + '/bg_notr.png'
    bpy.ops.render.render(write_still=True)
if what in ('all', 'trucks'):
    meta = {}
    sc = lib.reset(); sc.cycles.samples = samples
    sc.render.film_transparent = True
    catcher = lib.obj('plane', (40, 40, 1), (0, 8, 0), lib.mat('sol', '#808080', 0.9))
    catcher.is_shadow_catcher = True
    roots = {}
    for (cx, lab) in TRUCKS6:
        C = bpy.data.collections.new('camion' + lab); sc.collection.children.link(C)
        root = lib.build_truck(cx, REAR6, C, lab)
        root.rotation_euler = (0, 0, math.pi)          # avant vers -Y (vers la caméra)
        for o in C.all_objects:                        # numéro de toit : remis à l'endroit pour la caméra
            if o.type == 'FONT' and o.data.body == lab: o.rotation_euler.z += math.pi
        # porte latérale coulissante sur la face intérieure (tournée vers l'autre camion) : joints, poignée, marchepied
        xi = cx - math.copysign(1.125, cx); so = -math.copysign(1, cx)
        seam = lib.mat('jointporte', '#0b1d45', 0.5); grey = lib.mat('poignee', '#c9ced6', 0.3, 0.8)
        y0, y1 = DOOR6; yc, w = (y0 + y1) / 2, y1 - y0
        for (sx, sy, sz, px, py, pz) in ((0.03, 0.04, 1.75, xi, y0, 1.48), (0.03, 0.04, 1.75, xi, y1, 1.48),
                                         (0.03, w, 0.04, xi, yc, 2.36), (0.03, w, 0.04, xi, yc, 0.6)):
            lib.obj('cube', (sx, sy, sz), (px + so * 0.012, py, pz), seam, coll=C)
        lib.obj('cube', (0.05, 0.28, 0.06), (xi + so * 0.03, y1 - 0.18, 1.35), grey, coll=C)
        lib.obj('cube', (0.3, w * 0.9, 0.06), (xi + so * 0.15, yc, 0.38), lib.mat('marche', '#2a2d33', 0.6), coll=C)
        roots[lab] = C
    for (cx, lab) in TRUCKS6:
        for l2, C in roots.items(): C.hide_render = (l2 != lab)
        sc.render.filepath = out + '/truck6_%s.png' % lab
        bpy.ops.render.render(write_still=True)
        yc = REAR6 - LEN6 / 2
        sx, sy, s = lib.project((cx, yc, 0))
        meta[lab] = {'X': cx, 'Y': yc, 'ax': sx, 'ay': sy, 's': s}
    json.dump(meta, open(out + '/truck6.json', 'w'))
print('OK')
