extends Node

var base := ""
var key := ""
var token := ""
var refresh := ""
var uid := ""
var room := ""
var busy := false
var error := ""
const SAVE := "user://session.json"

func configure(url: String, publishable: String) -> void:
	base = url.strip_edges().trim_suffix("/")
	key = publishable.strip_edges()
	if FileAccess.file_exists(SAVE):
		var s = JSON.parse_string(FileAccess.get_file_as_string(SAVE))
		if s is Dictionary and s.get("base") == base:
			refresh = s.get("refresh", "")
			room = s.get("room", "")

func call_api(path: String, method: int, body = null) -> Variant:
	error = ""
	var req := HTTPRequest.new()
	add_child(req)
	req.timeout = 12
	var headers := PackedStringArray(["apikey: " + key, "Content-Type: application/json"])
	if not token.is_empty():
		headers.append("Authorization: Bearer " + token)
	var sent := req.request(base + path, headers, method, "" if body == null else JSON.stringify(body))
	if sent != OK:
		req.queue_free()
		error = "Connection unavailable"
		return null
	var response = await req.request_completed
	req.queue_free()
	if response[0] != HTTPRequest.RESULT_SUCCESS or response[1] < 200 or response[1] >= 300:
		error = "Room unavailable. Please retry."
		return null
	var raw: String = response[3].get_string_from_utf8()
	return true if raw.is_empty() else JSON.parse_string(raw)

func authenticate() -> bool:
	token = ""
	var data
	if not refresh.is_empty():
		data = await call_api("/auth/v1/token?grant_type=refresh_token", HTTPClient.METHOD_POST, {"refresh_token":refresh})
	else:
		data = await call_api("/auth/v1/signup", HTTPClient.METHOD_POST, {})
	if not data is Dictionary or not data.has("access_token"):
		return false
	token = data.access_token
	refresh = data.refresh_token
	uid = data.user.id
	save()
	return true

func save() -> void:
	var file := FileAccess.open(SAVE, FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify({"base":base,"refresh":refresh,"room":room}))

func enter(invite: String) -> bool:
	if not await authenticate():
		return false
	var created = await call_api("/rest/v1/rpc/create_room" if invite.is_empty() else "/rest/v1/rpc/join_room", HTTPClient.METHOD_POST, {} if invite.is_empty() else {"target":invite})
	if not created is String:
		return false
	room = created
	save()
	return true

func snapshot() -> Variant:
	return await call_api("/rest/v1/room_members?room_id=eq." + room.uri_encode() + "&select=user_id,outfit,x,y", HTTPClient.METHOD_GET)

func update_state(outfit: int, pos: Vector2) -> bool:
	var result = await call_api("/rest/v1/room_members?room_id=eq." + room.uri_encode() + "&user_id=eq." + uid.uri_encode(), HTTPClient.METHOD_PATCH, {"outfit":outfit,"x":pos.x,"y":pos.y})
	return result != null
