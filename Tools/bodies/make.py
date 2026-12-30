"""Moves the fighters' real bodies with the game's own code, without Unreal.   python3 Tools/bodies/make.py <build folder> <moves.bin from Tools/moves.py> [git version to compare with]"""
import os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(HERE + '/../..'); B = os.path.abspath(sys.argv[1])
def build(name, read):
    D = B + '/' + name; shutil.rmtree(D, ignore_errors=True); os.makedirs(D + '/Game'); os.makedirs(D + '/Rules')
    for f in ('LtFighter.h', 'LtFighter.cpp', 'LtBody.h', 'LtBody.cpp'):
        s = read('Source/LastTide/Game/' + f); s = re.sub(r'#include "\w+\.generated\.h"\n', '', s); s = s.replace('#include "LtPrefs.h"\n', 'struct FLtPrefs { static void Outlined(UMeshComponent*) {} };\n'); s = s.replace('SetAnimInstanceClass(ULtBody::StaticClass())', 'SetAnimInstanceClass([]() -> UAnimInstance* { return new ULtBody(); })').replace('::Cast<', 'Cast<').replace('Clip.Get()', 'Clip'); open(D + '/Game/' + f, 'w').write(s)
    for f in ('LtRules.h', 'LtRules.cpp', 'LtClient.h', 'LtClient.cpp', 'LtData.h', 'LtMelt.h'):
        try: open(D + '/Rules/' + f, 'w').write(read('Source/LastTide/Rules/' + f))
        except Exception: pass
    return subprocess.Popen(['clang++', '-std=c++20', '-O1', '-w', '-I' + HERE + '/inc', '-I' + D, HERE + '/main.cpp', D + '/Game/LtFighter.cpp', D + '/Game/LtBody.cpp', D + '/Rules/LtRules.cpp', '-o', D + '/bodies']), D + '/bodies'
jobs = [build('now', lambda p: open(ROOT + '/' + p, encoding='utf-8').read())]
if len(sys.argv) > 3: jobs.append(build('then', lambda p: subprocess.run(['git', '-C', ROOT, 'show', sys.argv[3] + ':' + p], capture_output=True, check=True, text=True).stdout))
bad = [p.wait() for p, _ in jobs]
for _, exe in reversed(jobs): print('----', exe.split('/')[-2], flush=True); bad.append(subprocess.run([exe, sys.argv[2]]).returncode)
sys.exit(bad[-1])
