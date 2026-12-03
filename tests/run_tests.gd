extends SceneTree

func _initialize() -> void:
	var model = load("res://scripts/room_model.gd")
	if model == null:
		printerr("FAIL: room model missing")
		quit(1)
		return
	var m = model.new()
	m.apply_snapshot([{"user_id":"a","outfit":1,"x":0.2,"y":0.4},{"user_id":"b","outfit":2,"x":0.8,"y":0.5}], "a")
	assert(m.players.size() == 2)
	assert(m.players["b"].outfit == 2)
	m.apply_snapshot([{"user_id":"a","outfit":2,"x":0.3,"y":0.4}], "a")
	assert(m.players.size() == 1)
	assert(m.players["a"].outfit == 2)
	print("ROOM MODEL PASS")
	quit()
