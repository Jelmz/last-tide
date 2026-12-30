"""Gives every body a simpler twin for match distance, where a fighter is some 130 points tall and 150,000 triangles are wasted. Run after look.py.
UnrealEditor-Cmd LastTide.uproject -run=pythonscript -script=<this file>"""
import unreal
lib = unreal.EditorAssetLibrary
def say(*a): unreal.log('LT ' + ' '.join(str(x) for x in a))
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/Game'], True)
ed = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
for n, share in (('mill', .22), ('lamp', .24), ('sea', .20), ('fossil', .18), ('levi', .35), ('trap', .35)):
    a = lib.load_asset('/Game/Fighters/%s/%s/SkeletalMeshes/%s' % (n, n, n))
    if not a: say('NO BODY', n); continue
    was = ed.get_num_verts(a, 0); now = unreal.LtTools.simpler(a, share); slots = [str(m.get_editor_property('material_slot_name')) for m in a.get_editor_property('materials')]
    for lod in range(ed.get_lod_count(a)):
        for sec in range(ed.get_num_sections(a, lod)):
            try:
                if slots[ed.get_lod_material_slot(a, lod, sec)] == 'face': ed.set_section_cast_shadow(a, lod, sec, False)
            except Exception as e: say('SECTION', n, lod, sec, str(e)[:120])
    lib.save_loaded_asset(a, False); say('simpler', n, 'was', was, 'corners, now', ed.get_num_verts(a, 1), 'and', now, 'triangles', 'levels', ed.get_lod_count(a))
say('finished')
