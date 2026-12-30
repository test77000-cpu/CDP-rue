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

sc = lib.reset(); lib.vehicle_look(sc)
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
# le modèle (lib.build_truck) porte déjà cabine, rétroviseurs, phares, pare-chocs et passages de roue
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

if args.get('what', 'all') == 'all': render('street', True, False, False)   # what=truck : la rue déjà dans le jeu est gardée
render('body', False, True, False)
render('wheel', False, False, True)
json.dump(meta, open(os.path.join(out, 'meta.json'), 'w'), indent=1)
print('OK', meta)
