cd /tmp/claude-0/s/293451339869/scratchpad/blender
for n in "crypt_0 2048 5" "crypt_1 2048 5" "graves 1024 6" "plaza 4096 4" "house_0 2048 5" "house_1 2048 5" "tower_0 2048 5" "tower_1 2048 5" "anchor 1024 6" "tree_0 1024 6" "tree_1 1024 6" "tree_2 1024 6" "street_lamp 1024 8" "chapel_0 4096 4" "chapel_1 4096 4"; do timeout 900 v/bin/python bake.py $n 2>&1 | grep -E "^BAKE|Error|line [0-9]"; done
echo ALLDONE
