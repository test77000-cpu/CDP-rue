"""Bibliothèque de modélisation pour le jeu : décor parisien, camions, gendarmes, manifestants.
Tout est construit en Python (bpy) à partir de primitives, sans fichier externe.
Repère : X à droite, Y vers le fond de l'avenue, Z vers le haut, unités en mètres."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

# ---------- caméra du jeu (doit rester identique au code JS) ----------
IW, IH = 2560, 1200
CAM_POS = (0.0, -14.0, 16.0)
PITCH = math.radians(30.0)          # inclinaison sous l'horizontale
FOCAL, SENSOR = 24.0, 36.0
PASS_Y, PASS_W, PASS_H = 20.0, 4.2, 4.0   # passage cocher dans l'immeuble de gauche (centre, largeur, hauteur)
RW = 11.0                           # demi-largeur de la chaussée (22 m)
F_PX = FOCAL / SENSOR * IW          # focale en pixels

def project(p):
    """Projection identique à celle du JS : renvoie (sx, sy, s) en pixels de l'image de fond."""
    dy, dz = p[1] - CAM_POS[1], p[2] - CAM_POS[2]
    cz = dy * math.cos(PITCH) - dz * math.sin(PITCH)
    cy = dy * math.sin(PITCH) + dz * math.cos(PITCH)
    s = F_PX / cz
    return IW / 2 + (p[0] - CAM_POS[0]) * s, IH / 2 - cy * s, s

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 6
    sc.render.resolution_x, sc.render.resolution_y = IW, IH
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    cam_data = bpy.data.cameras.new('cam')
    cam_data.lens, cam_data.sensor_width, cam_data.sensor_fit = FOCAL, SENSOR, 'HORIZONTAL'
    cam_data.clip_end = 400
    cam = bpy.data.objects.new('cam', cam_data)
    cam.location = CAM_POS
    cam.rotation_euler = (math.pi / 2 - PITCH, 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    # monde : ciel physique + soleil chaud de fin d'après-midi
    w = bpy.data.worlds.new('ciel'); sc.world = w
    nt = w.node_tree; nt.nodes.clear()
    sky = nt.nodes.new('ShaderNodeTexSky')
    try:
        sky.sky_type = 'MULTIPLE_SCATTERING'
        sky.sun_elevation = math.radians(30); sky.sun_rotation = math.radians(-62)
        sky.sun_disc = False; sky.air_density = 1.2; sky.aerosol_density = 1.6
    except Exception: pass
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = 0.35
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(sky.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0])
    sun = bpy.data.lights.new('soleil', 'SUN')
    sun.energy = 4.2; sun.angle = math.radians(2.5); sun.color = (1.0, 0.86, 0.68)
    so = bpy.data.objects.new('soleil', sun)
    # soleil derrière la caméra : visages des manifestants éclairés, ombres vers le fond
    so.rotation_euler = (math.radians(52), 0, math.radians(28))
    sc.collection.objects.link(so)
    return sc

# ---------- matériaux ----------
_M = {}
def mat(name, color, rough=0.5, metal=0.0, spec=0.5, trans=0.0, alpha=1.0, emit=None, coat=0.0):
    if name in _M: return _M[name]
    m = bpy.data.materials.new(name)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*srgb(color), 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Transmission Weight'].default_value = trans
    b.inputs['Coat Weight'].default_value = coat
    if alpha < 1: b.inputs['Alpha'].default_value = alpha
    if emit:
        b.inputs['Emission Color'].default_value = (*srgb(emit[0]), 1)
        b.inputs['Emission Strength'].default_value = emit[1]
    _M[name] = m
    return m

def srgb(h):
    if isinstance(h, tuple): return h
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

def tex_mat(name, kind, c1, c2, scale=1.0, rough=0.8, bump=0.3, c3=None):
    """Matériaux procéduraux : asphalte (bruit), pavés (briques), pierre de taille."""
    if name in _M: return _M[name]
    m = bpy.data.materials.new(name); nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N['Principled BSDF']; b.inputs['Roughness'].default_value = rough
    tc = N.new('ShaderNodeNewGeometry')   # coordonnées monde : motifs non étirés
    if kind == 'noise':
        t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = 12
        L.new(tc.outputs['Position'], t.inputs['Vector'])
        r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*srgb(c1), 1); r.color_ramp.elements[1].color = (*srgb(c2), 1)
        L.new(t.outputs['Fac'], r.inputs['Fac']); L.new(r.outputs['Color'], b.inputs['Base Color'])
        fine = N.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = scale * 40
        L.new(tc.outputs['Position'], fine.inputs['Vector'])
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
        L.new(fine.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    elif kind == 'brick':
        t = N.new('ShaderNodeTexBrick'); t.inputs['Scale'].default_value = scale
        t.inputs['Color1'].default_value = (*srgb(c1), 1); t.inputs['Color2'].default_value = (*srgb(c2), 1)
        t.inputs['Mortar'].default_value = (*srgb(c3 or '#6d6a64'), 1); t.inputs['Mortar Size'].default_value = 0.015
        L.new(tc.outputs['Position'], t.inputs['Vector']); L.new(t.outputs['Color'], b.inputs['Base Color'])
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.invert = True
        L.new(t.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    elif kind == 'stone':
        sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Position'], sep.inputs[0])
        cmb = N.new('ShaderNodeCombineXYZ'); L.new(sep.outputs['Y'], cmb.inputs['X']); L.new(sep.outputs['Z'], cmb.inputs['Y']); L.new(sep.outputs['X'], cmb.inputs['Z'])
        t = N.new('ShaderNodeTexBrick'); t.inputs['Scale'].default_value = 1.0
        t.inputs['Brick Width'].default_value = 1.1; t.inputs['Row Height'].default_value = 0.42
        t.inputs['Color1'].default_value = (*srgb(c1), 1); t.inputs['Color2'].default_value = (*srgb(c2), 1)
        t.inputs['Mortar'].default_value = (*srgb(c3 or '#a59c8a'), 1); t.inputs['Mortar Size'].default_value = 0.012
        L.new(cmb.outputs['Vector'], t.inputs['Vector'])
        dirt = N.new('ShaderNodeTexNoise'); dirt.inputs['Scale'].default_value = 0.35; dirt.inputs['Detail'].default_value = 6
        L.new(tc.outputs['Position'], dirt.inputs['Vector'])
        dr = N.new('ShaderNodeValToRGB'); dr.color_ramp.elements[0].color = (0.62, 0.6, 0.57, 1); dr.color_ramp.elements[1].color = (1, 1, 1, 1)
        dr.color_ramp.elements[0].position = 0.35; dr.color_ramp.elements[1].position = 0.7
        L.new(dirt.outputs['Fac'], dr.inputs['Fac'])
        mx = N.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs['Fac'].default_value = 0.55
        L.new(t.outputs['Color'], mx.inputs[1]); L.new(dr.outputs['Color'], mx.inputs[2]); L.new(mx.outputs['Color'], b.inputs['Base Color'])
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.invert = True
        L.new(t.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    _M[name] = m
    return m

# ---------- maillages de base partagés ----------
_ME = {}
def mesh(kind):
    if kind in _ME: return _ME[kind]
    me = bpy.data.meshes.new(kind); bm = bmesh.new()
    if kind == 'cube':
        bmesh.ops.create_cube(bm, size=1)
    elif kind == 'rbox':                      # cube aux arêtes arrondies (aspect jouet vinyle)
        bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=0.22, segments=4, affect='EDGES', profile=0.5)
    elif kind == 'sbox':                      # léger chanfrein, pour bâtiments et camions
        bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.04, segments=2, affect='EDGES')
    elif kind == 'sph':
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=0.5)
    elif kind == 'hsph':                      # demi-sphère (cheveux, casque)
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=0.5)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.02], context='VERTS')
    elif kind == 'cyl':
        bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.5, radius2=0.5, depth=1)
    elif kind == 'ico':
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.5)
        rnd = random.Random(7)
        for v in bm.verts: v.co *= 1 + rnd.uniform(-0.12, 0.12)
    elif kind == 'plane':
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bm.to_mesh(me); bm.free()
    if kind in ('rbox', 'sph', 'hsph', 'cyl', 'ico'):
        for p in me.polygons: p.use_smooth = True
    _ME[kind] = me
    return me

def obj(kind, size, loc, m, rot=(0, 0, 0), parent=None, name=None, coll=None):
    o = bpy.data.objects.new(name or kind, mesh(kind))
    o.scale = size; o.location = loc; o.rotation_euler = rot
    if len(o.data.materials) == 0: o.data.materials.append(None)
    if m:
        o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = m
    (coll or bpy.context.scene.collection).objects.link(o)
    if parent: o.parent = parent
    return o

def empty(name, loc, parent=None, coll=None):
    e = bpy.data.objects.new(name, None); e.location = loc
    (coll or bpy.context.scene.collection).objects.link(e)
    if parent: e.parent = parent
    return e

def text(s, size, loc, m, rot=(0, 0, 0), parent=None, coll=None, extrude=0.002):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.size = size
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = extrude
    o = bpy.data.objects.new('txt', cu); o.location = loc; o.rotation_euler = rot
    cu.materials.append(m)
    (coll or bpy.context.scene.collection).objects.link(o)
    if parent: o.parent = parent
    return o

# ---------- décor ----------
def build_city(seed=3):
    rnd = random.Random(seed)
    C = bpy.data.collections.new('ville'); bpy.context.scene.collection.children.link(C)
    asph = tex_mat('asphalte', 'noise', '#2b2d30', '#4a4b4e', scale=0.25, rough=0.9, bump=0.18)
    pave = tex_mat('trottoir', 'brick', '#bdb5a6', '#a59d8e', scale=2.2, rough=0.9, bump=0.35, c3='#857f74')
    curb = mat('bordure', '#cfc8b8', 0.7)
    white = mat('marquage', '#e9e7df', 0.6)
    Y0, Y1 = -30, 170
    obj('cube', (2 * RW, Y1 - Y0, 0.1), (0, (Y0 + Y1) / 2, -0.05), asph, coll=C)
    for sx in (-1, 1):
        obj('cube', (6.2, Y1 - Y0, 0.16), (sx * (RW + 3.0), (Y0 + Y1) / 2, 0.0), pave, coll=C)
        obj('sbox', (0.3, Y1 - Y0, 0.18), (sx * (RW + 0.1), (Y0 + Y1) / 2, 0.0), curb, coll=C)
    # marquages : deux lignes discontinues, passage piéton derrière les camions
    for lx in (-5.5, 0.0, 5.5):
        for y in range(Y0, Y1, 9):
            obj('cube', (0.15, 4.5, 0.012), (lx, y, 0.006), white, coll=C)
    for i in range(-10, 11):
        obj('cube', (0.55, 3.2, 0.012), (i * 1.05, -8.5, 0.006), white, coll=C)
    grate = mat('grille', '#26282b', 0.5, 0.8)
    for (gx, gy) in [(-8.2, 3.5), (2.2, 17.5), (7.6, 24), (-3.2, 34), (6.4, 46), (-6.0, 58)]:
        obj('cyl', (0.7, 0.7, 0.02), (gx, gy, 0.01), grate, coll=C)
        obj('cyl', (0.56, 0.56, 0.025), (gx, gy, 0.012), mat('fonteplaque', '#3a3c40', 0.6, 0.7), coll=C)
    # passage piéton sous la foule, réparations d'asphalte, avaloirs
    for i in range(-10, 11):
        obj('cube', (0.55, 3.4, 0.012), (i * 1.05, 14.4, 0.007), white, coll=C)
    patch = mat('rustine', '#25272a', 0.95)
    for (px, py, w, h) in [(-2.8, 4.2, 1.6, 0.9), (1.6, 12.1, 2.2, 1.0), (-7.9, 19.5, 1.2, 1.8), (8.9, 27, 1.8, 1.1), (-1.5, 40, 2.5, 1.2)]:
        obj('cube', (w, h, 0.01), (px, py, 0.004), patch, coll=C)
    for sx in (-1, 1):
        for y in range(-10, 60, 12):
            obj('cube', (0.35, 0.9, 0.015), (sx * (RW - 0.25), y, 0.008), grate, coll=C)
    # potelets parisiens le long des bordures
    pot = mat('potelet', '#4a3422', 0.45, 0.4, coat=0.3)
    ring = mat('bague', '#c9a94a', 0.3, 0.9)
    for sx in (-1, 1):
        for y in [v * 1.6 for v in range(-12, 60)]:
            obj('cyl', (0.12, 0.12, 0.9), (sx * (RW + 0.45), y, 0.53), pot, coll=C)
            obj('sph', (0.13, 0.13, 0.13), (sx * (RW + 0.45), y, 0.98), pot, coll=C)
            obj('cyl', (0.135, 0.135, 0.04), (sx * (RW + 0.45), y, 0.82), ring, coll=C)
    build_street_furniture(C)
    build_buildings(C, rnd)
    build_trees(C, rnd)
    build_lamps(C)
    build_details(C, rnd)
    return C

def build_details(C, rnd):
    """Détails urbains : colonne Morris, barrières, enseignes, affiches, terrasse, scooters, voitures garées."""
    grn = mat('vertparis', '#1f3a2b', 0.45, 0.4, coat=0.3)
    # colonne Morris (trottoir de gauche, loin du passage des renforts)
    MX, MY = -(RW + 2.6), 9.0
    obj('cyl', (1.3, 1.3, 0.35), (MX, MY, 0.25), grn, coll=C)
    obj('cyl', (1.15, 1.15, 2.4), (MX, MY, 1.6), tex_mat('affichesM', 'noise', '#c94a3a', '#e6d39a', scale=2.5, rough=0.7, bump=0.05), coll=C)
    obj('cyl', (1.35, 1.35, 0.2), (MX, MY, 2.9), grn, coll=C)
    obj('sph', (1.2, 1.2, 0.9), (MX, MY, 3.1), grn, coll=C)
    obj('sph', (0.25, 0.25, 0.35), (MX, MY, 3.6), grn, coll=C)
    # barrières de police (type Vauban) le long des bordures, derrière les gendarmes
    galv = mat('galva', '#9aa3ab', 0.35, 0.8)
    for sx in (-1, 1):
        for k in range(4):
            bx, by = sx * (RW + 0.85), -2.0 + k * 2.15
            obj('cube', (0.05, 2.0, 0.05), (bx, by, 1.08), galv, coll=C); obj('cube', (0.05, 2.0, 0.05), (bx, by, 0.25), galv, coll=C)
            for j in range(9): obj('cube', (0.025, 0.025, 0.83), (bx, by - 0.9 + j * 0.225, 0.66), galv, coll=C)
            for s2 in (-1, 1): obj('cube', (0.5, 0.05, 0.04), (bx, by + s2 * 0.95, 0.02), galv, coll=C)
    # enseignes perpendiculaires et affiches
    signs = [(1, 6.5, '#1f9a4a', '+'), (1, 27.0, '#c8202b', 'TABAC'), (-1, 33.0, '#7a4a22', 'BOULANGERIE'), (-1, 3.0, '#203d6b', 'CAFÉ'), (1, 44.0, '#5b2a4e', 'BAR')]
    for sx, y, col, txt in signs:
        x = sx * (RW + 5.6)
        obj('cube', (0.6, 0.08, 0.6) if txt == '+' else (0.9, 0.08, 0.5), (x, y, 4.0), mat('enseigne' + txt, col, 0.4, emit=(col, 0.8)), coll=C)
        text(txt if txt != '+' else '+', 0.42 if txt == '+' else 0.16, (x, y - 0.05, 4.0), mat('txtens', '#ffffff', 0.4, emit=('#ffffff', 1.5)), rot=(math.pi / 2, 0, 0), coll=C)
    cols = ['#d94a3a', '#f0c030', '#3a7bd5', '#ececec', '#2ba36b', '#e07b26', '#8e44ad']
    for sx in (-1, 1):
        for y in range(-6, 60, 5):
            if sx < 0 and abs(y - PASS_Y) < 4: continue
            if rnd.random() < 0.55:
                obj('cube', (0.02, 0.7, 1.0), (sx * (RW + 5.97), y + rnd.uniform(-0.6, 0.6), 1.5 + rnd.uniform(-0.2, 0.3)), mat('affiche%d' % rnd.randrange(7), cols[rnd.randrange(7)], 0.6), coll=C)
    # terrasse de café (trottoir de droite)
    chrome = mat('chromeT', '#c7ccd2', 0.25, 0.9); rat = mat('rotin', '#b07a3a', 0.7)
    for k in range(5):
        tx, ty = RW + 3.4 + (k % 2) * 1.3, 30.0 + k * 1.3
        obj('cyl', (0.6, 0.6, 0.03), (tx, ty, 0.74), mat('marbre', '#efeae2', 0.3), coll=C); obj('cyl', (0.05, 0.05, 0.72), (tx, ty, 0.37), chrome, coll=C)
        for d in (-0.45, 0.45):
            obj('cube', (0.4, 0.4, 0.05), (tx, ty + d, 0.45), rat, coll=C); obj('cube', (0.4, 0.05, 0.45), (tx, ty + d * 1.45, 0.7), rat, coll=C)
    # scooters (trottoir de droite)
    for k in range(4):
        y = 40.5 + k * 1.1; c = ['#c8202b', '#ececec', '#2b2b2b', '#3a7bd5'][k]
        obj('rbox', (0.5, 1.2, 0.45), (RW + 2.0, y, 0.55), mat('scoot' + c, c, 0.3, coat=0.6), coll=C)
        for d in (-0.5, 0.5): obj('cyl', (0.36, 0.36, 0.1), (RW + 2.0, y + d, 0.18), mat('pneuS', '#141414', 0.8), rot=(0, math.pi / 2, 0), coll=C)
        obj('cube', (0.5, 0.06, 0.06), (RW + 2.0, y + 0.55, 1.05), chrome, coll=C)
    # voitures garées le long des trottoirs, au fond de l'avenue (hors de la zone de jeu)
    ccols = ['#b8bcc2', '#1f2a44', '#7a1e1e', '#ececec', '#2b2b2b', '#3f5f7a', '#6b6b4a']
    for sx in (-1, 1):
        y = 50.0 + rnd.uniform(0, 3)
        while y < 150:
            c = ccols[rnd.randrange(7)]; cm = mat('voiture' + c, c, 0.25, 0.5, coat=0.8); gl = mat('vitreV', '#1a2330', 0.05, coat=0.6)
            x = sx * (RW - 1.05)
            obj('rbox', (1.75, 4.1, 0.7), (x, y, 0.62), cm, coll=C); obj('rbox', (1.55, 2.1, 0.55), (x, y - 0.2, 1.2), gl, coll=C)
            for wy in (-1.3, 1.3):
                for s2 in (-1, 1): obj('cyl', (0.6, 0.6, 0.22), (x + s2 * 0.8, y + wy, 0.3), mat('pneuV', '#121212', 0.8), rot=(0, math.pi / 2, 0), coll=C)
            y += rnd.uniform(5.0, 7.5)

def build_street_furniture(C):
    kio = mat('kiosque', '#2a4a35', 0.4, 0.5, coat=0.4)
    roof = mat('kiosquetoit', '#203a2a', 0.35, 0.6)
    pap = [mat('journal%d' % i, c, 0.7) for i, c in enumerate(['#e8e2cf', '#c94a3a', '#3a6fb0', '#e0b030'])]
    # kiosque à journaux sur le trottoir de gauche
    KY = 12.5   # sur le trottoir de droite, pour laisser libre le chemin des renforts côté gauche
    obj('sbox', (1.8, 2.4, 2.3), (RW + 3.4, KY, 1.15), kio, coll=C)
    obj('cyl', (2.6, 3.2, 0.25), (RW + 3.4, KY, 2.45), roof, coll=C)
    obj('sph', (0.5, 0.5, 0.7), (RW + 3.4, KY, 2.75), roof, coll=C)
    for k in range(6):
        obj('cube', (0.04, 0.32, 0.42), (RW + 2.48, KY - 0.9 + k * 0.36, 1.3 + (k % 2) * 0.45), pap[k % 4], coll=C)
    # bancs et arceaux vélo
    wood = mat('bois', '#7a5230', 0.7); iron = mat('ferbanc', '#1f2b24', 0.45, 0.6)
    for (bx, by) in [(RW + 3.6, 8.0), (-(RW + 4.0), 4.0), (RW + 3.6, 21.5), (-(RW + 4.0), 30.0)]:
        obj('cube', (0.5, 1.8, 0.06), (bx, by, 0.48), wood, coll=C)
        obj('cube', (0.08, 1.8, 0.45), (bx + (0.25 if bx > 0 else -0.25), by, 0.72), wood, coll=C)
        for dy in (-0.75, 0.75): obj('cube', (0.5, 0.06, 0.48), (bx, by + dy, 0.24), iron, coll=C)
    steel = mat('inox', '#b8bcc2', 0.3, 0.9)
    for k in range(5):
        obj('cyl', (0.06, 0.06, 0.8), (RW + 2.4, 1.5 + k * 0.8, 0.4), steel, rot=(math.pi / 2, 0, 0), coll=C)

def shade(h, k):
    h = h.lstrip('#'); return '#' + ''.join('%02x' % min(255, int(int(h[i:i + 2], 16) * k)) for i in (0, 2, 4))

FACADES = ['#e7dcc3', '#ddd0b4', '#eae1cc', '#d8cbb0', '#e2d6bc']
AWNINGS = ['#8f2a23', '#1e5a3a', '#203d6b', '#7a4a22', '#5b2a4e', '#2c2c2c']

def build_buildings(C, rnd):
    glass = mat('vitre', '#1c2430', 0.06, 0.0, 0.9, coat=0.3)
    frame = mat('menuiserie', '#efe9dc', 0.6)
    iron = mat('fer', '#17191c', 0.45, 0.7)
    zinc = mat('zinc', '#6f7b88', 0.35, 0.65)
    shop_glass = mat('vitrine', '#2a3340', 0.05, 0.0, 1.0, emit=('#ffd9a0', 0.6))
    chim = mat('cheminee', '#b0644a', 0.8)
    cornice = mat('corniche', '#f1e8d6', 0.6)
    facs = []
    for sx in (-1, 1):
        y = -30.0
        while y < 170:
            w = rnd.choice([14.0, 16.0, 18.0, 20.0]); floors = 6
            fi = rnd.randrange(5); fc = FACADES[fi]
            fac = tex_mat('pierre' + str(fi), 'stone', fc, shade(fc, 0.93), rough=0.8, bump=0.25, c3=shade(fc, 0.8))
            x0 = sx * (RW + 6.0); depth = 14.0; fh = 3.1; H = 4.4 + (floors - 1) * fh
            cx = x0 + sx * depth / 2
            fo = obj('cube', (depth, w - 0.05, H), (cx, y + w / 2, H / 2), fac, coll=C)
            if sx < 0 and y < PASS_Y + PASS_W / 2 and y + w > PASS_Y - PASS_W / 2: facs.append(fo)
            # rez-de-chaussée commercial
            aw = mat('store' + str(rnd.randrange(6)), AWNINGS[rnd.randrange(6)], 0.7)
            bays = int(w // 2.6); bw = w / bays
            for b in range(bays):
                by = y + bw * (b + 0.5)
                in_pass = sx < 0 and abs(by - PASS_Y) < PASS_W / 2 + bw * 0.45
                if not in_pass: obj('cube', (0.1, bw * 0.78, 2.9), (x0 + sx * 0.02, by, 1.75), shop_glass, coll=C)
                if not in_pass and (b % 2 == 0 or rnd.random() < 0.5):
                    obj('cube', (1.3, bw * 0.86, 0.06), (x0 - sx * 0.6, by, 3.45), aw, rot=(0, sx * math.radians(-14), 0), coll=C)
                for f in range(1, floors):
                    z = 4.4 + (f - 1) * fh + 1.25
                    obj('cube', (0.08, bw * 0.48, 1.85), (x0 - sx * 0.01, by, z), frame, coll=C)
                    obj('cube', (0.1, bw * 0.4, 1.72), (x0 - sx * 0.02, by, z), glass, coll=C)
                    if f in (1, 4):
                        pass
                    else:
                        obj('cube', (0.35, bw * 0.56, 0.06), (x0 - sx * 0.15, by, z - 0.95), cornice, coll=C)
                        obj('cube', (0.04, bw * 0.54, 0.5), (x0 - sx * 0.31, by, z - 0.7), iron, coll=C)
            # balcons filants aux 2e et 5e étages + corniches
            for f in (1, 4):
                z = 4.4 + (f - 1) * fh + 0.3
                obj('cube', (0.9, w - 0.3, 0.12), (x0 - sx * 0.45, y + w / 2, z), cornice, coll=C)
                obj('cube', (0.04, w - 0.3, 0.9), (x0 - sx * 0.88, y + w / 2, z + 0.5), iron, coll=C)
            obj('cube', (0.6, w, 0.3), (x0 - sx * 0.2, y + w / 2, 4.3), cornice, coll=C)
            obj('cube', (0.7, w, 0.35), (x0 - sx * 0.25, y + w / 2, H), cornice, coll=C)
            # toit mansardé en zinc + lucarnes + cheminées
            rh = 3.2
            roof = obj('cube', (depth * 0.5, w - 0.05, rh), (x0 + sx * depth * 0.25 + sx * 0.6, y + w / 2, H + rh / 2), zinc, coll=C)
            roof.rotation_euler = (0, sx * math.radians(-18), 0)
            for b in range(bays):
                by = y + bw * (b + 0.5)
                obj('cube', (0.8, 1.0, 1.4), (x0 + sx * 0.9, by, H + 1.1), zinc, coll=C)
                obj('cube', (0.1, 0.6, 0.9), (x0 + sx * 0.48, by, H + 1.05), glass, coll=C)
            for k in range(2):
                obj('cube', (0.7, 1.6, 1.6), (x0 + sx * (4 + k * 4), y + rnd.uniform(2, w - 2), H + rh + 0.4), chim, coll=C)
            y += w
    build_passage(C, facs, cornice)

def build_passage(C, facs, stone):
    """Passage cocher : ouverture creusée dans la façade, sol pavé, portes ouvertes, éclairage intérieur."""
    x0, D = -(RW + 6.0), 9.0
    cut = obj('cube', (D + 0.6, PASS_W, PASS_H + 0.2), (x0 - D / 2 + 0.3, PASS_Y, PASS_H / 2 - 0.1), mat('decoupe', '#000000'), coll=C)
    cut.hide_render = True; cut.display_type = 'WIRE'
    for f in facs:
        m = f.modifiers.new('passage', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = cut; m.solver = 'EXACT'
    cob = tex_mat('paves', 'brick', '#8d877c', '#6f6a61', scale=3.2, rough=0.9, bump=0.45, c3='#5a564f')
    obj('cube', (D, PASS_W, 0.1), (x0 - D / 2, PASS_Y, 0.03), cob, coll=C)
    # murs et plafond intérieurs plus sombres, pour que l'ouverture se lise de loin
    inner = tex_mat('murpassage', 'noise', '#5d554a', '#4a443b', scale=1.5, rough=0.9, bump=0.2)
    for dy in (-1, 1):
        obj('cube', (D, 0.06, PASS_H), (x0 - D / 2 - 0.05, PASS_Y + dy * (PASS_W / 2 - 0.03), PASS_H / 2), inner, coll=C)
    obj('cube', (D, PASS_W, 0.06), (x0 - D / 2 - 0.05, PASS_Y, PASS_H - 0.03), mat('plafondpassage', '#3a352f', 0.9), coll=C)
    # encadrement en pierre : piédroits et linteau
    for dy in (-1, 1):
        obj('cube', (0.22, 0.45, PASS_H), (x0 + 0.08, PASS_Y + dy * (PASS_W / 2 + 0.2), PASS_H / 2), stone, coll=C)
    obj('cube', (0.26, PASS_W + 0.9, 0.5), (x0 + 0.1, PASS_Y, PASS_H + 0.2), stone, coll=C)
    obj('cube', (0.3, 0.7, 0.62), (x0 + 0.14, PASS_Y, PASS_H + 0.12), mat('clef', '#e9dfc9', 0.6), coll=C)   # clé de voûte
    # grands vantaux en bois, ouverts et rabattus contre la façade de part et d'autre
    door = mat('porte', '#2f4a3a', 0.55, 0.1, coat=0.3)
    brass = mat('laiton', '#b89a4a', 0.3, 0.9)
    for dy in (-1, 1):
        cy = PASS_Y + dy * (PASS_W / 2 + 0.45 + 1.0)
        obj('cube', (0.1, 2.0, PASS_H - 0.3), (x0 + 0.12, cy, (PASS_H - 0.3) / 2 + 0.05), door, coll=C)
        for z in (0.9, 2.2):
            obj('cube', (0.04, 1.7, 0.9), (x0 + 0.18, cy, z + 0.4), mat('panneau', '#26402f', 0.6, coat=0.3), coll=C)
        obj('cube', (0.06, 0.08, 0.3), (x0 + 0.2, cy - dy * 0.85, 1.6), brass, coll=C)
    # fond : porte vitrée éclairée sur la cour
    obj('cube', (0.08, 2.4, 2.8), (x0 - D + 0.05, PASS_Y, 1.4), mat('vitrecour', '#2a3340', 0.05, 0.0, 1.0, emit=('#ffe2b0', 2.5)), coll=C)
    obj('cube', (0.1, 2.7, 0.15), (x0 - D + 0.08, PASS_Y, 2.85), stone, coll=C)
    # lanternes au plafond
    for k, xx in enumerate((x0 - 2.0, x0 - 6.0)):
        obj('sph', (0.22, 0.22, 0.3), (xx, PASS_Y, PASS_H - 0.35), mat('lanterne%d' % k, '#fff1cc', 0.3, emit=('#ffd9a0', 6.0)), coll=C)
        ld = bpy.data.lights.new('lumpassage%d' % k, 'POINT'); ld.energy = 260; ld.color = (1.0, 0.85, 0.62); ld.shadow_soft_size = 0.3
        lo = bpy.data.objects.new('lumpassage%d' % k, ld); lo.location = (xx, PASS_Y, PASS_H - 0.6); C.objects.link(lo)

def build_trees(C, rnd):
    bark = mat('ecorce', '#8a7f68', 0.85)
    leaves = [mat('feuilles%d' % i, c, 0.7, spec=0.3) for i, c in enumerate(['#3f6b2f', '#4f7d36', '#5b8a3c', '#36602a'])]
    soil = mat('terre', '#3b2f25', 1.0)
    grille = mat('grillearbre', '#1d1f22', 0.5, 0.8)
    for sx in (-1, 1):
        for y in range(-20, 160, 9):
            if sx < 0 and abs(y - PASS_Y) < 4.5: continue   # pas d'arbre devant le passage cocher
            x = sx * (RW + 2.0)
            obj('cube', (1.4, 1.4, 0.02), (x, y, 0.09), grille, coll=C)
            h = rnd.uniform(6.0, 7.5)
            obj('cyl', (0.32, 0.32, h), (x, y, h / 2), bark, coll=C)
            obj('cyl', (0.16, 0.16, 2.2), (x - sx * 0.6, y, h - 0.6), bark, rot=(0, sx * -0.6, 0), coll=C)
            for k in range(9):
                r = rnd.uniform(1.6, 2.6)
                obj('ico', (r, r, r * 0.85),
                    (x + rnd.uniform(-1.4, 1.4), y + rnd.uniform(-1.4, 1.4), h + rnd.uniform(-0.6, 1.8)),
                    leaves[rnd.randrange(4)], rot=(0, 0, rnd.uniform(0, 6)), coll=C)

def build_lamps(C):
    green = mat('fonte', '#1f2b24', 0.45, 0.6)
    lamp = mat('lanterne', '#fff1cf', 0.3, emit=('#ffd79a', 2.0))
    for sx in (-1, 1):
        for y in range(-16, 160, 18):
            x = sx * (RW + 0.6)
            obj('cyl', (0.14, 0.14, 4.6), (x, y + 4.5, 2.3), green, coll=C)
            obj('cyl', (0.3, 0.3, 0.3), (x, y + 4.5, 0.15), green, coll=C)
            obj('sph', (0.42, 0.42, 0.55), (x, y + 4.5, 4.9), lamp, coll=C)
            obj('cyl', (0.5, 0.5, 0.08), (x, y + 4.5, 5.2), green, coll=C)

# ---------- camion de gendarmerie (dessin original) ----------
def img_mat(name, path, rough=0.35, coat=0.5):
    """Matériau à image (avec transparence) pour les décors posés sur la carrosserie."""
    if name in _M: return _M[name]
    m = bpy.data.materials.new(name); nt = m.node_tree; N = nt.nodes
    b = N['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat
    t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path); t.interpolation = 'Cubic'
    nt.links.new(t.outputs['Color'], b.inputs['Base Color']); nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
    _M[name] = m
    return m

def quad(pts, m, parent=None, coll=None, name='decal'):
    """Quadrilatère texturé : coins (bas-gauche, bas-droit, haut-droit, haut-gauche) vus de l'extérieur."""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in pts], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = c
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(o)
    if parent: o.parent = parent
    return o

def profile_body(prof, Wd, m, parent, coll, bevel=0.06):
    """Caisse : profil (y, z) extrudé sur la largeur Wd, arêtes arrondies."""
    bm = bmesh.new()
    vs = [bm.verts.new((-Wd / 2, y, z)) for (y, z) in prof]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]: v.co.x += Wd
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=3, affect='EDGES', profile=0.5)
    me = bpy.data.meshes.new('caisse'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(m)
    o = bpy.data.objects.new('caisse', me); coll.objects.link(o); o.parent = parent
    return o

VMO_DEC = None
def vehicle_look(sc):
    """Rendu des véhicules : couleurs franches (bleu et jaune de la livrée), comme sur les photos."""
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -0.6

def build_truck(cx, y0, C=None, label='B1'):
    """Véhicule de maintien de l'ordre de la gendarmerie mobile (Iveco Daily caisse haute), d'après photos.
    Avant vers +Y, arrière (portes) vers la caméra. y0 = arrière. Décors dessinés par vmo_decals.py."""
    global VMO_DEC
    import os, sys
    C = C or bpy.context.scene.collection
    if VMO_DEC is None:
        VMO_DEC = os.path.join(bpy.app.tempdir or '/tmp', 'vmo_decals')
        sys.path.insert(0, os.path.dirname(__file__)); import vmo_decals; vmo_decals.build(VMO_DEC)
    D = lambda f: os.path.join(VMO_DEC, f)
    Lb, Wd, Hh, Z0 = 4.85, 2.2, 2.62, 0.55
    body = mat('carrosserieVMO', '#0f4fd0', 0.28, 0.15, coat=0.8)     # bleu gendarmerie
    white = mat('bande', '#eef1f5', 0.4, coat=0.4)
    dark = mat('pneu', '#141414', 0.85)
    blk = mat('noirmat', '#16181c', 0.6)
    plast = mat('plastique', '#24272d', 0.55)
    rim = mat('jante', '#a4aab2', 0.3, 0.85)
    glass = mat('vitreVMO', '#070a10', 0.22, 0.0, spec=0.3, coat=0.25)
    gyro = mat('gyrophareVMO', '#1f45ff', 0.2, emit=('#1d3cff', 5.0))
    red = mat('feuarr', '#ff2a1a', 0.3, emit=('#ff2a1a', 2.0))
    headl = mat('phare', '#eef2ff', 0.1, emit=('#f4f6ff', 2.5))
    amber = mat('orange', '#ff9a1f', 0.3, emit=('#ff9a1f', 1.2))
    chrome = mat('chrome', '#c4c9d0', 0.25, 0.9)
    root = empty('camion', (cx, y0, 0), coll=C)
    P = dict(parent=root, coll=C)
    prof = [(0, Z0), (0, Hh), (4.72, Hh), (4.9, 2.52), (5.55, 1.36), (6.08, 1.2), (6.22, 1.02), (6.22, Z0)]
    profile_body(prof, Wd, body, root, C)
    # bas de caisse, pare-chocs et passages de roue noirs
    for s in (-1, 1):
        obj('cube', (0.05, 6.1, 0.16), (s * (Wd / 2 + 0.005), 3.1, 0.6), plast, **P)
    obj('sbox', (Wd + 0.06, 0.24, 0.3), (0, 6.25, 0.62), plast, **P)                      # pare-chocs avant
    obj('sbox', (Wd + 0.02, 0.2, 0.2), (0, -0.06, 0.52), plast, **P)                      # pare-chocs arrière
    obj('cube', (0.9, 0.3, 0.05), (0, -0.12, 0.4), mat('marche', '#2a2d33', 0.6), **P)    # marchepied arrière
    for wy in (1.0, 5.12):
        for s in (-1, 1):
            obj('cyl', (0.94, 0.94, 0.06), (s * (Wd / 2 + 0.01), wy, 0.43), blk, rot=(0, math.pi / 2, 0), **P)
            obj('cyl', (0.78, 0.78, 0.3), (s * (Wd / 2 - 0.1), wy, 0.39), dark, rot=(0, math.pi / 2, 0), **P)
            obj('cyl', (0.44, 0.44, 0.32), (s * (Wd / 2 - 0.1), wy, 0.39), rim, rot=(0, math.pi / 2, 0), **P)
    # décors : arrière, flancs
    zt = Hh - 0.0
    quad([(-(Wd - .08) / 2, -0.006, Z0), ((Wd - .08) / 2, -0.006, Z0), ((Wd - .08) / 2, -0.006, zt), (-(Wd - .08) / 2, -0.006, zt)],
         img_mat('decArr' + label, D('rear_%s.png' % label)), **P)
    xr = Wd / 2 + 0.006
    quad([(xr, 0, Z0), (xr, Lb, Z0), (xr, Lb, zt), (xr, 0, zt)], img_mat('decD' + label, D('sideR_%s.png' % label)), **P)
    quad([(-xr, Lb, Z0), (-xr, 0, Z0), (-xr, 0, zt), (-xr, Lb, zt)], img_mat('decG' + label, D('sideL_%s.png' % label)), **P)
    # pare-brise (posé sur la face inclinée), vitres latérales de cabine
    dy, dz = 5.55 - 4.9, 1.36 - 2.52; n = math.hypot(dy, dz); ny, nz = -dz / n * 0.012, dy / n * 0.012
    w2 = Wd / 2 - 0.1
    quad([(-w2, 5.5 + ny, 1.44 + nz), (w2, 5.5 + ny, 1.44 + nz), (w2, 4.95 + ny, 2.43 + nz), (-w2, 4.95 + ny, 2.43 + nz)], glass, **P)
    for s in (-1, 1):
        x = s * (Wd / 2 + 0.007)
        pts = [(x, 4.78, 1.52), (x, 5.45, 1.52), (x, 4.92, 2.4), (x, 4.78, 2.4)]
        quad(pts if s > 0 else [pts[1], pts[0], pts[3], pts[2]], glass, **P)
    # avant : calandre, phares, IVECO, liseré jaune, grenade de capot, pare-buffle
    obj('cube', (1.25, 0.03, 0.34), (0, 6.235, 0.92), mat('calandre', '#1a1d22', 0.5, 0.5), **P)
    for s in (-1, 1):
        obj('cube', (0.36, 0.03, 0.16), (s * 0.84, 6.235, 1.0), headl, **P)
        obj('cube', (0.1, 0.03, 0.06), (s * 0.84, 6.24, 0.86), amber, **P)
    text('IVECO', 0.13, (0, 6.25, 1.14), chrome, rot=(math.pi / 2, 0, math.pi), parent=root, coll=C)
    obj('cube', (Wd * 0.98, 0.02, 0.03), (0, 6.232, 1.17), mat('jaunevif', '#f3de42', 0.35), **P)
    quad([(-0.8, 5.62, 1.4), (0.8, 5.62, 1.4), (0.8, 6.05, 1.27), (-0.8, 6.05, 1.27)], img_mat('decCapot', D('hood.png')), **P)
    tube = plast
    for s in (-1, 1):
        obj('cube', (0.06, 0.06, 0.6), (s * 0.5, 6.5, 0.72), tube, **P)
        obj('cube', (0.06, 0.06, 0.5), (s * 1.0, 6.42, 0.68), tube, **P)
        obj('cube', (0.06, 0.3, 0.06), (s * 0.5, 6.36, 0.5), tube, **P)
    obj('cube', (2.06, 0.06, 0.06), (0, 6.48, 1.02), tube, **P)
    obj('cube', (2.06, 0.06, 0.06), (0, 6.48, 0.66), tube, **P)
    # rétroviseurs
    for s in (-1, 1):
        obj('cube', (0.3, 0.05, 0.05), (s * (Wd / 2 + 0.15), 5.2, 1.82), blk, **P)
        obj('rbox', (0.09, 0.2, 0.42), (s * (Wd / 2 + 0.32), 5.2, 1.72), blk, **P)
    # feux arrière verticaux grillagés
    for s in (-1, 1):
        x = s * (Wd / 2 - 0.08)
        obj('cube', (0.13, 0.04, 0.7), (x, -0.02, 1.12), red, **P)
        for k in range(7):
            obj('cube', (0.15, 0.02, 0.018), (x, -0.045, 0.8 + k * 0.105), blk, **P)
    # toit : rampes de projecteurs, gyrophares bleus aux coins, dôme, antenne, numéro de toit
    for (yy, wd) in ((0.22, 1.1), (4.55, 1.25)):
        obj('sbox', (wd, 0.2, 0.13), (0, yy, Hh + 0.07), blk, **P)
        obj('cube', (wd * 0.9, 0.02, 0.07), (0, yy + (0.11 if yy > 1 else -0.11), Hh + 0.07), mat('projo', '#dfe6f0', 0.2, emit=('#dfe6f0', 0.6)), **P)
    obj('cube', (0.5, 0.03, 0.05), (0, 0.11, Hh + 0.08), red, **P)
    for yy in (0.22, 4.6):
        for s in (-1, 1):
            obj('sbox', (0.17, 0.17, 0.1), (s * 0.88, yy, Hh + 0.05), blk, **P)
            obj('cyl', (0.15, 0.15, 0.12), (s * 0.88, yy, Hh + 0.16), gyro, **P)
    obj('sph', (0.24, 0.24, 0.2), (0, 4.2, Hh + 0.04), mat('dome', '#f2f4f8', 0.15, coat=0.8), **P)
    obj('cyl', (0.012, 0.012, 1.0), (0.6, 3.9, Hh + 0.5), blk, **P)
    obj('cube', (1.4, 1.2, 0.01), (0, 2.3, Hh + 0.005), white, **P)
    text(label, 0.75, (0, 2.3, Hh + 0.02), mat('txtbleu', '#1b2a4d', 0.5), parent=root, coll=C)
    return root

# ---------- personnages ----------
def capsule_limb(name, size, rel, m, parent, coll):
    return obj('rbox', size, rel, m, parent=parent, name=name, coll=coll)

def build_person(sp, coll=None):
    """sp : dict de style. Construit face à +Y. Renvoie les pivots à animer."""
    C = coll or bpy.context.scene.collection
    M = lambda k, c, r=0.6, **kw: mat(k + c, c, r, **kw)
    skin = M('peau', sp['skin'], 0.5, spec=0.4)
    top = M('haut', sp['top'], sp.get('top_rough', 0.75))
    pants = M('bas', sp['pants'], 0.8)
    shoes = M('chaussures', sp.get('shoes', '#1b1b1b'), 0.5)
    P = {}
    root = empty('perso', (0, 0, 0), coll=C); P['root'] = root
    hips = empty('hanches', (0, 0, 0), parent=root, coll=C); P['hips'] = hips
    for s, k in ((-1, 'legL'), (1, 'legR')):
        lp = empty(k, (s * 0.11, 0, 0.9), parent=hips, coll=C); P[k] = lp
        obj('rbox', (0.17, 0.19, 0.86), (0, 0, -0.42), pants, parent=lp, coll=C)
        obj('rbox', (0.15, 0.3, 0.12), (0, 0.05, -0.85), shoes, parent=lp, coll=C)
        if sp.get('kneepads'): obj('rbox', (0.17, 0.1, 0.18), (0, 0.09, -0.45), M('genou', '#101114', 0.4), parent=lp, coll=C)
    obj('rbox', (0.38, 0.24, 0.24), (0, 0, 0.93), pants, parent=hips, coll=C)
    torso = empty('torse', (0, 0, 0.98), parent=hips, coll=C); P['torso'] = torso
    tw = sp.get('tw', 0.46)
    obj('rbox', (tw, 0.27, 0.6), (0, 0, 0.3), top, parent=torso, coll=C)
    if sp.get('vest'):            # gilet jaune
        v = M('gilet', '#f2ff00', 0.5, spec=0.4, emit=('#e6ff00', 0.25))
        obj('rbox', (tw + 0.03, 0.29, 0.5), (0, 0, 0.28), v, parent=torso, coll=C)
        refl = M('reflechissant', '#c9ccd0', 0.25, metal=0.6)
        obj('cube', (tw + 0.04, 0.3, 0.05), (0, 0, 0.14), refl, parent=torso, coll=C)
        for s in (-1, 1): obj('cube', (0.05, 0.3, 0.46), (s * 0.12, 0, 0.3), refl, parent=torso, coll=C)
    if sp.get('armor'):           # protections de maintien de l'ordre
        a = M('armure', sp['armor'], 0.45)
        obj('rbox', (tw + 0.06, 0.33, 0.48), (0, 0, 0.33), a, parent=torso, coll=C)
        obj('rbox', (0.5, 0.18, 0.12), (0, 0, 0.02), M('ceinture', '#0c0c0c', 0.4), parent=torso, coll=C)
        if sp.get('back_text'):
            text(sp['back_text'], 0.062, (0, -0.168, 0.43), M('txt', '#f2f2f2', 0.5), rot=(math.pi / 2, 0, 0), parent=torso, coll=C)
        if sp.get('front_text'):
            text(sp['front_text'], 0.055, (0, 0.168, 0.43), M('txt', '#f2f2f2', 0.5), rot=(math.pi / 2, 0, math.pi), parent=torso, coll=C)
    if sp.get('backpack'):
        obj('rbox', (0.34, 0.2, 0.42), (0, -0.22, 0.3), M('sac', sp['backpack'], 0.7), parent=torso, coll=C)
    if sp.get('scarf'):
        obj('rbox', (0.3, 0.3, 0.1), (0, 0, 0.6), M('echarpe', sp['scarf'], 0.9), parent=torso, coll=C)
    for s, k in ((-1, 'armL'), (1, 'armR')):
        ap = empty(k, (s * (tw / 2 + 0.07), 0, 0.53), parent=torso, coll=C); P[k] = ap
        obj('rbox', (0.13, 0.14, 0.6), (0, 0, -0.28), top, parent=ap, coll=C)
        if sp.get('vest'): pass
        hand = M('gant', sp['gloves'], 0.6) if sp.get('gloves') else skin
        obj('sph', (0.11, 0.11, 0.12), (0, 0, -0.6), hand, parent=ap, coll=C)
        if sp.get('armor'):
            obj('sph', (0.2, 0.22, 0.16), (0, 0, 0.0), M('epaule', '#0e1116', 0.4), parent=ap, coll=C)
            obj('rbox', (0.15, 0.16, 0.22), (0, 0, -0.4), M('coude', '#0e1116', 0.4), parent=ap, coll=C)
        P[k + 'hand'] = (0, 0, -0.6)
    head = empty('tete', (0, 0, 0.64), parent=torso, coll=C); P['head'] = head
    obj('cyl', (0.1, 0.1, 0.1), (0, 0, 0.02), skin, parent=head, coll=C)
    obj('sph', (0.24, 0.25, 0.28), (0, 0, 0.17), skin, parent=head, coll=C)
    eye = M('oeil', '#151515', 0.2)
    if not sp.get('helmet'):
        for s in (-1, 1): obj('sph', (0.035, 0.02, 0.045), (s * 0.05, 0.118, 0.19), eye, parent=head, coll=C)
        obj('sph', (0.04, 0.04, 0.05), (0, 0.125, 0.15), skin, parent=head, coll=C)
        hair = M('cheveux', sp.get('hair', '#2a1d14'), 0.7)
        hs = sp.get('hairstyle', 'short')
        if hs == 'short': obj('hsph', (0.26, 0.27, 0.22), (0, -0.01, 0.2), hair, parent=head, coll=C)
        elif hs == 'long':
            obj('hsph', (0.27, 0.28, 0.24), (0, -0.01, 0.2), hair, parent=head, coll=C)
            obj('rbox', (0.26, 0.1, 0.3), (0, -0.1, 0.06), hair, parent=head, coll=C)
        elif hs == 'cap':
            c = M('casquette', sp.get('cap', '#c0392b'), 0.7)
            obj('hsph', (0.27, 0.28, 0.2), (0, -0.01, 0.22), c, parent=head, coll=C)
            obj('cube', (0.2, 0.14, 0.02), (0, 0.15, 0.24), c, parent=head, coll=C)
        elif hs == 'beanie':
            obj('hsph', (0.27, 0.28, 0.27), (0, 0, 0.2), M('bonnet', sp.get('cap', '#2e5c8a'), 0.95), parent=head, coll=C)
        elif hs == 'hood':       # black bloc : capuche + masque
            hd = M('capuche', '#121212', 0.85)
            obj('sph', (0.31, 0.31, 0.34), (0, -0.03, 0.18), hd, parent=head, coll=C)
            obj('rbox', (0.22, 0.06, 0.12), (0, 0.11, 0.12), M('masque', '#0a0a0a', 0.9), parent=head, coll=C)
            for s in (-1, 1): obj('sph', (0.035, 0.02, 0.045), (s * 0.05, 0.135, 0.2), eye, parent=head, coll=C)
    else:
        hm = M('casque', sp['helmet'], 0.22, coat=0.8)
        obj('sph', (0.38, 0.4, 0.36), (0, -0.01, 0.21), hm, parent=head, coll=C)
        obj('rbox', (0.38, 0.08, 0.24), (0, -0.17, 0.04), M('couvrenuque', '#14181f', 0.7), parent=head, coll=C)
        obj('cube', (0.34, 0.025, 0.22), (0, 0.2, 0.12), mat('visiere', '#b9d3ea', 0.03, trans=0.7, spec=0.95, coat=1.0), rot=(math.radians(-12), 0, 0), parent=head, coll=C)
        obj('cube', (0.36, 0.05, 0.04), (0, 0.19, 0.25), M('rail', '#0c0f16', 0.4), parent=head, coll=C)
        if sp.get('helmet_band'):
            obj('cube', (0.382, 0.402, 0.05), (0, -0.01, 0.3), M('bande', sp['helmet_band'], 0.4), parent=head, coll=C)
    return P

def add_shield(P, coll=None):
    C = coll or bpy.context.scene.collection
    sh = empty('bouclier', (-0.05, 0.36, 0.0), parent=P['torso'], coll=C)
    clear = mat('polycarbonate', '#d6e8f7', 0.02, trans=0.72, spec=1.0, coat=1.0)
    obj('cube', (0.72, 0.025, 1.22), (0, 0, 0.1), clear, parent=sh, coll=C)
    rim = mat('cadre', '#11141a', 0.35, 0.5)
    for (sx, sz, x, z) in [(0.74, 0.04, 0, 0.72), (0.74, 0.04, 0, -0.52), (0.04, 1.22, -0.36, 0.1), (0.04, 1.22, 0.36, 0.1)]:
        obj('cube', (sx, 0.04, sz), (x, 0, z), rim, parent=sh, coll=C)
    obj('cube', (0.025, 0.03, 1.1), (-0.22, -0.02, 0.12), mat('reflet', '#ffffff', 0.05, emit=('#ffffff', 0.8)), parent=sh, coll=C)   # reflet brillant
    text('GENDARMERIE', 0.075, (0, 0.016, 0.42), mat('txtshield', '#f5f5f5', 0.5), rot=(math.pi / 2, 0, math.pi), parent=sh, coll=C)
    P['shield'] = sh

def add_baton(P, coll=None):
    C = coll or bpy.context.scene.collection
    obj('cyl', (0.04, 0.04, 0.6), (0.0, 0.05, -0.75), mat('tonfa', '#0c0c0c', 0.4), rot=(math.radians(15), 0, 0), parent=P['armR'], coll=C)

def add_launcher(P, coll=None):
    C = coll or bpy.context.scene.collection
    g = empty('lanceur', (0.05, 0.25, 0.32), parent=P['torso'], coll=C)
    blk = mat('lanceurnoir', '#111214', 0.35, 0.5)
    obj('cyl', (0.09, 0.09, 0.75), (0, 0.15, 0), blk, rot=(math.radians(-90), 0, 0), parent=g, coll=C)
    obj('rbox', (0.07, 0.3, 0.14), (0, -0.25, -0.05), blk, parent=g, coll=C)
    obj('cyl', (0.11, 0.11, 0.08), (0, 0.5, 0), mat('bouche', '#3d5f1f', 0.5), rot=(math.radians(-90), 0, 0), parent=g, coll=C)
    g.rotation_euler = (math.radians(35), 0, 0)
    P['launcher'] = g

def add_sign(P, coll=None):
    """Pancarte vierge (le slogan est écrit par le jeu)."""
    C = coll or bpy.context.scene.collection
    sg = empty('pancarte', (0, 0.12, 0.95), parent=P['torso'], coll=C)
    obj('cyl', (0.04, 0.04, 1.1), (0, 0, 0.05), mat('baton', '#7a5530', 0.8), parent=sg, coll=C)
    board = obj('cube', (0.95, 0.025, 0.5), (0, 0.03, 0.6), mat('carton', '#f4efe2', 0.85), parent=sg, coll=C)
    obj('cube', (0.98, 0.02, 0.53), (0, 0.015, 0.6), mat('bordcarton', '#b8a47e', 0.9), parent=sg, coll=C)
    P['sign'] = sg; P['board'] = board

def add_flag(P, coll=None):
    C = coll or bpy.context.scene.collection
    fg = empty('drapeau', (0.0, 0.0, -0.62), parent=P['armR'], coll=C)
    obj('cyl', (0.03, 0.03, 1.9), (0, 0, 0.75), mat('hampe', '#6b4a2a', 0.7), parent=fg, coll=C)
    P['flagparts'] = []
    for i, c in enumerate(['#1f3b8f', '#f2f2f2', '#d42a2a']):
        o = obj('cube', (0.02, 0.3, 0.55), (0.0, -0.15 - i * 0.3, 1.4), mat('drap' + c, c, 0.85), parent=fg, coll=C)
        P['flagparts'].append(o)
    P['flag'] = fg

def collection_bbox_screen(objs):
    xs, ys = [], []
    for o in objs:
        if o.type not in ('MESH', 'FONT'): continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c); sx, sy, _ = project(w)
            xs.append(sx); ys.append(sy)
    return min(xs), min(ys), max(xs), max(ys)
