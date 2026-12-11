extends Node2D
## First room: one fixed hand-placed room. Static layout lives in
## room.tscn; this script only drives behavior: 8-direction facing from
## the mouse aim or movement vector, WASD walking inside the room,
## torch flicker, skeleton idle bob, and the --shot capture.
##
## Angles: orthographic camera looking down at 30 degrees gives
## sin(30) = 1/2, exactly the 2:1 tiles (64x32 diamonds, tile edges at
## arctan(1/2) = 26.6 degrees to the horizontal).

const DIRS = ["right", "down-right", "down", "down-left",
		"left", "up-left", "up", "up-right"]
const TILE = 64.0
const ORIGIN = Vector2(560, 210)
const SPEED = 3.2  # tiles per second
const COLUMNS = [Vector2(2.5, 1.5), Vector2(11.5, 1.5)]

var logic_pos = Vector2(7.5, 5.5)
var facing = "down-right"
var moving = false
var shot_mode = false
var time = 0.0
var skel_a_base = Vector2.ZERO
var skel_b_base = Vector2.ZERO

@onready var gk: AnimatedSprite2D = $Gatekeeper
@onready var lantern: PointLight2D = $LanternLight
@onready var torch_lights = [$TorchLightL, $TorchLightR, $TorchLightW]
@onready var skel_a: Sprite2D = $SkeletonA
@onready var skel_b: Sprite2D = $SkeletonB


func _ready():
	shot_mode = "--shot" in OS.get_cmdline_user_args()
	skel_a_base = skel_a.position
	skel_b_base = skel_b.position
	_set_facing(facing)
	_update_gatekeeper()
	if shot_mode:
		_shot_sequence.call_deferred()


func _iso(p: Vector2) -> Vector2:
	return Vector2((p.x - p.y) * 0.5, (p.x + p.y) * 0.25)


func _nearest_dir(v: Vector2) -> String:
	var a = atan2(v.y, v.x)
	var idx = int(round(a / PI * 4.0)) % 8
	return DIRS[idx]


func _set_facing(d: String):
	facing = d
	var anim = ("walk_" if moving else "idle_") + facing
	if gk.animation != anim:
		gk.play(anim)


func _update_gatekeeper():
	gk.position = _iso(logic_pos * TILE) + ORIGIN
	lantern.position = gk.position + Vector2(18, -64)


func _process(delta):
	time += delta
	var mx = 0.0
	var my = 0.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		mx += 1.0
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		mx -= 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		my += 1.0
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		my -= 1.0
	var was_moving = moving
	moving = (mx != 0.0 or my != 0.0) and not shot_mode
	if moving:
		var dir = Vector2(mx, my).normalized()
		logic_pos += dir * SPEED * delta
		logic_pos.x = clampf(logic_pos.x, 1.0, 12.0)
		logic_pos.y = clampf(logic_pos.y, 1.0, 7.0)
		for c in COLUMNS:
			var d = logic_pos - c
			if d.length() < 0.55 and d.length() > 0.001:
				logic_pos = c + d.normalized() * 0.55
		_update_gatekeeper()
		# face the movement direction unless the mouse is aiming elsewhere
		_set_facing(_nearest_dir(_iso(dir)))
	if moving != was_moving:
		_set_facing(facing)
	# mouse aim faces the gatekeeper (skipped in shot mode: no mouse there,
	# so the default down-right facing stays for the screenshot)
	if not shot_mode:
		var to_mouse = get_global_mouse_position() - gk.position
		if to_mouse.length() > 40.0:
			_set_facing(_nearest_dir(to_mouse))
	# torch flicker: warm light breathing at two speeds per torch
	for i in torch_lights.size():
		var l = torch_lights[i]
		l.energy = 1.8 * (1.0 + 0.10 * sin(time * 11.0 + i * 2.1)
			+ 0.06 * sin(time * 23.0 + i * 4.7))
	lantern.energy = 1.6 * (1.0 + 0.08 * sin(time * 9.0)
		+ 0.05 * sin(time * 17.0))
	# skeletons idle-bob gently
	skel_a.position.y = skel_a_base.y + sin(time * 1.7) * 2.0
	skel_b.position.y = skel_b_base.y + sin(time * 1.7 + 2.0) * 2.0


func _shot_sequence():
	await get_tree().process_frame
	await get_tree().process_frame
	await get_tree().create_timer(0.8).timeout
	await _capture("room")
	print("[shot] DONE")
	get_tree().quit()


func _capture(shot_name: String):
	await get_tree().process_frame
	await get_tree().process_frame
	var img = get_viewport().get_texture().get_image()
	var d = DirAccess.open("res://")
	if d != null and not d.dir_exists("shots"):
		d.make_dir("shots")
	var path = "res://shots/" + shot_name + ".png"
	var err = img.save_png(path)
	print("[shot] ", shot_name, " -> ", path, " err=", err)
