extends SceneTree
# Screenshots without a person: godot --path . -s tools/shot.gd -- OUT.png FRAMES [key=value ...]
# mode=menu|practice cls=wright q=Low|Medium|High|Ultra at=x,y do="gdscript expression on main" every=N
var a: PackedStringArray
var m
var t := 0
var o := {"mode": "menu", "q": "High"}
func _initialize() -> void:
	a = OS.get_cmdline_user_args()
	for s in a.slice(2): o[s.get_slice("=", 0)] = s.substr(s.find("=") + 1)
	seed(5)
	m = load("res://core/main.tscn").instantiate(); root.add_child.call_deferred(m)
func _process(_d: float) -> bool:
	t += 1
	if o.has("slow"): printerr(t, " ", Time.get_ticks_msec())
	# Only the last frames are drawn: software drawing takes seconds a frame. Needs --fixed-fps 60 so the match still runs at its own pace.
	root.disable_3d = not (o.has("tour") or t > int(a[1]) - int(o.get("draw", "5")) or (o.has("every") and t % int(o.every) > int(o.every) - int(o.get("draw", "5")) or o.has("every") and t % int(o.every) == 0))
	if m.local and t > 6 and o.has("arena"): m.local.m.units[0].hp = max(m.local.m.units[0].hp, 900.0)
	if t == 2:
		var P = load("res://ui/prefs.gd")
		P.d.preset = o.q; P.d.gfx = P.PRESETS[o.q].duplicate()
		for kv in o.get("gfx", "").split(",", false): P.d.gfx[kv.get_slice(":", 0)] = int(kv.get_slice(":", 1))
		m.apply_settings()
		if o.has("cls"): P.d.cls = o.cls; m.to_menu()
		if o.mode == "practice": m.start_local()
		if o.has("at") and m.local: var p: PackedStringArray = o.at.split(","); m.local.m.units[0].x = float(p[0]); m.local.m.units[0].y = float(p[1])
		if o.has("arena"): # everyone within arm's reach
			var c: PackedStringArray = o.arena.split(",")
			for i in 8:
				var u = m.local.m.units[i]; var an: float = i * 0.785
				u.x = float(c[0]) + cos(an) * 5.0 + (0.0 if i else -4.0); u.y = float(c[1]) + sin(an) * 5.0
			if o.has("levi"): m.local.m.pets.clear()
		if o.has("do"): var e := Expression.new(); e.parse(o.do); e.execute([], m)
		print("ready ", Time.get_ticks_msec())
	if o.has("tour") and t >= 4: # several places in one run, six frames each
		var q: PackedStringArray = o.tour.split(";"); var i := (t - 4) / 6; var k := (t - 4) % 6
		if k == 0 and i > 0: root.get_texture().get_image().save_png(a[0].replace(".png", "_%d.png" % (i - 1)))
		if i >= q.size(): print("shot ", Time.get_ticks_msec(), " video MB ", int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1e6), " objects ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME), " triangles ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), " draws ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)); return true
		if k == 0: var u = m.local.m.units[0]; u.x = float(q[i].get_slice(",", 0)); u.y = float(q[i].get_slice(",", 1)); m.pred = null
		return false
	if o.has("on") and t > 60 and t < int(a[1]) - 4: # stop at the frame where something of interest happens
		for e in m.latest.get("ev", []):
			if e[0] == o.on: print("at ", t, e); a[1] = str(t + int(o.get("after", "5"))); o.erase("on"); break
	if o.has("every") and t % int(o.every) == 0 and t < int(a[1]): root.get_texture().get_image().save_png(a[0].replace(".png", "_%03d.png" % t))
	if t == int(a[1]):
		root.get_texture().get_image().save_png(a[0]); print("shot ", Time.get_ticks_msec(), " video MB ", int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1e6), " objects ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME), " triangles ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), " draws ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)); return true
	return false
