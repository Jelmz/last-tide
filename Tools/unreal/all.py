"""Runs several of these scripts in one start of the editor: -steps=bring_in,look,island (the others read their own -only=)."""
import unreal
line = unreal.SystemLibrary.get_command_line()
for s in line.split('-steps=')[-1].split()[0].strip('"').split(','):
    f = 'C:/Lasttideunreal/LastTide/Tools/unreal/%s.py' % s; unreal.log('LT ---- ' + s); exec(compile(open(f, encoding='utf-8').read(), f, 'exec'), {'__name__': '__main__', '__file__': f})
