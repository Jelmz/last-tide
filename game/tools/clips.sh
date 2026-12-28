#!/bin/bash
# Films every skill for the main menu and makes game/art/clips/*.ogv. Run it again when a skill's look changes.
# GODOT=/path/to/godot tools/clips.sh [cls_skill ...]   Needs a display (xvfb-run will do), ffmpeg, and python3 with numpy and Pillow.
set -e; cd "$(dirname "$0")/.."; T=${SHOTS:-$(mktemp -d)}; mkdir -p "$T" art/clips
[ -n "$SHOTS" ] || "${GODOT:-godot}" --path . --resolution 854x480 --fixed-fps 30 -s tools/clips.gd -- "$T" "$@"
python3 - "$T" art/clips "$@" <<'P'
import sys, glob, os, subprocess, numpy as np
from PIL import Image
src, out, only = sys.argv[1], sys.argv[2], sys.argv[3:]; M = 7
for who in only or sorted({os.path.basename(f)[:-8] for f in glob.glob(src + '/*_000.png')}):
    F = [np.asarray(Image.open(f).convert('RGB')).astype(np.float32) for f in sorted(glob.glob(f'{src}/{who}_[0-9][0-9][0-9].png'))]; n = len(F) - M
    F = [F[n + i] + (F[i] - F[n + i]) * ((i + 1) / (M + 1)) if i < M else F[i] for i in range(n)] # the end melts into the beginning
    h, w = F[0].shape[:2]
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', '30', '-i', '-', '-an', '-c:v', 'libtheora', '-pix_fmt', 'yuv420p', '-q:v', '7', '-g', '30', f'{out}/{who}.ogv'], stdin=subprocess.PIPE)
    for f in F: p.stdin.write(f.round().clip(0, 255).astype(np.uint8).tobytes())
    p.stdin.close(); assert p.wait() == 0; print(who, n, 'frames', os.path.getsize(f'{out}/{who}.ogv') // 1024, 'KB')
P
