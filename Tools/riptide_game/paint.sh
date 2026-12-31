cd /tmp/claude-0/s/971233067352/scratchpad/game/rt; P=../../bpyenv/bin/python; (timeout 900 $P bake.py size=4096 pass=$1; $P ../maps.py mill; $P write.py; echo FIN) > log_bake 2>&1
