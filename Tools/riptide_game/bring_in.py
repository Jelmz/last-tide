"""Brings the remade fighters into Unreal and touches nothing else: night.py's own steps, narrowed to them.
UnrealEditor-Cmd LastTide.uproject -run=pythonscript -script=<this file> [-hero=mill,lamp] [-parts=bring,textures,masters,instances,dress]"""
import os, unreal
line = unreal.SystemLibrary.get_command_line()
def told(k, other): return line.split('-%s=' % k)[-1].split()[0].strip('"') if '-%s=' % k in line else other
HEROES = 'C:/Lasttideunreal/LastTide/Import/night/heroes/'
WHO = [w for w in told('hero', 'mill,lamp,sea,fossil').split(',') if os.path.exists(HEROES + 'hero_%s_orm.png' % w)]  # only those already remade
PARTS = told('parts', 'bring,textures,masters,instances,dress')
s = open('C:/Lasttideunreal/LastTide/Tools/unreal/night.py', encoding='utf8').read()
def swap(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a)
    s = s.replace(a, b)
swap("only = line.split('-night=')[-1].split()[0].strip('\"').split(',') if '-night=' in line else ['bring', 'textures', 'masters', 'instances', 'dress']", "only = %r" % PARTS.split(','))
swap("glob.glob(HERE + 'heroes/*.glb')", "[HERE + 'heroes/%%s.glb' %% w for w in %r]" % WHO)
swap("for f in sorted(glob.glob(HERE + '*.glb')):", "for f in []:")
swap("glob.glob(HERE + '*.jpg') + glob.glob(HERE + '*.png') + glob.glob(HERE + 'heroes/*.jpg') + glob.glob(HERE + 'heroes/*.png')", "[HERE + 'heroes/hero_%%s_%%s.png' %% (w, k) for w in %r for k in ('c', 'orm', 'n', 'k')]" % WHO)
swap("glob.glob(HERE + 'icons/*.png') + glob.glob(HERE + 'menu/*.png')", "[HERE + 'icons/card_%%s.png' %% w for w in %r]" % WHO)  # their portraits
swap("[shutil.copy(f, 'C:/Lasttideunreal/LastTide/Content/Cursors/') for f in glob.glob(HERE + 'cursors/*.png')]", "[]")
swap("UNLIT = dict(", """class Nothing:
    def __getattr__(s, k): return s
    def __call__(s, *a, **k): return s
Real = Mat
def Mat(name, **k): return Real(name, **k) if name == 'N_Forged' else Nothing()
UNLIT = dict(""")
swap("\ndef inst(name, master, nums={}, cols={}, texs={}):\n", "\ndef inst(name, master, nums={}, cols={}, texs={}):\n    if name not in %r: return\n" % ['H_' + w for w in WHO])
swap("lib.list_assets('/Game/Night', recursive=True)", "[]")
swap("lib.list_assets('/Game/Shapes', recursive=True)", "[]")
swap("lib.list_assets('/Game/Heroes', recursive=True)", "[a for w in %r for a in lib.list_assets('/Game/Heroes/' + w, recursive=True)]" % WHO)
swap("lib.list_assets('/Game/Fighters', recursive=True)", "[]")
exec(compile(s, 'night.py, narrowed', 'exec'), globals())
