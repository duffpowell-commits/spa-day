extends RefCounted

var players: Dictionary = {}
var local_id: String = ""

func apply_snapshot(rows: Array, uid: String) -> void:
	local_id = uid
	players.clear()
	for row in rows:
		players[str(row.user_id)] = row.duplicate()
