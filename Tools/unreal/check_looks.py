"""Compiles every material in /Game/Look and lets the log say what is wrong with any of them.
UnrealEditor-Cmd LastTide.uproject /Game/Maps/Island -ExecCmds="py check_looks.py" -RenderOffscreen"""
import unreal
lib = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary; say = lambda *a: unreal.log('LT ' + ' '.join(str(x) for x in a))
line = unreal.SystemLibrary.get_command_line(); want = line.split('-looks=')[1].split()[0].split(',') if '-looks=' in line else None
todo = [p for p in lib.list_assets('/Game/Look', recursive=False) if isinstance(lib.load_asset(p), unreal.Material) and (not want or p.split('.')[-1] in want)]; state = dict(t=0, now=None, busy=False)
def tick(dt):
    state['t'] += 1
    if state['busy'] or state['t'] < 40: return
    state['busy'] = True # asking for the numbers runs this very function again while it waits
    if state['now']: m = state['now']; s = mel.get_statistics(m); say('checked', m.get_name(), 'pixel', s.num_pixel_shader_instructions, 'vertex', s.num_vertex_shader_instructions); state['now'] = None
    if not todo: unreal.unregister_slate_post_tick_callback(handle); say('finished'); unreal.SystemLibrary.quit_editor(); return
    state['now'] = lib.load_asset(todo.pop(0)); mel.recompile_material(state['now']); state['t'] = 0; state['busy'] = False
handle = unreal.register_slate_post_tick_callback(tick)
