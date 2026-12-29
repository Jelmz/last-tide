# icons.sh [samples] [names...]: every icon, three at a time
N=${1:-24}; shift; K="${@:-whirl slice vault lamp puddle bomb spout storm levi geyser tele}"
for k in $K; do echo $k; done | xargs -P 3 -I{} sh -c "timeout 170 v/bin/python icon2.py {} $PWD/out/n_{}.png $N > out/n_{}.log 2>&1 && v/bin/python finish.py out/n_{}.exr out/n_{}.png 1.05 >> out/n_{}.log 2>&1 || echo FAIL {}"
v/bin/python - <<'P'
from PIL import Image
K='whirl slice vault lamp puddle bomb spout storm levi geyser tele'.split(); s=Image.new('RGB',(256*6,512))
for i,k in enumerate(K): s.paste(Image.open('out/n_%s.png'%k).convert('RGB'),(i%6*256,i//6*256))
s.save('out/icons.png')
P
