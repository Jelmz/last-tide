cd /tmp/claude-0/s/293451339869/scratchpad/blender

for j in cannon_01 gothic_statue wooden_barrels_01 rock_moss_set_02 wooden_crate_02 treasure_chest brass_candleholders namaqualand_boulder_03 coast_land_rocks_03:2048 coastal_cliff_02:2048 dead_tree_trunk_02 root_cluster_02 dry_branches_medium_01 small ship_0:2048 ship_1:2048 gore; do timeout 500 v/bin/python props.py $j 2>&1 | grep -E "PROP|Error|error|line [0-9]"; done; echo PROPSDONE
