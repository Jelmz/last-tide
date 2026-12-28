// Set for each thing separately. The slots are fixed because the outline pass shares them.
instance uniform vec4 team : source_color, instance_index(0) = vec4(0.1, 0.35, 1.0, 1.0);
instance uniform float hurt : instance_index(1) = 0.0;
instance uniform float flash : instance_index(2) = 0.0;
instance uniform float gone : instance_index(3) = 0.0; // 0 whole, 1 burnt away
instance uniform float charge : instance_index(4) = 0.0;
#include "res://shaders/cloth.gdshaderinc"
