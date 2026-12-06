extends Control

const Backend = preload("res://scripts/backend.gd")
const Model = preload("res://scripts/room_model.gd")
const COLORS := [Color("#e6a6ab"),Color("#a4c4a5"),Color("#a3bad9")]
var api = Backend.new()
var model = Model.new()
var status: Label
var invite: LineEdit
var url: LineEdit
var key: LineEdit
var sound: HSlider
var pos := Vector2(0.3,0.5)
var outfit := 0
var paused := false
var connected := false
var dirty := false
var elapsed := 0.0
var local_mode := true
var room_area := Rect2(32,360,476,340)
var drag := false

func _ready() -> void:
	add_child(api)
	var box := VBoxContainer.new()
	box.position = Vector2(32,24)
	box.size = Vector2(476,320)
	add_child(box)
	var title := Label.new()
	title.text = "SPA DAY  /  A quiet room"
	title.add_theme_font_size_override("font_size",28)
	box.add_child(title)
	status = Label.new()
	status.text = "Local preview • no connection needed"
	status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(status)
	url = field(box,"Supabase URL (owner setup)")
	key = field(box,"Publishable key",true)
	invite = field(box,"Invite code (blank creates room)")
	var row := HBoxContainer.new()
	box.add_child(row)
	button(row,"Enter / create",enter_room)
	button(row,"Retry / resume",resume_room)
	button(row,"Local",go_local)
	var bottom := VBoxContainer.new()
	bottom.position = Vector2(32,720)
	bottom.size = Vector2(476,220)
	add_child(bottom)
	var outfits := HBoxContainer.new()
	bottom.add_child(outfits)
	button(outfits,"Rose",func(): choose(0))
	button(outfits,"Sage",func(): choose(1))
	button(outfits,"Ocean",func(): choose(2))
	var controls := HBoxContainer.new()
	bottom.add_child(controls)
	button(controls,"Pause / resume",toggle_pause)
	var label := Label.new()
	label.text = "Sound"
	controls.add_child(label)
	sound = HSlider.new()
	sound.min_value = 0
	sound.max_value = 1
	sound.step = 0.05
	sound.value = 0.5
	sound.custom_minimum_size = Vector2(145,56)
	sound.value_changed.connect(func(v): AudioServer.set_bus_volume_db(0,linear_to_db(maxf(v,0.0001))))
	controls.add_child(sound)
	var hint := Label.new()
	hint.text = "Tap or drag on the rug • Choose an outfit\nNo timers. Take a break anytime."
	bottom.add_child(hint)
	go_local()

func field(parent: Node, placeholder: String, hidden := false) -> LineEdit:
	var f := LineEdit.new()
	f.placeholder_text = placeholder
	f.secret = hidden
	f.custom_minimum_size.y = 48
	parent.add_child(f)
	return f

func button(parent: Node, caption: String, action: Callable) -> void:
	var b := Button.new()
	b.text = caption
	b.custom_minimum_size.y = 56
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.pressed.connect(action)
	parent.add_child(b)

func go_local() -> void:
	if api.busy:
		return
	local_mode = true
	connected = false
	if FileAccess.file_exists("user://local_progress.json"):
		var saved = JSON.parse_string(FileAccess.get_file_as_string("user://local_progress.json"))
		if saved is Dictionary:
			outfit = clampi(saved.get("outfit",0),0,2)
			pos = Vector2(saved.get("x",0.3),saved.get("y",0.5))
	status.text = "Local preview • two generic characters"
	queue_redraw()

func enter_room() -> void:
	if api.busy:
		return
	api.busy = true
	api.configure(url.text,key.text)
	local_mode = false
	connected = false
	status.text = "Connecting…"
	if await api.enter(invite.text.strip_edges()):
		invite.text = api.room
		connected = true
		dirty = false
		await sync_room()
	else:
		status.text = "Unavailable • check setup and retry"
	api.busy = false

func resume_room() -> void:
	if api.busy:
		return
	api.busy = true
	api.configure(url.text,key.text)
	local_mode = false
	connected = false
	status.text = "Reconnecting…"
	if await api.authenticate() and not api.room.is_empty():
		connected = true
		invite.text = api.room
		await sync_room()
	else:
		status.text = "Unavailable • enter or retry"
	api.busy = false

func sync_room() -> void:
	if dirty:
		var sent_pos := pos
		var sent_outfit := outfit
		if not await api.update_state(sent_outfit,sent_pos):
			connected = false
			status.text = "Unavailable • retry to reconnect"
			return
		dirty = pos != sent_pos or outfit != sent_outfit
	var rows = await api.snapshot()
	if not rows is Array or rows.is_empty():
		connected = false
		status.text = "Unavailable • retry to reconnect"
		return
	model.apply_snapshot(rows,api.uid)
	if not dirty and model.players.has(api.uid):
		var me = model.players[api.uid]
		pos = Vector2(me.x,me.y)
		outfit = me.outfit
	status.text = "Private room • " + str(rows.size()) + "/2 present"
	queue_redraw()

func _process(delta: float) -> void:
	elapsed += delta
	if elapsed >= 1.0 and connected and not api.busy and not paused:
		elapsed = 0
		api.busy = true
		await sync_room()
		api.busy = false

func save_local() -> void:
	if local_mode:
		var f := FileAccess.open("user://local_progress.json",FileAccess.WRITE)
		if f:
			f.store_string(JSON.stringify({"outfit":outfit,"x":pos.x,"y":pos.y}))

func choose(index: int) -> void:
	if paused:
		return
	outfit = index
	dirty = not local_mode
	save_local()
	queue_redraw()

func toggle_pause() -> void:
	paused = not paused
	status.text = "Paused • resume whenever ready" if paused else "Ready • take your time"
	queue_redraw()

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		save_local()
		paused = true
		if is_instance_valid(status):
			status.text = "Paused • welcome back whenever ready"
	elif what == NOTIFICATION_APPLICATION_FOCUS_IN and is_instance_valid(status):
		queue_redraw()

func _input(event: InputEvent) -> void:
	if paused:
		return
	if event is InputEventScreenTouch or event is InputEventMouseButton:
		if event is InputEventMouseButton and event.button_index != MOUSE_BUTTON_LEFT:
			return
		drag = event.pressed and room_area.has_point(event.position)
		if drag:
			move_to(event.position)
	elif (event is InputEventScreenDrag or event is InputEventMouseMotion) and drag:
		move_to(event.position)

func move_to(point: Vector2) -> void:
	pos = ((point - room_area.position) / room_area.size).clamp(Vector2(0.08,0.15),Vector2(0.92,0.85))
	dirty = not local_mode
	save_local()
	queue_redraw()

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO,size),Color("#233b3d"))
	draw_style_box(panel(Color("#d8bd9c"),24),room_area)
	draw_style_box(panel(Color("#f5e5cf"),80),Rect2(64,400,412,260))
	draw_style_box(panel(Color("#b6c8b6"),24),Rect2(48,374,120,52))
	draw_style_box(panel(Color("#b6c8b6"),24),Rect2(372,374,120,52))
	draw_string(ThemeDB.fallback_font,Vector2(56,397),"REST",HORIZONTAL_ALIGNMENT_LEFT,-1,17,Color("#233b3d"))
	draw_string(ThemeDB.fallback_font,Vector2(390,397),"TEA",HORIZONTAL_ALIGNMENT_LEFT,-1,17,Color("#233b3d"))
	if local_mode:
		avatar(Vector2(0.72,0.48),1,"Guest")
	else:
		for who in model.players:
			if who != api.uid:
				var peer = model.players[who]
				avatar(Vector2(peer.x,peer.y),peer.outfit,"Guest")
	avatar(pos,outfit,"You")

func panel(color: Color, radius: int) -> StyleBoxFlat:
	var p := StyleBoxFlat.new()
	p.bg_color = color
	p.set_corner_radius_all(radius)
	return p

func avatar(at: Vector2, style: int, caption: String) -> void:
	var center := room_area.position + at * room_area.size
	draw_circle(center+Vector2(0,40),36,Color("#ceb8a0"))
	draw_style_box(panel(COLORS[clampi(style,0,2)],18),Rect2(center-Vector2(27,6),Vector2(54,66)))
	draw_circle(center-Vector2(0,23),22,Color("#b98767"))
	draw_circle(center-Vector2(8,25),2,Color("#233b3d"))
	draw_circle(center-Vector2(-8,25),2,Color("#233b3d"))
	draw_string(ThemeDB.fallback_font,center+Vector2(-22,83),caption,HORIZONTAL_ALIGNMENT_LEFT,-1,17,Color("#233b3d"))
