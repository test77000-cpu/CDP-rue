"""Minibus B1 et B2 vus de l'arrière (niveaux 1 à 6), garés derrière chaque groupe, avec leur ombre.
Usage : python vmo_render.py -- out=<dossier> samples=48   puis   python3 pack_vmo.py <dossier> ../src/assets"""
import sys, os, json, bpy
sys.path.insert(0, os.path.dirname(__file__))
import lib
args = dict(a.split('=') for a in sys.argv[sys.argv.index('--') + 1:]) if '--' in sys.argv else {}
out, samples = args.get('out', '../render_vmo'), int(args.get('samples', 48))
os.makedirs(out, exist_ok=True)
VANS, Y0 = [(-6.2, 'B1'), (6.2, 'B2')], -1.2     # x du groupe, arrière du minibus (y du monde)
EXT = 760                                        # le cadre est prolongé vers le bas : minibus près de la caméra
sc = lib.reset(); sc.cycles.samples = samples; lib.vehicle_look(sc)
sc.render.film_transparent = True
sc.render.resolution_y = lib.IH + EXT
sc.camera.data.shift_y = -EXT / 2 / lib.IW
catcher = lib.obj('plane', (40, 40, 1), (0, 4, 0), lib.mat('sol', '#808080', 0.9)); catcher.is_shadow_catcher = True
cols, meta = {}, {}
for (cx, lab) in VANS:
    C = bpy.data.collections.new('vmo' + lab); sc.collection.children.link(C)
    lib.build_truck(cx, Y0, C, lab); cols[lab] = C
H = lib.IH + EXT
for (cx, lab) in VANS:
    for l2, C in cols.items(): C.hide_render = (l2 != lab)
    pts = [lib.project((cx + dx, Y0 + dy, z)) for dx in (-3.6, 2.6) for dy in (-0.6, 7.6) for z in (0, 3.8)]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts); y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    sc.render.use_border = True; sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_max_x = max(0, x0 / lib.IW), min(1, x1 / lib.IW)
    sc.render.border_min_y, sc.render.border_max_y = max(0, 1 - y1 / H), min(1, 1 - y0 / H)
    sc.render.filepath = out + '/van_%s.png' % lab
    bpy.ops.render.render(write_still=True)
    sx, sy, s = lib.project((cx, Y0, 0))
    bx = round(max(0, x0)); by = round(max(0, y0))      # origine du rendu recadré dans l'image complète
    meta[lab] = {'ax': sx - sc.render.border_min_x * lib.IW, 'ay': sy - (1 - sc.render.border_max_y) * H, 's': s}
json.dump(meta, open(out + '/van.json', 'w'))
print('OK', meta)
