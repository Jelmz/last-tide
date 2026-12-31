# go.sh SIZE AO : unwrap, paint, assemble
cd /tmp/claude-0/s/971233067352/scratchpad/game/rt; P=../../bpyenv/bin/python; rm -f log_bake; (timeout 200 $P low.py > log_low 2>&1; timeout 200 $P bake.py unwrap=only; timeout 1500 $P bake.py size=$1 ao=$2; $P -I ../maps.py mill; $P write.py; echo FIN) > log_bake 2>&1
