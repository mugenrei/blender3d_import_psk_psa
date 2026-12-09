import bpy, sys, traceback
"""Smoke test on a real model: import PSK, combine with glTF, import PSA, export FBX.

  blender -b --factory-startup --python tests/smoke_test.py -- <repo> <mesh.psk> <mesh.gltf> <anim.psa> <anim2.psa> <out dir>
"""
import os
REPO, PSK, GLTF, PSA, PSA2, OUT = sys.argv[sys.argv.index("--")+1:][:6]
sys.path.insert(0, REPO)
import io_import_scene_unreal_psa_psk_280 as addon
addon.register()
bpy.ops.wm.read_factory_settings(use_empty=True); addon.register() if not hasattr(bpy.types.Scene,"pskpsa_import") else None
def step(name, fn):
    try: fn(); print("OK  ", name)
    except Exception:
        global _failed; _failed = "FAIL"; print("FAIL", name); traceback.print_exc(limit=2)
step("import psk", lambda: bpy.ops.import_scene.psk(filepath=PSK))
psk=[o for o in bpy.data.objects if o.type=='ARMATURE']
print("  objects", [(o.name,o.type) for o in bpy.data.objects])
if psk:
    a=psk[0]; m=[c for c in a.children if c.type=='MESH']
    if m: print("  mesh verts", len(m[0].data.vertices), "smooth", all(p.use_smooth for p in m[0].data.polygons), "custom normals", m[0].data.has_custom_normals)
    cols=getattr(a.data,"collections_all",None)
    print("  bone collections", [c.name for c in cols] if cols is not None else None, "colored", sum(b.color.palette!='DEFAULT' for b in a.data.bones) if hasattr(a.data.bones[0],"color") else None)
step("import gltf", lambda: bpy.ops.import_scene.gltf(filepath=GLTF))
arms=[o for o in bpy.data.objects if o.type=='ARMATURE']; print("  armatures", [o.name for o in arms])
def comb():
    for o in bpy.data.objects: o.select_set(o in arms)
    bpy.context.view_layer.objects.active=arms[0]
    r=bpy.ops.combine_psk_and_gltf.run_button(); assert len([o for o in bpy.data.objects if o.type=='ARMATURE'])==1, "still two armatures"
step("combine", comb)
def psa():
    a=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    for o in bpy.data.objects: o.select_set(o==a)
    bpy.context.view_layer.objects.active=a
    bpy.ops.import_scene.psa(filepath=PSA)
    act=bpy.data.actions[-1]; print("  action", act.name, act.frame_range[:], "fcurves", len(act.fcurves) if hasattr(act,"fcurves") else "n/a")
step("import psa (script, no directory)", psa)
def plays():
    a=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; sc=bpy.context.scene
    act=a.animation_data.action; assert act, "no action assigned"
    print("  slot", getattr(a.animation_data,"action_slot",None) and a.animation_data.action_slot.identifier)
    sc.frame_set(0); m0=[b.matrix.copy() for b in a.pose.bones]; sc.frame_set(int(act.frame_range[1]//2)); m1=[b.matrix.copy() for b in a.pose.bones]
    moved=sum((x.translation-y.translation).length>1e-4 or x.to_quaternion().rotation_difference(y.to_quaternion()).angle>1e-3 for x,y in zip(m0,m1))
    print("  bones moved mid-animation", moved, "of", len(m0)); assert moved>10
step("animation plays", plays)
def track():
    a=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    bpy.ops.import_scene.psa(filepath=PSA2, bActionsToTrack=True)
    st=[s for t in a.animation_data.nla_tracks for s in t.strips]; print("  strips", [(s.name, getattr(s,"action_slot",None) and s.action_slot.identifier) for s in st]); assert st
step("import psa to NLA track", track)
def fbx():
    a=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "smoke.blend"))
    for o in bpy.data.objects: o.select_set(o==a)
    bpy.context.view_layer.objects.active=a
    bpy.ops.export_as_fbx.run_button()
    out=[f for f in os.listdir(OUT) if f.endswith(".fbx")]; print("  fbx", out); assert out
step("export as fbx panel", fbx)
print("DONE", bpy.app.version_string)
if "FAIL" in globals().get("_failed", ""): sys.exit(1)
