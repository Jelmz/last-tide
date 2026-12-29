# sheet.sh out.png "who:yaw:zoom:height ..." [w h]
O=$1; S="$2"; W=${3:-560}; H=${4:-760}; i=0; L=""; for q in $S; do IFS=: read c y z m <<< "$q"; timeout 100 v/bin/python wear.py $c view out/_s$i.png $y $z $m $W $H 2>&1 | grep -E "Error|line [0-9]|tris"; L="$L out/_s$i.png"; i=$((i+1)); done
v/bin/python - $O $L <<'P'
import sys; from PIL import Image
im=[Image.open(f).convert('RGB') for f in sys.argv[2:]]; w,h=im[0].size; n=min(4,len(im)); s=Image.new('RGB',(w*n,h*((len(im)+n-1)//n))); [s.paste(x,(i%n*w,i//n*h)) for i,x in enumerate(im)]; s.save(sys.argv[1])
P
