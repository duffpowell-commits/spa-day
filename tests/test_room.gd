extends SceneTree
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var scene = load("res://room.tscn").instantiate()
	root.add_child(scene)
	await process_frame
	scene.choose(2)
	assert(scene.outfit == 2)
	scene.move_to(Vector2(270,530))
	assert(scene.pos.distance_to(Vector2(0.5,0.5)) < 0.01)
	scene.toggle_pause()
	scene.choose(1)
	assert(scene.outfit == 2)
	scene.toggle_pause()
	scene.choose(1)
	assert(scene.outfit == 1)
	scene._notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	assert(scene.paused)
	print("LOCAL ROOM PASS")
	quit()
