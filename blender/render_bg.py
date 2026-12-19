"""Rendu du décor (image de fond) et du calque des camions."""
import sys, math, bpy
sys.path.insert(0, __import__('os').path.dirname(__file__))
import lib
args = dict(a.split('=') for a in sys.argv[sys.argv.index('--') + 1:]) if '--' in sys.argv else {}
pct, samples, out = int(args.get('pct', 100)), int(args.get('samples', 64)), args.get('out', '../assets')
TRUCKS = [(-5.5, -3.6, 'B1'), (5.5, -3.6, 'B2')]
sc = lib.reset()
sc.render.resolution_percentage = pct
sc.cycles.samples = samples
city = lib.build_city()
TC = bpy.data.collections.new('camions'); sc.collection.children.link(TC)
for (x, y, lab) in TRUCKS: lib.build_truck(x, y, TC, lab)
if args.get('people'):
    import sprites
    sprites.place_preview(sc)
sc.render.film_transparent = False
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.render.filepath = out + '/bg.png'
bpy.ops.render.render(write_still=True)
if args.get('trucks', '1') == '1':
    # calque des camions seuls, sur fond transparent, pour passer devant les personnages
    for o in city.all_objects: o.visible_camera = False
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.filepath = out + '/trucks.png'
    bpy.ops.render.render(write_still=True)
print('OK')
