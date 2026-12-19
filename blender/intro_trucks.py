"""Scène d'introduction : la rue vue de côté depuis le trottoir, et un fourgon de gendarmerie mobile
(caisse et roue rendues séparément pour être animées dans le navigateur).
Usage : python intro_trucks.py -- out=<dossier> pct=100 samples=48"""
import sys, os, math, json, bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0, os.path.dirname(__file__))
import lib

args = dict(a.split('=') for a in sys.argv[sys.argv.index('--') + 1:]) if '--' in sys.argv else {}
out, pct, samples = args.get('out', 'intro'), int(args.get('pct', 100)), int(args.get('samples', 48))
os.makedirs(out, exist_ok=True)
W, H = 2400, 1100
YC, LANE = 9.0, -5.5               # centre du fourgon à l'arrêt, voie du fond
CAM = (14.0, YC, 1.65)

sc = lib.reset()
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, pct
sc.cycles.samples = samples
cam = sc.camera
cam.location = CAM
cam.rotation_euler = (math.radians(90 + 3.5), 0, math.radians(90))   # regarde vers -X, légèrement vers le haut
cam.data.lens = 40
# soleil venant du côté de la caméra : flanc du fourgon éclairé
sun = bpy.data.objects['soleil']; sun.rotation_euler = (math.radians(48), 0, math.radians(62))

city = lib.build_city()
# on retire du champ tout ce qui est sur le trottoir de la caméra (arbres, potelets, réverbères, façades)
for o in city.all_objects:
    if o.matrix_world.translation.x > 9 and o.dimensions.y < 60: o.visible_camera = False

TC = bpy.data.collections.new('camion'); sc.collection.children.link(TC)
L = 5.6
root = lib.build_truck(LANE, YC + L / 2, TC, 'B1')
root.rotation_euler.z = math.pi           # avant vers -Y : il roule vers la gauche de l'image
# détails pour le plan rapproché (côté visible = x local négatif)
Wd, xs = 2.25, -2.25 / 2
dk = lib.mat('noirmat', '#121315', 0.7); gl = lib.mat('vitrecab', '#0f1620', 0.04, 0.0, 1.0, coat=0.6)
chrome = lib.mat('chrome', '#b9bec6', 0.25, 0.9); amber = lib.mat('orange', '#ff9a1f', 0.3, emit=('#ff9a1f', 1.5))
headl = lib.mat('phare', '#f4f6ff', 0.1, emit=('#f4f6ff', 4.0)); seam = lib.mat('joint2', '#123a85', 0.5)
P = dict(parent=root, coll=TC)
lib.obj('cube', (0.02, 0.95, 0.62), (xs - 0.012, L - 0.6, 1.95), gl, **P)                 # vitre de portière
lib.obj('cube', (0.012, 0.03, 1.55), (xs - 0.014, L - 1.18, 1.35), seam, **P)             # jointures de porte
lib.obj('cube', (0.012, 0.03, 1.55), (xs - 0.014, L - 0.04, 1.35), seam, **P)
lib.obj('cube', (0.035, 0.2, 0.05), (xs - 0.03, L - 1.0, 1.62), chrome, **P)              # poignée
lib.obj('cube', (0.36, 0.06, 0.05), (xs - 0.17, L - 0.08, 2.02), dk, **P)                 # rétroviseur
lib.obj('rbox', (0.08, 0.22, 0.34), (xs - 0.36, L - 0.08, 1.96), dk, **P)
for s2 in (-1, 1):
    lib.obj('cube', (0.42, 0.04, 0.2), (s2 * 0.72, L + 0.81, 1.08), headl, **P)          # phares
lib.obj('cube', (0.02, 0.12, 0.08), (xs - 0.01, L + 0.62, 1.05), amber, **P)              # feu de gabarit
lib.obj('sbox', (Wd * 1.03, 0.28, 0.32), (0, L + 0.86, 0.55), dk, **P)                    # pare-chocs
lib.obj('cube', (0.9 * Wd, 0.04, 0.35), (0, L + 0.83, 0.98), lib.mat('calandre', '#1c1f24', 0.5, 0.6), **P)
lib.obj('cube', (0.03, L * 0.86, 0.2), (xs - 0.012, L / 2, 0.66), lib.mat('basdecaisse', '#2a2e36', 0.6), **P)
for wy in (0.9, L - 0.6):
    lib.obj('cyl', (0.98, 0.98, 0.03), (xs - 0.006, wy, 0.43), lib.mat('passage', '#070708', 0.9), rot=(0, math.pi / 2, 0), **P)
bpy.context.view_layer.update()
truck = [o for o in TC.all_objects]
wheels = [o for o in truck if o.type == 'MESH' and abs(o.location.z - 0.39) < 1e-3 and abs(o.location.x) > 0.8]
near = [o for o in wheels if o.matrix_world.translation.x > LANE]
# écrous et moyeu sur les roues côté caméra, pour voir la rotation
bolt = lib.mat('ecrou', '#2a2d31', 0.4, 0.8); hub = lib.mat('moyeu', '#5d636b', 0.35, 0.9)
centers = sorted({(round(o.matrix_world.translation.y, 3)) for o in near})
xo = max(o.matrix_world.translation.x for o in near) + 0.17
extra = []
for wy in centers:
    extra.append(lib.obj('cyl', (0.16, 0.16, 0.05), (xo, wy, 0.39), hub, rot=(0, math.pi / 2, 0), coll=TC))
    for k in range(6):
        a = k * math.pi / 3
        extra.append(lib.obj('cyl', (0.055, 0.055, 0.05), (xo, wy + 0.27 * math.cos(a), 0.39 + 0.27 * math.sin(a)), bolt, rot=(0, math.pi / 2, 0), coll=TC))
    extra.append(lib.obj('cube', (0.02, 0.05, 0.34), (xo + 0.01, wy, 0.39 + 0.15), hub, coll=TC))   # repère de jante
bpy.context.view_layer.update()

def proj(p):
    v = world_to_camera_view(sc, cam, Vector(p)); return [v.x * W, (1 - v.y) * H]

meta = {'W': W, 'H': H, 'yc': YC,
        'wheels': [proj((LANE + 1.2, wy, 0.39)) for wy in centers],
        'r_px': proj((LANE + 1.2, YC, 0.39))[1] - proj((LANE + 1.2, YC, 0.78))[1],
        'px_m': proj((LANE + 1.2, YC + 1, 0))[0] - proj((LANE + 1.2, YC, 0))[0],
        'ground': [proj((LANE + 1.15, YC - L / 2 - 0.8, 0)), proj((LANE + 1.15, YC + L / 2, 0)), proj((LANE - 1.15, YC, 0))],
        'gyro': [proj((LANE + 0.35 * s, YC + L / 2 - L + 0.5, 2.55 + 0.16)) for s in (-1, 1)],
        'head': proj((LANE + 0.8, YC - L / 2 - 0.82, 0.95)),
        'tail': proj((LANE + 0.95, YC + L / 2 + 0.03, 0.75)),
        'pivot': proj((LANE + 1.2, YC, 0.39))}

truck += extra
def render(name, show_city, show_body, show_wheels):
    for o in city.all_objects:
        if o.matrix_world.translation.x <= 9 or o.dimensions.y >= 60: o.visible_camera = show_city
    wheel_parts = set(wheels) | set(extra)
    for o in truck:
        o.hide_render = show_city      # pas d'ombre du fourgon sur la rue vide
        o.visible_camera = show_wheels if o in wheel_parts else show_body
        if o in wheels and o not in near and show_wheels and not show_body: o.visible_camera = False
    sc.render.film_transparent = not show_city
    sc.render.image_settings.color_mode = 'RGB' if show_city else 'RGBA'
    sc.render.filepath = os.path.join(out, name + '.png')
    bpy.ops.render.render(write_still=True)

render('street', True, False, False)
render('body', False, True, False)
render('wheel', False, False, True)
json.dump(meta, open(os.path.join(out, 'meta.json'), 'w'), indent=1)
print('OK', meta)
