# Re-export only the PA loudspeakers for UE with a larger cabinet (ue/CR3_PA_v2.fbx); stands and positions are unchanged.
# usage: Blender -b --python export_pa_ue.py -- [K]     K = cabinet scale about its centre (default 1.5: 0.45 x 0.45 x 0.72 m)
import sys, os, json, math, types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
for m in ("PIL", "PIL.Image", "PIL.ImageDraw", "PIL.ImageFilter"): sys.modules.setdefault(m, types.ModuleType(m))  # props imports PIL; pa_speaker does not use it
for m in ("Image", "ImageDraw", "ImageFilter"): setattr(sys.modules["PIL"], m, sys.modules["PIL." + m])
import bpy, bmesh
from mathutils import Vector
from hall import reset
import props as PR
K = float(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 1 else 1.5
HERE = os.path.dirname(os.path.abspath(__file__)); INFO = json.load(open(os.path.join(HERE, "scene.json")))
sc = reset()
for p in INFO["pa"]:
    before = set(bpy.data.objects); PR.pa_speaker(p, INFO["seats"]["C"]); c = Vector(p)
    for o in set(bpy.data.objects) - before:
        if o.name.startswith(("pa_cabinet", "pa_grille")): o.scale = (K, K, K); o.location = c + (o.location - c) * K
dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new(); mats = []
for o in list(bpy.data.objects):
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world)
    for m in me.materials:
        if m not in mats: mats.append(m)
    remap = [mats.index(m) for m in me.materials]
    for f in me.polygons: f.material_index = remap[f.material_index]
    bm.from_mesh(me); bpy.data.meshes.remove(me)
me = bpy.data.meshes.new("PA_Loudspeakers"); bm.to_mesh(me); bm.free()
for m in mats: me.materials.append(m)
ob = bpy.data.objects.new("PA_Loudspeakers", me); sc.collection.objects.link(ob)
bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
bpy.ops.export_scene.fbx(filepath=os.path.join(HERE, "ue", "CR3_PA_v2.fbx"), use_selection=True, object_types={'MESH'},
                         apply_scale_options='FBX_SCALE_ALL', path_mode='STRIP', mesh_smooth_type='FACE', add_leaf_bones=False)
lo = [min(v.co[i] for v in me.vertices) for i in range(3)]; hi = [max(v.co[i] for v in me.vertices) for i in range(3)]
print("PA K", K, "bounds m", [round(x, 3) for x in lo], [round(x, 3) for x in hi], flush=True)
