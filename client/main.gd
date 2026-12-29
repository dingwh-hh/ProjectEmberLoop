extends Node2D
## Roguelike scene (docs/design/roguelike-core.md, docs/design/roguelike-assets.md 0.5.0, art/ART.md 3.0.0).
## Draws the tiled room scene (ground / decor / walls), the chapter theme door, the 8-direction animated
## player, enemies and Boss, the hand weapon rotating around its grip toward the auto-aim direction,
## bullets, ground buff points, merchant, the level-up three-choice UI and the merchant UI, and forwards
## input to Core's RoguelikeRun through CombatBridge.cs.
## Manual play: WASD / arrow keys move (auto fire), 1/2/3 pick a skill or buy a stock weapon,
## E opens / closes the merchant (shop room, near the merchant), U upgrades the current weapon,
## R restarts after a win / loss, Esc closes the merchant or quits.
## Headless autoplay: `--headless --path client -- --autoplay` runs a whole run without input,
## writes client/Logs/run.log and exits 0.

const TICK_SECONDS := 0.02
const SEED := 20261228
const ENEMY_DRAW_RADIUS := 18.0
const BULLET_RADIUS := 4.0
const PLAYER_DRAW_RADIUS := 10.0
const BUFF_POINT_DRAW_SIZE := 32.0
const MERCHANT_DRAW_SIZE := 96.0
const CARD_SIZE := Vector2(200.0, 250.0)
const CARD_GAP := 24.0

# Sprite paths (ART.md 3.0.0): 8-direction actor frames, legacy aliases kept for missing-frame fallback.
const PLAYER_IDLE_PATH := "res://Art/Sprites/Player/player_idle_%s_%02d.png"
const PLAYER_WALK_PATH := "res://Art/Sprites/Player/player_walk_%s_%02d.png"
const PLAYER_SPRITE_PATH := "res://Art/Sprites/player_idle_01.png"
const ENEMY_FRAME_PATH := "res://Art/Sprites/Enemies/enemy_%s_%s_%s_%02d.png"
const BOSS_FRAME_PATH := "res://Art/Sprites/Boss/enemy_boss_%s_%s_%s_%02d.png"
const ENEMY_FALLBACK_PATH := "res://Art/Sprites/enemy_%s_hit_01.png"
const BOSS_FALLBACK_PATH := "res://Art/Sprites/enemy_boss_%s_hit_01.png"
const WEAPON_HAND_PATH := "res://Art/Sprites/weapon_%s_hand.png"
const WEAPON_SPRITE_PATH := "res://Art/Sprites/weapon_%s.png"
const DOOR_OPEN_PATH := "res://Art/Sprites/Doors/door_%s_open.png"
const DOOR_CLOSED_PATH := "res://Art/Sprites/Doors/door_%s_closed.png"
const TILE_FLOOR_01_PATH := "res://Art/Sprites/Tiles/tile_%s_floor_01.png"
const TILE_FLOOR_02_PATH := "res://Art/Sprites/Tiles/tile_%s_floor_02.png"
const TILE_WALL_01_PATH := "res://Art/Sprites/Tiles/tile_%s_wall_01.png"
const TILE_DECOR_01_PATH := "res://Art/Sprites/Tiles/tile_%s_decor_01.png"
const TILE_DECOR_02_PATH := "res://Art/Sprites/Tiles/tile_%s_decor_02.png"

# Frame cadence (ART.md 2.4): idle 2 frames x 400 ms, walk 4 frames x 100 ms, hit 3 frames x 40 ms.
const PLAYER_IDLE_FRAME_MS := 400.0
const PLAYER_WALK_FRAME_MS := 100.0
const ENEMY_IDLE_FRAME_MS := 400.0
const ENEMY_WALK_FRAME_MS := 100.0
const HIT_FRAME_MS := 40.0
const HIT_FRAME_COUNT := 3
const HIT_TOTAL_MS := 120.0

# Layout (ART.md 4.3): 30 x 17 tiles of 32 px (960 x 544, bottom 4 px clipped by the 540 px viewport).
const TILE_SIZE := 32.0
const GRID_COLS := 30
const GRID_ROWS := 17

# Anchor points (ART.md 3): foot-center pivots and hand weapon grip.
const PLAYER_SPRITE_SIZE := 64.0
const ENEMY_SPRITE_SIZE := 64.0
const BOSS_SPRITE_SIZE := 128.0
const PLAYER_PIVOT := Vector2(32.0, 52.0)
const ENEMY_PIVOT := Vector2(32.0, 52.0)
const BOSS_PIVOT := Vector2(64.0, 104.0)
const WEAPON_GRIP := Vector2(4.0, 8.0)
const WEAPON_HAND_SIZE := Vector2(16.0, 16.0)
const HIT_FLASH_OVERLAY_ALPHA := 0.6

const DIRS_8 := ["e", "se", "s", "sw", "w", "nw", "n", "ne"]

var _bridge: Object
var _autoplay := false
var _accumulator := 0.0
var _finished := false
var _merchant_texture: Texture2D
var _textures := {}
var _flash_textures := {}
var _font: Font

var _player_dir := "s"
var _player_walking := false
var _enemy_anim := {}
var _pending_flashes: Array = []

var _scene_key := ""
var _scene_floor02 := {}
var _scene_decor: Array = []

func _ready() -> void:
	_autoplay = OS.get_cmdline_user_args().has("--autoplay")
	_bridge = load("res://CombatBridge.cs").new()
	_bridge.call("InitWithSeed", SEED)
	if _autoplay:
		var summary: String = _bridge.call("RunAutoplayToEnd")
		print(summary)
		get_tree().quit(0)
		return
	_merchant_texture = load("res://Art/Sprites/merchant_idle_01.png")
	var system_font := SystemFont.new()
	system_font.font_names = PackedStringArray(["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "sans-serif"])
	_font = system_font
	get_window().size = Vector2i(int(_bridge.call("MapWidth")), int(_bridge.call("MapHeight")))
	_update_enemy_animation()
	print("controls: WASD / arrows move, auto fire, 1/2/3 choose or buy, E merchant, U upgrade, R restart, Esc quit")

func _input(event: InputEvent) -> void:
	if _autoplay or _bridge == null:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		_handle_key(event.keycode)

func _handle_key(keycode: int) -> void:
	if keycode == KEY_ESCAPE:
		if bool(_bridge.call("MerchantOpen")):
			_bridge.call("CloseShop")
			queue_redraw()
		else:
			get_tree().quit(0)
		return
	if keycode == KEY_R:
		if _finished:
			if bool(_bridge.call("RestartRun")):
				_finished = false
				_accumulator = 0.0
				_reset_animation_state()
				queue_redraw()
		return
	if _finished or bool(_bridge.call("IsFinished")):
		return

	var choice_count := int(_bridge.call("ChoiceCount"))
	if choice_count > 0:
		if keycode >= KEY_1 and keycode <= KEY_9:
			var index := keycode - KEY_1
			if index < choice_count:
				_bridge.call("PickChoice", index)
				queue_redraw()
		return

	if bool(_bridge.call("MerchantOpen")):
		if keycode == KEY_E:
			_bridge.call("CloseShop")
		elif keycode >= KEY_1 and keycode <= KEY_9:
			_bridge.call("BuyStock", keycode - KEY_1)
		elif keycode == KEY_U:
			_bridge.call("UpgradeWeapon")
		queue_redraw()
		return

	if keycode == KEY_E:
		_bridge.call("OpenShop")
		queue_redraw()

func _process(delta: float) -> void:
	if _autoplay or _bridge == null:
		return
	if _finished:
		return
	if bool(_bridge.call("IsFinished")):
		_finish_run()
		return
	if bool(_bridge.call("IsPaused")):
		_accumulator = 0.0
		return
	_accumulator += delta
	var stepped := false
	while _accumulator >= TICK_SECONDS:
		_accumulator -= TICK_SECONDS
		var move := _read_input()
		_bridge.call("Step", move.x, move.y)
		_update_player_state(move)
		_update_enemy_animation()
		stepped = true
		if bool(_bridge.call("IsFinished")):
			_finish_run()
			break
	if stepped:
		queue_redraw()

func _finish_run() -> void:
	_finished = true
	var line: String = _bridge.call("WriteRunLog")
	print("run finished: %s result=%s rooms_cleared=%d level_ups=%d" % [
		line,
		str(_bridge.call("OutcomeName")),
		int(_bridge.call("RoomsCleared")),
		int(_bridge.call("LevelUps")),
	])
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

# ---------- animation state (presentation only) ----------

func _reset_animation_state() -> void:
	_player_dir = "s"
	_player_walking = false
	_enemy_anim.clear()
	_pending_flashes.clear()
	_scene_key = ""
	_scene_floor02.clear()
	_scene_decor.clear()

func _dir_from_vector(v: Vector2) -> String:
	if v.length_squared() <= 0.000001:
		return ""
	var angle := atan2(v.y, v.x)
	var index := posmod(int(round(angle / (PI / 4.0))), 8)
	return DIRS_8[index]

func _update_player_state(move: Vector2) -> void:
	if move.length_squared() > 0.000001:
		var dir := _dir_from_vector(move)
		if dir != "":
			_player_dir = dir
		_player_walking = true
	else:
		_player_walking = false

func _update_enemy_animation() -> void:
	if _bridge == null:
		return
	var elapsed := float(_bridge.call("ElapsedMs"))
	var px := float(_bridge.call("PlayerX"))
	var py := float(_bridge.call("PlayerY"))
	var count := int(_bridge.call("EnemyCount"))
	var seen := {}
	for i in count:
		var uid := int(_bridge.call("EnemyUid", i))
		var ex := float(_bridge.call("EnemyX", i))
		var ey := float(_bridge.call("EnemyY", i))
		var hp := int(_bridge.call("EnemyHp", i))
		var flash := float(_bridge.call("EnemyHitFlashRemainingMs", i))
		seen[uid] = true
		var rec: Dictionary = _enemy_anim.get(uid, {})
		if rec.is_empty():
			rec = {
				"dir": "s",
				"walking": false,
				"last_x": ex,
				"last_y": ey,
				"last_hp": hp,
				"last_flash": flash,
				"hit_start": -1.0,
			}
			_enemy_anim[uid] = rec
			if flash > 0.0:
				rec["hit_start"] = elapsed
		else:
			# A new hit is observed either as HP dropping or as the remaining flash timer jumping back up.
			# The HP drop check also covers hitFlashMs == 0 (no white overlay, hit frames still play 120 ms).
			var hit := false
			if hp < int(rec["last_hp"]):
				hit = true
			if flash > float(rec["last_flash"]) + 0.01:
				hit = true
			if hit:
				rec["hit_start"] = elapsed
			var mdx := ex - float(rec["last_x"])
			var mdy := ey - float(rec["last_y"])
			rec["walking"] = (mdx * mdx + mdy * mdy) > 0.0001
			rec["last_hp"] = hp
			rec["last_flash"] = flash
		rec["last_x"] = ex
		rec["last_y"] = ey
		var dir := _dir_from_vector(Vector2(px - ex, py - ey))
		if dir != "":
			rec["dir"] = dir
		var hit_start := float(rec["hit_start"])
		if hit_start >= 0.0 and elapsed - hit_start >= HIT_TOTAL_MS:
			rec["hit_start"] = -1.0
	for uid in _enemy_anim.keys():
		if not seen.has(uid):
			_enemy_anim.erase(uid)

# ---------- drawing ----------

func _get_texture(path: String) -> Texture2D:
	if path == "":
		return null
	if _textures.has(path):
		return _textures[path]
	var tex: Texture2D = null
	if ResourceLoader.exists(path):
		tex = load(path)
	_textures[path] = tex
	return tex

func _get_flash_texture(path: String) -> Texture2D:
	if path == "":
		return null
	if _flash_textures.has(path):
		return _flash_textures[path]
	var tex := _get_texture(path)
	var flash: Texture2D = null
	if tex != null:
		var src := tex.get_image()
		if src != null:
			var white := src.duplicate() as Image
			if white != null:
				if white.is_compressed():
					white.decompress()
				if white.get_format() != Image.FORMAT_RGBA8:
					white.convert(Image.FORMAT_RGBA8)
				for y in white.get_height():
					for x in white.get_width():
						var alpha := white.get_pixel(x, y).a
						white.set_pixel(x, y, Color(1.0, 1.0, 1.0, 1.0 if alpha > 0.5 else 0.0))
				flash = ImageTexture.create_from_image(white)
	_flash_textures[path] = flash
	return flash

func _weapon_sprite_path() -> String:
	var icon := str(_bridge.call("WeaponIcon"))
	if icon != "":
		return icon
	var weapon_id := str(_bridge.call("CurrentWeaponId"))
	if weapon_id.begins_with("weapon."):
		weapon_id = weapon_id.substr(7)
	return WEAPON_SPRITE_PATH % weapon_id

func _weapon_hand_path() -> String:
	var weapon_id := str(_bridge.call("CurrentWeaponId"))
	if weapon_id.begins_with("weapon."):
		weapon_id = weapon_id.substr(7)
	if weapon_id == "":
		var icon := str(_bridge.call("WeaponIcon"))
		if icon != "":
			weapon_id = icon.get_file().trim_prefix("weapon_").trim_suffix(".png")
	return WEAPON_HAND_PATH % weapon_id

func _hand_offset(dir: String) -> Vector2:
	match dir:
		"n":
			return Vector2(8.0, -16.0)
		"ne":
			return Vector2(9.0, -15.0)
		"e":
			return Vector2(9.0, -14.0)
		"se":
			return Vector2(8.0, -13.0)
		"s":
			return Vector2(-8.0, -14.0)
		"sw":
			return Vector2(-9.0, -14.0)
		"w":
			return Vector2(-9.0, -14.0)
		"nw":
			return Vector2(-8.0, -15.0)
	return Vector2(-8.0, -14.0)

func _get_font() -> Font:
	return _font if _font != null else ThemeDB.fallback_font

func _chapter_theme() -> String:
	return "street" if int(_bridge.call("ChapterIndex")) == 0 else "subway"

func _stable_hash(text: String, a: int = 0, b: int = 0) -> int:
	var h: int = 2166136261
	for byte in text.to_utf8_buffer():
		h = ((h ^ int(byte)) * 16777619) & 0xFFFFFFFF
	h = ((h ^ (a & 0xFFFF)) * 16777619) & 0xFFFFFFFF
	h = ((h ^ (b & 0xFFFF)) * 16777619) & 0xFFFFFFFF
	h = (h ^ (h >> 16)) & 0xFFFFFFFF
	h = ((h ^ (b << 8) ^ (a << 16)) * 16777619) & 0xFFFFFFFF
	h = (h ^ (h >> 13)) & 0xFFFFFFFF
	return h

func _tile_path(theme: String, kind: String) -> String:
	match kind:
		"floor_02":
			return TILE_FLOOR_02_PATH % theme
		"wall_01":
			return TILE_WALL_01_PATH % theme
		"decor_01":
			return TILE_DECOR_01_PATH % theme
		"decor_02":
			return TILE_DECOR_02_PATH % theme
	return TILE_FLOOR_01_PATH % theme

func _tile_fallback_color(kind: String) -> Color:
	match kind:
		"floor_02":
			return Color8(27, 20, 64)
		"wall_01":
			return Color8(58, 31, 110)
		"decor_01", "decor_02":
			return Color8(41, 24, 88)
	return Color8(11, 11, 26)

func _ensure_scene_layout() -> void:
	var chapter := int(_bridge.call("ChapterIndex"))
	var room_id := str(_bridge.call("RoomId"))
	var key := "%d:%s" % [chapter, room_id]
	if key == _scene_key:
		return
	_scene_key = key
	_scene_floor02.clear()
	_scene_decor.clear()

	var floor_candidates: Array = []
	for row in range(1, GRID_ROWS - 1):
		for col in range(1, GRID_COLS - 1):
			if _stable_hash(room_id + ":floor", col, row) % 9 == 0:
				floor_candidates.append(Vector2i(col, row))
	var max_variant := int(float((GRID_COLS - 2) * (GRID_ROWS - 2)) * 0.15)
	if floor_candidates.size() > max_variant:
		floor_candidates.resize(max_variant)
	for cell in floor_candidates:
		_scene_floor02[cell] = true

	var exit_pos := Vector2(float(_bridge.call("ExitX")), float(_bridge.call("ExitY")))
	var blocked: Array = [
		Rect2(exit_pos - Vector2(32.0, 32.0), Vector2(64.0, 64.0)),
		Rect2(
			Vector2(float(_bridge.call("MerchantX")) - 48.0, float(_bridge.call("MerchantY")) - 48.0),
			Vector2(96.0, 96.0)),
	]
	for i in int(_bridge.call("BuffPointCount")):
		var bp := Vector2(float(_bridge.call("BuffPointX", i)), float(_bridge.call("BuffPointY", i)))
		blocked.append(Rect2(bp - Vector2(16.0, 16.0), Vector2(32.0, 32.0)))
	var candidates: Array = []
	for row in range(1, GRID_ROWS - 1):
		for col in range(1, GRID_COLS - 1):
			var rect := Rect2(float(col) * TILE_SIZE, float(row) * TILE_SIZE, TILE_SIZE, TILE_SIZE)
			var blocked_hit := false
			for block in blocked:
				if rect.intersects(block):
					blocked_hit = true
					break
			if blocked_hit:
				continue
			candidates.append([_stable_hash(room_id + ":decor", col, row), col, row])
	candidates.sort_custom(func(a, b): return int(a[0]) < int(b[0]))
	var decor_count := 4 + (_stable_hash(room_id + ":decor_count") % 5)
	if decor_count > candidates.size():
		decor_count = candidates.size()
	for i in decor_count:
		var item: Array = candidates[i]
		_scene_decor.append(Vector3i(int(item[1]), int(item[2]), i % 2))

func _draw_tile(theme: String, kind: String, col: int, row: int) -> void:
	var rect := Rect2(float(col) * TILE_SIZE, float(row) * TILE_SIZE, TILE_SIZE, TILE_SIZE)
	var tex := _get_texture(_tile_path(theme, kind))
	if tex != null:
		draw_texture_rect(tex, rect, false)
	else:
		draw_rect(rect, _tile_fallback_color(kind))

func _draw_scene(theme: String, map_size: Vector2) -> void:
	draw_rect(Rect2(Vector2.ZERO, map_size), Color8(11, 11, 26))
	_ensure_scene_layout()
	# z-order 1: ground tiles (floor_01 base + deterministic sparse floor_02 variants).
	for row in range(1, GRID_ROWS - 1):
		for col in range(1, GRID_COLS - 1):
			var kind := "floor_02" if _scene_floor02.has(Vector2i(col, row)) else "floor_01"
			_draw_tile(theme, kind, col, row)
	# z-order 2: decor tiles (4-8 deterministic placements per room).
	for entry in _scene_decor:
		var cell: Vector3i = entry
		_draw_tile(theme, "decor_01" if cell.z == 0 else "decor_02", cell.x, cell.y)
	# z-order 3: wall tiles (top row, bottom row, left / right columns).
	for col in GRID_COLS:
		_draw_tile(theme, "wall_01", col, 0)
		_draw_tile(theme, "wall_01", col, GRID_ROWS - 1)
	for row in range(1, GRID_ROWS - 1):
		_draw_tile(theme, "wall_01", 0, row)
		_draw_tile(theme, "wall_01", GRID_COLS - 1, row)

func _draw_door(theme: String) -> void:
	var exit_pos := Vector2(float(_bridge.call("ExitX")), float(_bridge.call("ExitY")))
	var door_open := bool(_bridge.call("DoorOpen"))
	var path := (DOOR_OPEN_PATH if door_open else DOOR_CLOSED_PATH) % theme
	var tex := _get_texture(path)
	var rect := Rect2(exit_pos - Vector2(32.0, 32.0), Vector2(64.0, 64.0))
	if tex != null:
		draw_texture_rect(tex, rect, false)
	else:
		var color := Color8(57, 255, 136) if door_open else Color8(255, 59, 92)
		draw_rect(Rect2(exit_pos - Vector2(20.0, 32.0), Vector2(40.0, 64.0)), color, false, 2.0)

func _enemy_sprite_info(enemy_id: String) -> Dictionary:
	match enemy_id:
		"enemy.a":
			return {"boss": false, "key": "a"}
		"enemy.b":
			return {"boss": false, "key": "b"}
		"enemy.c":
			return {"boss": false, "key": "c"}
		"enemy.boss_c1":
			return {"boss": true, "key": "c1"}
		"enemy.boss_c2":
			return {"boss": true, "key": "c2"}
	if enemy_id.begins_with("enemy.boss_"):
		return {"boss": true, "key": enemy_id.substr(11)}
	return {"boss": false, "key": enemy_id.trim_prefix("enemy.")}

func _enemy_frame_path(info: Dictionary, state: String, dir: String, frame: int) -> String:
	if bool(info["boss"]):
		return BOSS_FRAME_PATH % [str(info["key"]), state, dir, frame]
	return ENEMY_FRAME_PATH % [str(info["key"]), state, dir, frame]

func _enemy_fallback_path(info: Dictionary) -> String:
	if bool(info["boss"]):
		return BOSS_FALLBACK_PATH % str(info["key"])
	return ENEMY_FALLBACK_PATH % str(info["key"])

func _draw_enemies(player_pos: Vector2) -> void:
	var elapsed := float(_bridge.call("ElapsedMs"))
	var count := int(_bridge.call("EnemyCount"))
	for i in count:
		var uid := int(_bridge.call("EnemyUid", i))
		var enemy_id := str(_bridge.call("EnemyId", i))
		var pos := Vector2(float(_bridge.call("EnemyX", i)), float(_bridge.call("EnemyY", i)))
		var info := _enemy_sprite_info(enemy_id)
		var is_boss := bool(info["boss"])
		var rec: Dictionary = _enemy_anim.get(uid, {})
		var dir := str(rec.get("dir", "s"))
		var size := BOSS_SPRITE_SIZE if is_boss else ENEMY_SPRITE_SIZE
		var pivot := BOSS_PIVOT if is_boss else ENEMY_PIVOT
		var state := "idle"
		var frame := 1
		var hit_start := float(rec.get("hit_start", -1.0))
		if hit_start >= 0.0 and elapsed - hit_start < HIT_TOTAL_MS:
			state = "hit"
			frame = clampi(int((elapsed - hit_start) / HIT_FRAME_MS), 0, HIT_FRAME_COUNT - 1) + 1
		elif bool(rec.get("walking", false)):
			state = "walk"
			frame = int(elapsed / ENEMY_WALK_FRAME_MS) % 4 + 1
		else:
			frame = int(elapsed / ENEMY_IDLE_FRAME_MS) % 2 + 1
		var tex_path := _enemy_frame_path(info, state, dir, frame)
		var tex := _get_texture(tex_path)
		if tex == null:
			tex_path = _enemy_fallback_path(info)
			tex = _get_texture(tex_path)
		var rect := Rect2(pos - pivot, Vector2(size, size))
		if tex != null:
			draw_texture_rect(tex, rect, false)
		else:
			draw_circle(pos, ENEMY_DRAW_RADIUS, Color(1.0, 0.42, 0.6))

		# White flash overlay (EH-1): only while the configured hitFlashMs > 0; hit frame timing is independent.
		var flash_remaining := float(_bridge.call("EnemyHitFlashRemainingMs", i))
		var flash_ms := float(_bridge.call("EnemyHitFlashMs", i))
		if tex != null and flash_ms > 0.0 and flash_remaining > 0.0:
			_pending_flashes.append({"path": tex_path, "rect": rect})

		var hp := int(_bridge.call("EnemyHp", i))
		var max_hp := int(_bridge.call("EnemyMaxHp", i))
		var bar_w := 64.0 if is_boss else ENEMY_DRAW_RADIUS * 2.0
		var bar_y := rect.position.y - 8.0
		draw_rect(Rect2(pos.x - bar_w * 0.5, bar_y, bar_w, 4.0), Color(0.15, 0.15, 0.15))
		if max_hp > 0:
			draw_rect(Rect2(pos.x - bar_w * 0.5, bar_y, bar_w * float(hp) / float(max_hp), 4.0), Color(0.3, 0.9, 0.4))

func _draw_player(player_pos: Vector2) -> void:
	var elapsed := float(_bridge.call("ElapsedMs"))
	var frame := 1
	var path := ""
	if _player_walking:
		frame = int(elapsed / PLAYER_WALK_FRAME_MS) % 4 + 1
		path = PLAYER_WALK_PATH % [_player_dir, frame]
	else:
		frame = int(elapsed / PLAYER_IDLE_FRAME_MS) % 2 + 1
		path = PLAYER_IDLE_PATH % [_player_dir, frame]
	var tex := _get_texture(path)
	if tex == null:
		tex = _get_texture(PLAYER_SPRITE_PATH)
	var rect := Rect2(player_pos - PLAYER_PIVOT, Vector2(PLAYER_SPRITE_SIZE, PLAYER_SPRITE_SIZE))
	if tex != null:
		draw_texture_rect(tex, rect, false)
	else:
		draw_circle(player_pos, PLAYER_DRAW_RADIUS, Color(0.35, 0.8, 1.0))

func _draw_hand_weapon(player_pos: Vector2) -> void:
	var tex := _get_texture(_weapon_hand_path())
	var grip := WEAPON_GRIP
	var draw_size := WEAPON_HAND_SIZE
	if tex == null:
		tex = _get_texture(_weapon_sprite_path())
		grip = Vector2(2.0, 4.0)
		draw_size = Vector2(16.0, 8.0)
	if tex == null:
		return
	var aim := Vector2(float(_bridge.call("AimDirX")), float(_bridge.call("AimDirY")))
	if aim.length_squared() <= 0.000001:
		aim = Vector2.RIGHT
	var aim_angle := atan2(aim.y, aim.x)
	var hand_pos := player_pos + _hand_offset(_player_dir)
	# Rotate around the grip anchor (4, 8) so the weapon stays in the hand and points along auto-aim.
	draw_set_transform(hand_pos, aim_angle, Vector2.ONE)
	draw_texture_rect(tex, Rect2(-grip, draw_size), false)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

func _draw_bullets() -> void:
	var bullet_count := int(_bridge.call("BulletCount"))
	for i in bullet_count:
		var bullet_pos := Vector2(float(_bridge.call("BulletX", i)), float(_bridge.call("BulletY", i)))
		draw_circle(bullet_pos, BULLET_RADIUS, Color(1.0, 0.85, 0.3))

func _draw_flash_overlays() -> void:
	for entry in _pending_flashes:
		var rect: Rect2 = entry["rect"]
		var path := str(entry["path"])
		var flash_tex := _get_flash_texture(path)
		if flash_tex != null:
			draw_texture_rect(flash_tex, rect, false, Color(1.0, 1.0, 1.0, HIT_FLASH_OVERLAY_ALPHA))
		else:
			var base_tex := _get_texture(path)
			if base_tex != null:
				draw_texture_rect(base_tex, rect, false, Color(2.0, 2.0, 2.0, HIT_FLASH_OVERLAY_ALPHA))

func _draw() -> void:
	if _bridge == null:
		return
	var map_size := Vector2(float(_bridge.call("MapWidth")), float(_bridge.call("MapHeight")))
	var theme := _chapter_theme()
	_draw_scene(theme, map_size)
	_draw_world(map_size, theme)
	_draw_hud(map_size)
	_draw_choice_ui(map_size)
	_draw_merchant_ui(map_size)
	_draw_end_overlay(map_size)

func _draw_world(_map_size: Vector2, theme: String) -> void:
	_pending_flashes.clear()
	_draw_door(theme)

	# Merchant only exists in shop rooms (RG-11).
	if str(_bridge.call("RoomType")) == "shop":
		var merchant_pos := Vector2(float(_bridge.call("MerchantX")), float(_bridge.call("MerchantY")))
		var interact_radius := float(_bridge.call("MerchantInteractRadius"))
		draw_circle(merchant_pos, interact_radius, Color(1.0, 0.85, 0.4, 0.10))
		draw_arc(merchant_pos, interact_radius, 0.0, TAU, 32, Color(1.0, 0.85, 0.4, 0.6), 2.0)
		if _merchant_texture != null:
			var half := MERCHANT_DRAW_SIZE * 0.5
			draw_texture_rect(_merchant_texture, Rect2(merchant_pos - Vector2(half, half), Vector2(MERCHANT_DRAW_SIZE, MERCHANT_DRAW_SIZE)), false)
		else:
			draw_circle(merchant_pos, 20.0, Color(1.0, 0.8, 0.3))
		if bool(_bridge.call("PlayerCanOpenMerchant")):
			draw_string(_get_font(), merchant_pos + Vector2(-40.0, -24.0), "E: trade", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(1.0, 0.92, 0.6))

	# Ground buff points (remaining ones only).
	var buff_count := int(_bridge.call("BuffPointCount"))
	for i in buff_count:
		if bool(_bridge.call("BuffPointPicked", i)):
			continue
		var pos := Vector2(float(_bridge.call("BuffPointX", i)), float(_bridge.call("BuffPointY", i)))
		var tex := _get_texture(str(_bridge.call("BuffPointIcon", i)))
		if tex != null:
			draw_texture_rect(tex, Rect2(pos - Vector2(BUFF_POINT_DRAW_SIZE, BUFF_POINT_DRAW_SIZE) * 0.5, Vector2(BUFF_POINT_DRAW_SIZE, BUFF_POINT_DRAW_SIZE)), false)
		else:
			draw_circle(pos, BUFF_POINT_DRAW_SIZE * 0.5, Color(0.4, 0.9, 0.9))

	var player_pos := Vector2(float(_bridge.call("PlayerX")), float(_bridge.call("PlayerY")))
	var contact_radius := float(_bridge.call("ContactRadius"))
	draw_circle(player_pos, contact_radius, Color(0.25, 0.65, 1.0, 0.25))
	_draw_enemies(player_pos)
	_draw_player(player_pos)
	_draw_hand_weapon(player_pos)
	_draw_bullets()
	_draw_flash_overlays()

func _draw_hud(map_size: Vector2) -> void:
	var font := _get_font()
	var hp := int(_bridge.call("PlayerHp"))
	var max_hp := int(_bridge.call("PlayerMaxHp"))
	var hp_ratio := float(hp) / float(maxi(1, max_hp))
	draw_rect(Rect2(12.0, 12.0, 240.0, 18.0), Color(0.12, 0.12, 0.15))
	draw_rect(Rect2(12.0, 12.0, 240.0 * clampf(hp_ratio, 0.0, 1.0), 18.0), Color(0.8, 0.25, 0.25))
	draw_rect(Rect2(12.0, 12.0, 240.0, 18.0), Color(0.8, 0.82, 0.9), false, 1.0)
	draw_string(font, Vector2(18.0, 26.0), "HP %d/%d" % [hp, max_hp], HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(1.0, 1.0, 1.0))

	var xp := int(_bridge.call("Xp"))
	var xp_need := int(_bridge.call("XpToNextLevel"))
	var level := int(_bridge.call("Level"))
	var xp_ratio := 0.0 if xp_need <= 0 else float(xp) / float(xp_need)
	draw_rect(Rect2(12.0, 34.0, 240.0, 14.0), Color(0.12, 0.12, 0.15))
	draw_rect(Rect2(12.0, 34.0, 240.0 * clampf(xp_ratio, 0.0, 1.0), 14.0), Color(0.3, 0.6, 0.95))
	draw_rect(Rect2(12.0, 34.0, 240.0, 14.0), Color(0.8, 0.82, 0.9), false, 1.0)
	var xp_text := "Lv %d  XP %d/%d" % [level, xp, xp_need] if xp_need > 0 else "Lv %d  XP MAX" % level
	draw_string(font, Vector2(18.0, 46.0), xp_text, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color(1.0, 1.0, 1.0))

	var gold := int(_bridge.call("Gold"))
	var weapon_line := "Gold %d   %s Lv %d/%d" % [
		gold,
		str(_bridge.call("CurrentWeaponName")),
		int(_bridge.call("WeaponLevel")),
		int(_bridge.call("WeaponMaxLevel")),
	]
	draw_string(font, Vector2(12.0, 70.0), weapon_line, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color(0.95, 0.85, 0.4))

	var room_line := "Ch %d  Room %d  %s  [%s]  %s  %d ms" % [
		int(_bridge.call("ChapterIndex")) + 1,
		int(_bridge.call("RoomIndex")) + 1,
		str(_bridge.call("RoomId")),
		str(_bridge.call("RoomType")),
		"CLEARED" if bool(_bridge.call("RoomCleared")) else "FIGHT",
		int(_bridge.call("ElapsedMs")),
	]
	draw_string(font, Vector2(12.0, map_size.y - 14.0), room_line, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color(0.8, 0.85, 0.95))

	var owned := PackedStringArray()
	for i in int(_bridge.call("OwnedSkillCount")):
		owned.append("%s x%d" % [str(_bridge.call("OwnedSkillName", i)), int(_bridge.call("OwnedSkillStacks", i))])
	for i in int(_bridge.call("OwnedBuffCount")):
		owned.append("[buff] %s x%d" % [str(_bridge.call("OwnedBuffName", i)), int(_bridge.call("OwnedBuffStacks", i))])
	if owned.size() > 0:
		draw_string(font, Vector2(12.0, map_size.y - 34.0), ", ".join(owned), HORIZONTAL_ALIGNMENT_LEFT, map_size.x - 24.0, 12, Color(0.75, 0.85, 1.0))

func _draw_choice_ui(map_size: Vector2) -> void:
	var count := int(_bridge.call("ChoiceCount"))
	if count <= 0:
		return
	var font := _get_font()
	draw_rect(Rect2(Vector2.ZERO, map_size), Color(0.0, 0.0, 0.0, 0.55))
	draw_string(font, Vector2(map_size.x * 0.5 - 150.0, 92.0), "Level Up! Choose a skill  [1-%d]" % count, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, Color(1.0, 0.92, 0.6))
	var total_w := CARD_SIZE.x * count + CARD_GAP * (count - 1)
	var start_x := (map_size.x - total_w) * 0.5
	var top_y := (map_size.y - CARD_SIZE.y) * 0.5 + 30.0
	for i in count:
		var rect := Rect2(start_x + i * (CARD_SIZE.x + CARD_GAP), top_y, CARD_SIZE.x, CARD_SIZE.y)
		draw_rect(rect, Color(0.12, 0.14, 0.2, 0.96))
		draw_rect(rect, Color(0.95, 0.85, 0.5), false, 2.0)
		draw_rect(Rect2(rect.position + Vector2(8.0, 8.0), Vector2(28.0, 28.0)), Color(0.95, 0.85, 0.5))
		draw_string(font, rect.position + Vector2(18.0, 28.0), str(i + 1), HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Color(0.1, 0.1, 0.1))
		var icon := _get_texture(str(_bridge.call("ChoiceSkillIcon", i)))
		if icon != null:
			draw_texture_rect(icon, Rect2(rect.position + Vector2(58.0, 16.0), Vector2(88.0, 88.0)), false)
		draw_string(font, rect.position + Vector2(12.0, 130.0), str(_bridge.call("ChoiceSkillName", i)), HORIZONTAL_ALIGNMENT_LEFT, rect.size.x - 24.0, 18, Color(1.0, 1.0, 1.0))
		var stack_text := "Stacks %d/%d  %s" % [
			int(_bridge.call("ChoiceSkillStacks", i)),
			int(_bridge.call("ChoiceSkillMaxStacks", i)),
			str(_bridge.call("ChoiceSkillFamily", i)),
		]
		draw_string(font, rect.position + Vector2(12.0, 154.0), stack_text, HORIZONTAL_ALIGNMENT_LEFT, rect.size.x - 24.0, 12, Color(0.7, 0.8, 0.95))
		draw_multiline_string(font, rect.position + Vector2(12.0, 176.0), str(_bridge.call("ChoiceSkillDesc", i)), HORIZONTAL_ALIGNMENT_LEFT, rect.size.x - 24.0, 13, 3, Color(0.85, 0.88, 0.92))

func _draw_merchant_ui(map_size: Vector2) -> void:
	if not bool(_bridge.call("MerchantOpen")):
		return
	var font := _get_font()
	draw_rect(Rect2(Vector2.ZERO, map_size), Color(0.0, 0.0, 0.0, 0.5))
	var panel := Rect2(map_size.x * 0.5 - 260.0, map_size.y * 0.5 - 170.0, 520.0, 340.0)
	draw_rect(panel, Color(0.1, 0.12, 0.16, 0.97))
	draw_rect(panel, Color(0.95, 0.85, 0.5), false, 2.0)
	draw_string(font, panel.position + Vector2(20.0, 32.0), "Merchant  (Gold %d)" % int(_bridge.call("Gold")), HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color(1.0, 0.92, 0.6))
	var stock_count := int(_bridge.call("StockCount"))
	for i in stock_count:
		var row_y := panel.position.y + 56.0 + i * 66.0
		var owned := bool(_bridge.call("StockOwned", i))
		var label := "%d) %s  %d gold%s" % [
			i + 1,
			str(_bridge.call("StockName", i)),
			int(_bridge.call("StockPrice", i)),
			"  [equipped]" if owned else "",
		]
		draw_string(font, Vector2(panel.position.x + 20.0, row_y + 24.0), label, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(1.0, 1.0, 1.0))
		var icon := _get_texture(str(_bridge.call("StockIcon", i)))
		if icon != null:
			draw_texture_rect(icon, Rect2(panel.position.x + panel.size.x - 120.0, row_y + 2.0, 96.0, 40.0), false)

	var upgrade_cost := int(_bridge.call("UpgradeCost"))
	var upgrade_label := "U) Upgrade %s Lv %d/%d" % [
		str(_bridge.call("CurrentWeaponName")),
		int(_bridge.call("WeaponLevel")),
		int(_bridge.call("WeaponMaxLevel")),
	]
	upgrade_label += ("  MAX" if upgrade_cost < 0 else "  cost %d" % upgrade_cost)
	draw_string(font, Vector2(panel.position.x + 20.0, panel.position.y + panel.size.y - 48.0), upgrade_label, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(0.95, 0.85, 0.4))
	draw_string(font, Vector2(panel.position.x + 20.0, panel.position.y + panel.size.y - 20.0), "1-%d buy   U upgrade   E / Esc close" % stock_count, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color(0.75, 0.8, 0.9))

func _draw_end_overlay(map_size: Vector2) -> void:
	if not _finished:
		return
	if bool(_bridge.call("MerchantOpen")) or int(_bridge.call("ChoiceCount")) > 0:
		return
	var font := _get_font()
	var outcome := str(_bridge.call("OutcomeName"))
	var won := outcome == "Won"
	var color := Color(0.45, 0.95, 0.55) if won else Color(0.95, 0.35, 0.35)
	var box := Rect2(map_size.x * 0.5 - 240.0, map_size.y * 0.5 - 110.0, 480.0, 220.0)
	draw_rect(box, Color(0.05, 0.06, 0.09, 0.92))
	draw_rect(box, color, false, 2.0)
	draw_string(font, box.position + Vector2(190.0, 66.0), "VICTORY" if won else "DEFEATED", HORIZONTAL_ALIGNMENT_LEFT, -1, 34, color)
	var stats := "Rooms %d   Level ups %d   Skills %d   Buffs %d   Merchant %d" % [
		int(_bridge.call("RoomsCleared")),
		int(_bridge.call("LevelUps")),
		int(_bridge.call("SkillsPicked")),
		int(_bridge.call("BuffsPicked")),
		int(_bridge.call("MerchantBuys")),
	]
	draw_string(font, box.position + Vector2(40.0, 114.0), stats, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(0.9, 0.92, 0.96))
	draw_string(font, box.position + Vector2(110.0, 160.0), "Press R to restart   Esc to quit", HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(0.9, 0.9, 0.6))
