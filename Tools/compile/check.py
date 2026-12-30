"""Lets a compiler read every file of the game without Unreal, against the stand-ins in inc/Unreal.h.   python3 Tools/compile/check.py <scratch folder> [file ...]
It finds wrong names, wrong arguments and lost lines. It cannot promise that Unreal agrees."""
import concurrent.futures as cf, glob, os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(HERE + '/../..'); B = os.path.abspath(sys.argv[1]); shutil.rmtree(B, ignore_errors=True); os.makedirs(B + '/fake')
shutil.copytree(ROOT + '/Source/LastTide', B + '/src'); files = [B + '/src/Game/' + f for f in sys.argv[2:]] or sorted(glob.glob(B + '/src/Game/*.cpp'))
for f in glob.glob(B + '/src/Game/*'):
    s = open(f, encoding='utf-8').read()
    for i in re.findall(r'#include "([^"]+)"', s) + re.findall(r'#include "([^"]+)"', open(HERE + '/inc/Unreal.h').read()):
        if i.startswith(('Lt', '..')): continue
        p = B + '/fake/' + i; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write('#include "Unreal.h"\n')
    s = s.replace('FString::Printf(', 'LtPrintf(').replace('Super::', 'AActor::' if 'LtMirror' in f else 'APlayerController::')
    s = re.sub(r'#include "\w+\.generated\.h"\n', '\n', s); s = re.sub(r'SetAnimInstanceClass\(ULtBody::StaticClass\(\)\)', 'SetAnimInstanceClass([]() -> UAnimInstance* { return new ULtBody(); })', s); open(f, 'w', encoding='utf-8').write(s)
def one(f): r = subprocess.run(['clang++', '-std=c++20', '-c', '-O0', '-o', B + '/' + os.path.basename(f)[:-4] + '.o', '-Wno-everything', '-Werror=format', '-Werror=return-type', '-Werror=uninitialized', '-Werror=sometimes-uninitialized', '-Wshadow-all', '-ferror-limit=40', '-DPLATFORM_WINDOWS=0', '-I' + B + '/fake', '-I' + HERE + '/inc', f], capture_output=True, text=True); return f, r.returncode, r.stderr
bad = 0
for f in sorted(glob.glob(ROOT + '/Source/LastTide/Game/*.cpp')): # Unreal wants the form of a text written out in the call itself, which the stand-ins do not mind
    for n, l in enumerate(open(f, encoding='utf-8'), 1):
        if re.search(r'(FString::Printf|LT_SAY)\((?!TEXT\(|\w+, TEXT\()', l) and '#define' not in l: bad += 1; print('%s:%d: the form of this text has to be written out in the call' % (os.path.basename(f), n))
with cf.ThreadPoolExecutor(4) as ex:
    for f, code, err in ex.map(one, files):
        e = [l.replace(B + '/src/', '') for l in err.split('\n') if ' error: ' in l]; print('%-14s %s' % (os.path.basename(f), 'reads well' if not code else '%d mistakes' % len(e))); bad += bool(code); print('\n'.join('   ' + l[:230] for l in e[:60]), end='\n' if e else '')
        w = sorted({l.replace(B + '/src/', '') for l in err.split('\n') if 'shadows' in l and '/src/Game/' in l}); print('\n'.join('   hides another name: ' + l[:200] for l in w), end='\n' if w else '')
if not sys.argv[2:] and not bad: # is everything that is promised also written?
    for f, code, err in map(one, glob.glob(B + '/src/Rules/*.cpp')): bad += bool(code); print(err[:400] if code else '', end='')
    names = lambda flag: set(re.findall(r'^(?:\S+ )? *[A-Za-z] (.+)$', subprocess.run(['nm', '-C', flag] + glob.glob(B + '/*.o'), capture_output=True, text=True).stdout, re.M))
    lost = sorted(n for n in names('--undefined-only') - names('--defined-only') if re.match(r'(ALt|ULt|FLt|SLt|Lt|lt::|vtable for (ALt|ULt|FLt|SLt))', n) and not re.match(r'(LtLogged|LtPrintf|LoadObject)', n)); print('\n'.join('   promised but never written: ' + n for n in lost) or 'everything promised is written'); bad += len(lost)
sys.exit(bad != 0)
