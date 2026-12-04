# Replace the PA loudspeaker mesh with CR3_PA_v2.fbx (larger cabinets, render/export_pa_ue.py); actor transform is kept.
import unreal, os
FBX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "CR3_PA_v2.fbx")
EAL = unreal.EditorAssetLibrary
ea = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
act = [a for a in ea.get_all_level_actors() if a.get_actor_label() == "PA_Loudspeakers"][0]
path = act.static_mesh_component.static_mesh.get_path_name().split(".")[0]
print("asset", path, "before", act.get_actor_bounds(False))
t = unreal.AssetImportTask()
t.set_editor_property("filename", FBX); t.set_editor_property("destination_path", path.rsplit("/", 1)[0]); t.set_editor_property("destination_name", path.rsplit("/", 1)[1])
t.set_editor_property("replace_existing", True); t.set_editor_property("automated", True); t.set_editor_property("save", True)
o = unreal.FbxImportUI()
o.set_editor_property("import_mesh", True); o.set_editor_property("import_as_skeletal", False); o.set_editor_property("import_materials", True)
o.set_editor_property("import_textures", False); o.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
o.static_mesh_import_data.set_editor_property("combine_meshes", True)
t.set_editor_property("options", o)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
print("imported", t.get_editor_property("imported_object_paths"))
print("after", act.get_actor_bounds(False), "scale", act.get_actor_scale3d(), "mats", [m.get_name() for m in act.static_mesh_component.get_materials()])
act.set_actor_scale3d(unreal.Vector(1, 1, 1))   # the new mesh is in centimetres: the actor must not scale it again
print("final", act.get_actor_bounds(False))
