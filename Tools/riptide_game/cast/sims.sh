# sims.sh WHO cloth cloth ... : each cloth settles in its own process, two at a time
cd /tmp/claude-0/s/971233067352/scratchpad/game; w=$1; shift; printf '%s\n' "$@" | xargs -P 2 -I{} sh -c "timeout 900 ../bpyenv/bin/python cast/bind.py $w sim={} only=cloth > $w/log_sim_{} 2>&1"; echo ALL >> $w/log_sims
