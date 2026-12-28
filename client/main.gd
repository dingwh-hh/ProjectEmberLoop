extends Node2D
## Combat scene (docs/design/combat-loop.md, docs/design/enemy-hurt.md).
## Draws player / enemies / bullets and forwards input to Core's CombatLoop through CombatBridge.cs.
## Manual play: WASD or arrow keys move, auto fire at the nearest alive enemy, Esc quits.
## Headless autoplay: `--headless --path client -- --autoplay` runs a whole run without input,
## writes client/Logs/run.log and exits 0.

const TICK_SECONDS := 0.02
const SEED := 20261228
const ENEMY_DRAW_RADIUS := 18.0
const BULLET_RADIUS := 4.0
const PLAYER_DRAW_RADIUS := 10.0

var _bridge: Object
var _autoplay := false
var _accumulator := 0.0
var _finished := false
var _enemy_texture: Texture2D

func _ready() -> void:
	_autoplay = OS.get_cmdline_user_args().has("--autoplay")
	_enemy_texture = load("res://Art/Sprites/enemy_a_hit_01.png")
	_bridge = load("res://CombatBridge.cs").new()
	_bridge.call("InitWithSeed", SEED)
	if _autoplay:
		var summary: String = _bridge.call("RunAutoplayToEnd")
		print("autoplay %s" % summary)
		get_tree().quit(0)
		return
	get_window().size = Vector2i(int(_bridge.call("MapWidth")), int(_bridge.call("MapHeight")))
	print("controls: WASD / arrow keys move, auto fire, Esc quits")

func _process(delta: float) -> void:
	if _autoplay or _bridge == null:
		return
	if Input.is_key_pressed(KEY_ESCAPE):
		get_tree().quit(0)
		return
	if _finished:
		return
	_accumulator += delta
	var stepped := false
	while _accumulator >= TICK_SECONDS:
		_accumulator -= TICK_SECONDS
		var move := _read_input()
		_bridge.call("Step", move.x, move.y)
		stepped = true
		if bool(_bridge.call("IsFinished")):
			_finished = true
			var line: String = _bridge.call("WriteRunLog")
			print("run finished: %s result=%s kills=%d" % [line, str(_bridge.call("RunResultName")), int(_bridge.call("Kills"))])
			break
	if stepped:
		queue_redraw()

func _read_input() -> Vector2:
	var direction := Vector2.ZERO
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		direction.x -= 1.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		direction.x += 1.0
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		direction.y -= 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		direction.y += 1.0
	return direction.normalized() if direction.length_squared() > 0.0 else Vector2.ZERO

func _draw() -> void:
	if _bridge == null:
		return
	var map_size := Vector2(float(_bridge.call("MapWidth")), float(_bridge.call("MapHeight")))
	draw_rect(Rect2(Vector2.ZERO, map_size), Color(0.08, 0.09, 0.12))
	draw_rect(Rect2(Vector2.ZERO, map_size), Color(0.35, 0.38, 0.45), false, 2.0)

	var bullet_count := int(_bridge.call("BulletCount"))
	for i in bullet_count:
		var bullet_pos := Vector2(float(_bridge.call("BulletX", i)), float(_bridge.call("BulletY", i)))
		draw_circle(bullet_pos, BULLET_RADIUS, Color(1.0, 0.85, 0.3))

	var enemy_count := int(_bridge.call("EnemyCount"))
	for i in enemy_count:
		var pos := Vector2(float(_bridge.call("EnemyX", i)), float(_bridge.call("EnemyY", i)))
		var enemy_id := str(_bridge.call("EnemyId", i))
		var rect := Rect2(pos - Vector2(ENEMY_DRAW_RADIUS, ENEMY_DRAW_RADIUS), Vector2(ENEMY_DRAW_RADIUS, ENEMY_DRAW_RADIUS) * 2.0)
		var tint := Color(1.0, 1.0, 1.0)
		if enemy_id == "enemy.b":
			tint = Color(1.0, 0.72, 0.72)
		elif enemy_id == "enemy.c":
			tint = Color(0.72, 0.80, 1.0)
		if _enemy_texture != null:
			draw_texture_rect(_enemy_texture, rect, false, tint)
		else:
			draw_circle(pos, ENEMY_DRAW_RADIUS, tint)
		if bool(_bridge.call("EnemyFlashing", i)):
			# EH-1: whole-frame pure white cover while hitFlashRemainingMs > 0.
			draw_rect(rect, Color(1.0, 1.0, 1.0))
		var hp := int(_bridge.call("EnemyHp", i))
		var max_hp := int(_bridge.call("EnemyMaxHp", i))
		var bar_y := rect.position.y - 8.0
		draw_rect(Rect2(pos.x - ENEMY_DRAW_RADIUS, bar_y, ENEMY_DRAW_RADIUS * 2.0, 4.0), Color(0.15, 0.15, 0.15))
		if max_hp > 0:
			draw_rect(Rect2(pos.x - ENEMY_DRAW_RADIUS, bar_y, ENEMY_DRAW_RADIUS * 2.0 * float(hp) / float(max_hp), 4.0), Color(0.3, 0.9, 0.4))

	var player_pos := Vector2(float(_bridge.call("PlayerX")), float(_bridge.call("PlayerY")))
	var contact_radius := float(_bridge.call("ContactRadius"))
	draw_circle(player_pos, contact_radius, Color(0.25, 0.65, 1.0, 0.25))
	draw_circle(player_pos, PLAYER_DRAW_RADIUS, Color(0.35, 0.8, 1.0))

	var hud := "HP %d/%d  Kills %d/%d  %d ms" % [
		int(_bridge.call("PlayerHp")),
		int(_bridge.call("PlayerMaxHp")),
		int(_bridge.call("Kills")),
		int(_bridge.call("KillTarget")),
		int(_bridge.call("ElapsedMs")),
	]
	if _finished:
		hud += "  [%s]" % str(_bridge.call("RunResultName"))
	draw_string(ThemeDB.fallback_font, Vector2(12.0, 24.0), hud, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(0.92, 0.94, 0.98))
