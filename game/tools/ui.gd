extends SceneTree
# Works the menus with real key and mouse events, no picture: godot --headless --path . -s tools/ui.gd
var m
var t := 0
var bad := 0
var P
func ok(n: String, v: bool) -> void:
	print("ok - " if v else "FAILED - ", n)
	if not v: bad += 1
func key(k: int) -> void:
	for on in [true, false]: var e := InputEventKey.new(); e.physical_keycode = k; e.keycode = k; e.pressed = on; root.push_input(e, true)
func find(text: String, from: Node = null) -> Button:
	for b in (from if from else m.menu).find_children("*", "Button", true, false):
		if b.text == text and b.is_visible_in_tree(): return b
	return null
func click(b: Control) -> void:
	var p := b.get_global_rect().get_center(); var mo := InputEventMouseMotion.new(); mo.position = p; mo.global_position = p; root.push_input(mo, true)
	for on in [true, false]: var e := InputEventMouseButton.new(); e.button_index = MOUSE_BUTTON_LEFT; e.position = p; e.global_position = p; e.pressed = on; root.push_input(e, true)
func key_button(action: String) -> Button: # the button on the row that carries this label
	for l in m.menu.over.find_children("*", "Label", true, false):
		if l.text == action: return l.get_parent().find_children("*", "Button", false, false)[0]
	return null
func _initialize() -> void: root.size = Vector2i(1920, 1080); m = load("res://core/main.tscn").instantiate(); root.add_child.call_deferred(m)
func _process(_d: float) -> bool:
	t += 1
	if root.size.x < 1920: root.size = Vector2i(1920, 1080) # a headless window starts tiny
	if t == 4: # every skill in the menu has its film
		var none := []
		for c in m.Sim.CLASS_IDS: for s in m.Sim.CLASSES[c].skills: if not ResourceLoader.exists("res://art/clips/%s_%s.ogv" % [c, s.id]): none.append(c + "_" + s.id)
		ok("Every skill has a clip " + str(none), none.is_empty())
	match t:
		5: P = load("res://ui/prefs.gd"); P.d.keys = P.defaults().keys; click(find("Leaderboard"))
		6: # a made-up answer, so this needs no server
			ok("The leaderboard opens", m.menu.over != null and find("Refresh") != null); var list := Control.new(); var foot := Control.new(); m.menu.over.add_child(list); m.menu.over.add_child(foot)
			var r := {"rank": 1, "name": "Ann", "cls": "mill", "kills": 1234, "damage": 2747760, "rounds": 3, "you": false}; var you := r.duplicate(); you.rank = 72; you.name = "Me"; you.you = true
			m.menu.show_board({"ready": true, "top": [r], "me": you}, list, foot); var seen := (list.find_children("*", "Label", true, false) + foot.find_children("*", "Label", true, false)).map(func(l): return l.text)
			ok("It shows names, kills, damage and your own place", "Ann" in seen and "1,234" in seen and "2,747,760" in seen and "72" in seen and "Me" in seen); key(KEY_ESCAPE)
		7: ok("Esc closes the leaderboard", m.menu.over == null); click(find("Settings"))
		9: ok("Settings opens from the main menu", m.menu.over != null); key(KEY_ESCAPE)
		11: ok("Esc closes it", m.menu.over == null); click(find("Private room"))
		12: ok("Private room offers to make one or join one", find("Make a private room") != null and find("Join with code") != null); click(find("Join with code"))
		13: ok("It asks for a whole code first", m.ws == null and m.menu.over.find_children("*", "Label", true, false).any(func(l): return l.text == "Room codes are four letters.")); key(KEY_ESCAPE)
		14: ok("Esc closes that too", m.menu.over == null); P.d.cls = "mill"; click(find("Sea Channeler"))
		15: ok("A portrait picks the fighter", P.d.cls == "sea" and m.world.stage_f.cls == "sea"); click(find("Geyser"))
		16: ok("A skill's picture tells what it does", m.menu.pick_box.find_children("*", "Label", true, false).any(func(l): return l.text == "Geyser")); ok("and shows it being used", m.menu.clip.on and m.menu.clip.film.is_playing()); m.menu.pick("mill"); click(find("Practice room"))
		18: ok("The practice room opens: you and a dummy", m.screen == "play" and m.room and m.roster.size() == 2); key(KEY_ESCAPE)
		19: ok("Esc opens the menu with Resume, Settings, Leave and Exit", find("Resume") != null and find("Settings") != null and find("Leave to main menu") != null and find("Exit game") != null); click(find("Settings"))
		22: for c in m.menu.over.find_children("*", "TabContainer", true, false): c.current_tab = 1
		25: click(key_button("Right skill 2"))
		28: ok("It waits for a key", m.binding.is_valid()); key(KEY_G)
		32: ok("The new key is stored", P.d.keys.r1 == "k%d" % KEY_G); var b := key_button("Right skill 3"); click(b)
		36: # a mouse button this time
			for on in [true, false]: var e := InputEventMouseButton.new(); e.button_index = MOUSE_BUTTON_XBUTTON1; e.position = Vector2(20, 20); e.global_position = Vector2(20, 20); e.pressed = on; root.push_input(e, true)
		40: ok("Mouse buttons can be keys too: " + str(P.d.keys.r2), P.d.keys.r2 == "m8"); click(key_button("Right skill 4"))
		43: key(KEY_G)
		46: ok("A key has one job: the old one is cleared", P.d.keys.r3 == "k%d" % KEY_G and P.d.keys.r1 == ""); key(KEY_ESCAPE)
		49: ok("Esc goes back to the Esc menu", find("Resume") != null); key(KEY_ESCAPE)
		52: ok("and again to the match", m.menu.over == null and not m.paused); m.choose("right", 0); key(KEY_G)
		55: ok("The new key switches the skill", m.slots().right == 3); P.d.gfx = P.PRESETS.Low.duplicate(); P.d.preset = "Low"; P.save(); P.d = {}; P.load_all()
		56: ok("Settings survive a restart", P.d.preset == "Low" and P.d.keys.r3 == "k%d" % KEY_G); P.d.keys = P.defaults().keys; P.d.preset = "High"; P.d.gfx = P.PRESETS.High.duplicate(); P.save(); m.apply_settings(); key(KEY_ESCAPE)
		59: print("next line should be the end, by the Exit button. ", bad, " failed"); click(find("Exit game"))
		80: print("FAILED - Exit did not close the game"); return true
	return false
