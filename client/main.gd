extends Node2D
## Roguelike scene (docs/design/roguelike-core.md, docs/design/roguelike-assets.md 0.9.0, art/ART.md 3.4.0).
## Draws the street scene image (Scenes/scene_street_01.png) plus 6 randomized buildings and 6 cars (per-RoomId
## deterministic layout) or the subway tiled room (ground / decor / walls), the chapter theme door (32 x 64
## top-down T1 sliding door at exit.x + 28), the 8-direction animated player, enemies and Boss, the hand
## weapon rotating around its grip-block center toward the auto-aim direction, bullets, ground buff points,
## the 4-frame merchant idle animation, the 12 UI textures (HUD / Boss bar / level-up three-choice / merchant /
## end panel via 9-slice and 3-slice), and forwards input to Core's RoguelikeRun through CombatBridge.cs.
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
const BUFF_POINT_DRAW_SIZE := 64.0  # 32 x 32 icon drawn at 2x nearest (art/ART.md 3.2.0 §3).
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
const SCENE_STREET_PATH := "res://Art/Sprites/Scenes/scene_street_01.png"
# Street prop layer (art/ART.md 3.4.0 §4.3): 6 buildings + 6 cars (right-facing and _left facing); the canvas
# includes the right / bottom 8 px shadow extension and the anchor is the top-left corner (0, 0).
const PROP_BUILDING_PATHS := [
	"res://Art/Sprites/Props/prop_street_building_01.png",
	"res://Art/Sprites/Props/prop_street_building_02.png",
	"res://Art/Sprites/Props/prop_street_building_03.png",
	"res://Art/Sprites/Props/prop_street_building_04.png",
	"res://Art/Sprites/Props/prop_street_building_05.png",
	"res://Art/Sprites/Props/prop_street_building_06.png",
]
const PROP_BUILDING_SIZES := [
	Vector2(72.0, 72.0),
	Vector2(72.0, 104.0),
	Vector2(104.0, 72.0),
	Vector2(72.0, 72.0),
	Vector2(72.0, 72.0),
	Vector2(104.0, 104.0),
]
const PROP_CAR_PATHS := [
	"res://Art/Sprites/Props/prop_street_car_01.png",
	"res://Art/Sprites/Props/prop_street_car_02.png",
	"res://Art/Sprites/Props/prop_street_car_03.png",
	"res://Art/Sprites/Props/prop_street_car_04.png",
	"res://Art/Sprites/Props/prop_street_car_05.png",
	"res://Art/Sprites/Props/prop_street_car_06.png",
]
const PROP_CAR_LEFT_PATHS := [
	"res://Art/Sprites/Props/prop_street_car_01_left.png",
	"res://Art/Sprites/Props/prop_street_car_02_left.png",
	"res://Art/Sprites/Props/prop_street_car_03_left.png",
	"res://Art/Sprites/Props/prop_street_car_04_left.png",
	"res://Art/Sprites/Props/prop_street_car_05_left.png",
	"res://Art/Sprites/Props/prop_street_car_06_left.png",
]
const PROP_CAR_SIZE := Vector2(72.0, 40.0)
const MERCHANT_IDLE_PATH := "res://Art/Sprites/merchant_idle_%02d.png"
const MERCHANT_IDLE_FALLBACK_PATH := "res://Art/Sprites/merchant_idle_01.png"

# UI textures (docs/design/roguelike-assets.md 0.7.0 §9.3): all 12 UI sprites live under res://Art/Sprites/UI/.
const UI_HUD_BAR_FRAME_PATH := "res://Art/Sprites/UI/ui_hud_bar_frame.png"
const UI_HUD_BAR_FILL_HP_PATH := "res://Art/Sprites/UI/ui_hud_bar_fill_hp.png"
const UI_HUD_BAR_FILL_XP_PATH := "res://Art/Sprites/UI/ui_hud_bar_fill_xp.png"
const UI_HUD_BOSS_BAR_FRAME_PATH := "res://Art/Sprites/UI/ui_hud_boss_bar_frame.png"
const UI_HUD_BOSS_BAR_FILL_PATH := "res://Art/Sprites/UI/ui_hud_boss_bar_fill.png"
const UI_CHOICE_CARD_PATH := "res://Art/Sprites/UI/ui_choice_card.png"
const UI_CHOICE_BADGE_PATH := "res://Art/Sprites/UI/ui_choice_badge.png"
const UI_SHOP_PANEL_PATH := "res://Art/Sprites/UI/ui_shop_panel.png"
const UI_SHOP_ROW_PATH := "res://Art/Sprites/UI/ui_shop_row.png"
const UI_END_PANEL_PATH := "res://Art/Sprites/UI/ui_end_panel.png"
const UI_END_BANNER_VICTORY_PATH := "res://Art/Sprites/UI/ui_end_banner_victory.png"
const UI_END_BANNER_DEFEAT_PATH := "res://Art/Sprites/UI/ui_end_banner_defeat.png"

# UI layout (docs/design/roguelike-assets.md 0.7.0 §9.3): slot rects, inner cavities and panel rects.
# HUD HP slot (12, 12, 240, 16), XP slot (12, 34, 240, 16); frame 3-slice left cap 5 / right cap 12, height 16 1:1;
# inner cavities (17, 16, 223, 7) and (17, 38, 223, 7). Boss bar frame 1:1 at (400, 12, 160, 16), inner (414, 17, 130, 3).
const HUD_HP_SLOT := Rect2(12.0, 12.0, 240.0, 16.0)
const HUD_XP_SLOT := Rect2(12.0, 34.0, 240.0, 16.0)
const HUD_HP_INNER := Rect2(17.0, 16.0, 223.0, 7.0)
const HUD_XP_INNER := Rect2(17.0, 38.0, 223.0, 7.0)
const HUD_BAR_CAP_LEFT := 5.0
const HUD_BAR_CAP_RIGHT := 12.0
const HUD_BOSS_BAR_RECT := Rect2(400.0, 12.0, 160.0, 16.0)
const HUD_BOSS_INNER := Rect2(414.0, 17.0, 130.0, 3.0)
# Shop panel (220, 100, 520, 340); shop row 3-slice 300 x 16, caps L6 / R8, first row (240, 164, 300, 16).
# End panel (240, 160, 480, 220); outcome banner 3-slice 480 x 32 at (240, 160, 480, 32).
const SHOP_PANEL_RECT := Rect2(220.0, 100.0, 520.0, 340.0)
const SHOP_ROW_SIZE := Vector2(300.0, 16.0)
const END_PANEL_RECT := Rect2(240.0, 160.0, 480.0, 220.0)
const END_BANNER_SIZE := Vector2(480.0, 32.0)

# Frame cadence (ART.md 2.4): idle 2 frames x 400 ms, walk 4 frames x 100 ms, hit 3 frames x 40 ms.
const PLAYER_IDLE_FRAME_MS := 400.0
const PLAYER_WALK_FRAME_MS := 100.0
const ENEMY_IDLE_FRAME_MS := 400.0
const ENEMY_WALK_FRAME_MS := 100.0
const HIT_FRAME_MS := 40.0
const HIT_FRAME_COUNT := 3
const HIT_TOTAL_MS := 120.0
# Merchant idle animation (art/ART.md 3.2.0 §2.4.1): 4 frames x 300 ms = 1.2 s loop, missing frame falls back to 01.
const MERCHANT_IDLE_FRAME_MS := 300.0
const MERCHANT_IDLE_FRAME_COUNT := 4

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
# Hand weapon rotation origin = grip-block center (art/ART.md 3.1.0 §2.5): pistol / smg (5, 10), shotgun (5, 9.5).
const WEAPON_GRIP_PISTOL_SMG := Vector2(5.0, 10.0)
const WEAPON_GRIP_SHOTGUN := Vector2(5.0, 9.5)
const WEAPON_GRIP_FALLBACK := Vector2(2.0, 4.0)
const WEAPON_HAND_SIZE := Vector2(16.0, 16.0)
const WEAPON_FALLBACK_SIZE := Vector2(16.0, 8.0)
const HIT_FLASH_OVERLAY_ALPHA := 0.35

const DIRS_8 := ["e", "se", "s", "sw", "w", "nw", "n", "ne"]

var _bridge: Object
var _autoplay := false
var _accumulator := 0.0
var _finished := false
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
var _scene_props: Array = []
var _scene_props_key := ""

func _ready() -> void:
	_autoplay = OS.get_cmdline_user_args().has("--autoplay")
	_bridge = load("res://CombatBridge.cs").new()
	_bridge.call("InitWithSeed", SEED)
	if _autoplay:
		var summary: String = _bridge.call("RunAutoplayToEnd")
		print(summary)
		get_tree().quit(0)
		return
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
	_scene_props.clear()
	_scene_props_key = ""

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
			var frame := src.duplicate() as Image
			if frame != null:
				if frame.is_compressed():
					frame.decompress()
				if frame.get_format() != Image.FORMAT_RGBA8:
					frame.convert(Image.FORMAT_RGBA8)
				flash = _build_body_flash_texture(frame)
	_flash_textures[path] = flash
	return flash

# White flash mask (art/ART.md 3.4.0 §2.7): 近似 body 蒙版（形态学 + 颜色启发式；排除脚底阴影；含误差范围）.
# Approximate body mask, not an exact body extraction: erode the opaque silhouette 3 times (e3) with the
# same depth for 64 px enemies and 128 px Boss frames, strip the foot shadow ellipse pixels (ART §2.3 box:
# 64 frame (20,48)-(43,54), Boss (40,96)-(87,110); shadow core #10151d, outer ring #161d2b) and glow-ring
# coloured pixels in the eroded rim band. Foot shadow is never covered; glow-ring bleed and body miss stay
# within the ART §2.7 error tolerance (no exact 1 px outer-outline preservation).
func _build_body_flash_texture(frame: Image) -> Texture2D:
	var w := frame.get_width()
	var h := frame.get_height()
	var count := w * h
	var opaque := PackedByteArray()
	opaque.resize(count)
	var keys := PackedInt32Array()
	keys.resize(count)
	for y in h:
		for x in w:
			var idx := y * w + x
			var c := frame.get_pixel(x, y)
			if c.a > 0.5:
				opaque[idx] = 1
				keys[idx] = (int(round(c.r * 255.0)) << 16) | (int(round(c.g * 255.0)) << 8) | int(round(c.b * 255.0))
	if count <= 0:
		return null
	# Opaque silhouette eroded 1..3 times; the rim band between e2 and e3 is checked against the glow colours.
	var e1 := _erode_mask(opaque, w, h)
	var e2 := _erode_mask(e1, w, h)
	var e3 := _erode_mask(e2, w, h)
	var deep_key := (16 << 16) | (21 << 8) | 29  # #10151d foot shadow core
	var dark_key := (22 << 16) | (29 << 8) | 43  # #161d2b foot shadow outer ring
	# Glow ring colours are read off the two outermost silhouette layers (layer 1 = dark halo, layer 2 = main accent).
	var ring_count := {}
	var inner_count := {}
	for y in h:
		for x in w:
			var idx := y * w + x
			if opaque[idx] == 0:
				continue
			var key := keys[idx]
			if key == deep_key or key == dark_key:
				continue
			if e1[idx] == 0:
				ring_count[key] = int(ring_count.get(key, 0)) + 1
			elif e2[idx] == 0:
				inner_count[key] = int(inner_count.get(key, 0)) + 1
	var glow_dark := _most_common_key(ring_count)
	var glow_bright := _most_common_key(inner_count)
	var has_glow := glow_dark >= 0 and glow_bright >= 0
	# Foot shadow ellipse box (inclusive pixel bounds, art/ART.md 3.4.0 §2.3): 64 px (20,48)-(43,54), Boss (40,96)-(87,110).
	var sx0 := 20
	var sy0 := 48
	var sx1 := 43
	var sy1 := 54
	if w > 64 or h > 64:
		sx0 = 40
		sy0 = 96
		sx1 = 87
		sy1 = 110
	var mask := PackedByteArray()
	mask.resize(count)
	var opaque_count := 0
	var mask_count := 0
	for y in h:
		for x in w:
			var idx := y * w + x
			if opaque[idx] == 0:
				continue
			opaque_count += 1
			var in_body := e2[idx] == 1
			if in_body:
				var key := keys[idx]
				if x >= sx0 and x <= sx1 and y >= sy0 and y <= sy1:
					if key == deep_key:
						in_body = false
					elif key == dark_key and _shadow_ring_pixel(opaque, keys, deep_key, w, h, x, y):
						in_body = false
				if in_body and e3[idx] == 0 and has_glow and (key == glow_dark or key == glow_bright):
					in_body = false
			if in_body:
				mask[idx] = 1
				mask_count += 1
	# Area envelope guard (art/ART.md 3.4.0 §2.7: mask area 57-77% of opaque): the smaller 3.4.0 foot shadow
	# raises the body/opaque ratio, so if the approximate mask still exceeds 77% of opaque, deterministically
	# trim remaining glow-coloured mask pixels (row-major) until it fits the envelope.
	if mask_count * 100 > 77 * opaque_count:
		for y in h:
			if mask_count * 100 <= 77 * opaque_count:
				break
			for x in w:
				if mask_count * 100 <= 77 * opaque_count:
					break
				var idx := y * w + x
				if mask[idx] == 1 and has_glow and (keys[idx] == glow_dark or keys[idx] == glow_bright):
					mask[idx] = 0
					mask_count -= 1
	var data := PackedByteArray()
	data.resize(count * 4)
	for idx in count:
		if mask[idx] == 1:
			data[idx * 4] = 255
			data[idx * 4 + 1] = 255
			data[idx * 4 + 2] = 255
			data[idx * 4 + 3] = 255
	var white := Image.create_from_data(w, h, false, Image.FORMAT_RGBA8, data)
	return ImageTexture.create_from_image(white)

func _erode_mask(mask: PackedByteArray, w: int, h: int) -> PackedByteArray:
	var out := PackedByteArray()
	out.resize(w * h)
	for y in h:
		for x in w:
			var idx := y * w + x
			if mask[idx] == 0 or x == 0 or y == 0 or x == w - 1 or y == h - 1:
				continue
			var keep := 1
			for dy in range(-1, 2):
				var row := (y + dy) * w
				for dx in range(-1, 2):
					if mask[row + x + dx] == 0:
						keep = 0
						break
				if keep == 0:
					break
			out[idx] = keep
	return out

func _shadow_ring_pixel(opaque: PackedByteArray, keys: PackedInt32Array, deep_key: int, w: int, h: int, x: int, y: int) -> bool:
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			var nx := x + dx
			var ny := y + dy
			if nx < 0 or ny < 0 or nx >= w or ny >= h:
				return true
			var nidx := ny * w + nx
			if opaque[nidx] == 0 or keys[nidx] == deep_key:
				return true
	return false

func _most_common_key(counts: Dictionary) -> int:
	var best := -1
	var best_count := 0
	for key in counts.keys():
		if int(counts[key]) > best_count:
			best_count = int(counts[key])
			best = int(key)
	return best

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

# Hand grip anchor offsets relative to player_pos (art/ART.md 3.1.0 §2.5 table B, 8 directions + default).
func _hand_offset(dir: String) -> Vector2:
	match dir:
		"n":
			return Vector2(11.0, -14.5)
		"ne":
			return Vector2(14.0, -14.5)
		"e":
			return Vector2(14.0, -13.5)
		"se":
			return Vector2(14.0, -12.5)
		"s":
			return Vector2(-12.0, -12.5)
		"sw":
			return Vector2(-15.0, -12.5)
		"w":
			return Vector2(-15.0, -13.5)
		"nw":
			return Vector2(-15.0, -14.5)
	return Vector2(-12.0, -12.5)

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

# Deterministic per-RoomId street prop layout (art/ART.md 3.4.0 §4.3): rebuilt whenever RoomId changes.
func _ensure_street_props() -> void:
	var room_id := str(_bridge.call("RoomId"))
	var key := "%d:%s" % [int(_bridge.call("ChapterIndex")), room_id]
	if key == _scene_props_key:
		return
	_scene_props_key = key
	_layout_street_props(room_id)

func _layout_street_props(room_id: String) -> void:
	_scene_props.clear()
	var blocked: Array = [
		Rect2(
			Vector2(float(_bridge.call("MerchantX")) - 48.0, float(_bridge.call("MerchantY")) - 48.0),
			Vector2(96.0, 96.0)),
	]
	for i in int(_bridge.call("BuffPointCount")):
		var bp := Vector2(float(_bridge.call("BuffPointX", i)), float(_bridge.call("BuffPointY", i)))
		blocked.append(Rect2(bp - Vector2(16.0, 16.0), Vector2(32.0, 32.0)))
	# Buildings: 6 pieces (types 01-06 once each), x in [40, 876] (never over the exit / door zone x >= 876),
	# top y in [44, 64], gaps >= 12 px, bottom + shadow <= 195; clear of the merchant and buff points.
	var building_order: Array = []
	for i in 6:
		building_order.append([_stable_hash(room_id + ":building_order", i), i])
	building_order.sort_custom(_prop_entry_less)
	var min_total := 12.0 * 5.0
	for entry in building_order:
		var size: Vector2 = PROP_BUILDING_SIZES[int(entry[1])]
		min_total += size.x
	var slack := maxf(0.0, 876.0 - 40.0 - min_total)
	var building_done := false
	for attempt in 16:
		var cursor := 40.0
		var remaining := slack
		if remaining > 0.0:
			var lead := float(_stable_hash(room_id + ":building_lead", attempt) % int(remaining + 1.0))
			cursor += lead
			remaining -= lead
		var placed: Array = []
		var valid := true
		for k in 6:
			var type_idx := int(building_order[k][1])
			var size: Vector2 = PROP_BUILDING_SIZES[type_idx]
			if k > 0:
				var extra := 0.0
				if remaining > 0.0:
					extra = float(_stable_hash(room_id + ":building_gap", attempt, k) % int(remaining + 1.0))
					remaining -= extra
				cursor += 12.0 + extra
			var top_y := 44.0 + float(_stable_hash(room_id + ":building_y", attempt, type_idx) % 21)
			var rect := Rect2(cursor, top_y, size.x, size.y)
			if _rect_blocked(rect, blocked):
				valid = false
				break
			placed.append({"path": PROP_BUILDING_PATHS[type_idx], "rect": rect})
			cursor += size.x
		if valid:
			_scene_props.append_array(placed)
			building_done = true
			break
	if not building_done:
		# Deterministic fallback when every randomized layout collides: pack left-to-right and skip colliding ones.
		var cursor := 40.0
		for k in 6:
			var type_idx := int(building_order[k][1])
			var size: Vector2 = PROP_BUILDING_SIZES[type_idx]
			var top_y := 44.0 + float(_stable_hash(room_id + ":building_y", 99, type_idx) % 21)
			var rect := Rect2(cursor, top_y, size.x, size.y)
			if cursor + size.x <= 876.0 and not _rect_blocked(rect, blocked):
				_scene_props.append({"path": PROP_BUILDING_PATHS[type_idx], "rect": rect})
			cursor += size.x + 12.0
	# Cars: 6 pieces (types 01-06 once each, random order); anchor x in [72, 648] (right edge <= 720),
	# y in [208, 368] (bottom <= 420); non-overlapping; clear of the crosswalk (x 788..852), the stop line /
	# traffic light / door zone (x >= 740), the merchant and buff points; facing left or right per hash.
	var car_blocked: Array = blocked.duplicate()
	car_blocked.append(Rect2(788.0, 0.0, 64.0, 540.0))
	var car_cells: Array = []
	for row in 5:
		for col in 9:
			var x := 72.0 + float(col) * PROP_CAR_SIZE.x
			var y := 208.0 + float(row) * PROP_CAR_SIZE.y
			if x + PROP_CAR_SIZE.x > 740.0:
				continue
			var rect := Rect2(x, y, PROP_CAR_SIZE.x, PROP_CAR_SIZE.y)
			if _rect_blocked(rect, car_blocked):
				continue
			car_cells.append([_stable_hash(room_id + ":car_cell", col, row), col, row])
	car_cells.sort_custom(_prop_cell_less)
	var car_order: Array = []
	for i in 6:
		car_order.append([_stable_hash(room_id + ":car_order", i), i])
	car_order.sort_custom(_prop_entry_less)
	var cell_index := 0
	for entry in car_order:
		if cell_index >= car_cells.size():
			break
		var cell: Array = car_cells[cell_index]
		cell_index += 1
		var type_idx := int(entry[1])
		var rect := Rect2(
			72.0 + float(int(cell[1])) * PROP_CAR_SIZE.x,
			208.0 + float(int(cell[2])) * PROP_CAR_SIZE.y,
			PROP_CAR_SIZE.x,
			PROP_CAR_SIZE.y)
		var facing_left := (_stable_hash(room_id + ":car_dir", type_idx) % 2) == 1
		var path: String = PROP_CAR_LEFT_PATHS[type_idx] if facing_left else PROP_CAR_PATHS[type_idx]
		_scene_props.append({"path": path, "rect": rect})

func _rect_blocked(rect: Rect2, blocked: Array) -> bool:
	for block in blocked:
		if rect.intersects(block):
			return true
	return false

func _prop_entry_less(a: Array, b: Array) -> bool:
	if int(a[0]) != int(b[0]):
		return int(a[0]) < int(b[0])
	return int(a[1]) < int(b[1])

func _prop_cell_less(a: Array, b: Array) -> bool:
	if int(a[0]) != int(b[0]):
		return int(a[0]) < int(b[0])
	if int(a[1]) != int(b[1]):
		return int(a[1]) < int(b[1])
	return int(a[2]) < int(b[2])

func _draw_scene(theme: String, map_size: Vector2) -> void:
	# Street theme (art/ART.md 3.4.0 §4.3): base 960 x 540 scene image, then 6 buildings and 6 cars above it.
	# Legacy tiles only as a missing-scene fallback (no props in the fallback path).
	if theme == "street":
		var scene_tex := _get_texture(SCENE_STREET_PATH)
		if scene_tex != null:
			draw_texture_rect(scene_tex, Rect2(0.0, 0.0, map_size.x, map_size.y), false)
			_ensure_street_props()
			for entry in _scene_props:
				var prop: Dictionary = entry
				var prop_tex := _get_texture(str(prop["path"]))
				if prop_tex != null:
					draw_texture_rect(prop_tex, prop["rect"], false)
			return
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
	# Top-down 32 x 64 T1 sliding door at x = exit.x + 28, y = exit.y - 32 (art/ART.md 3.3.0 §2.6), on the right wall band.
	var rect := Rect2(exit_pos.x + 28.0, exit_pos.y - 32.0, 32.0, 64.0)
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

func _weapon_id() -> String:
	var weapon_id := str(_bridge.call("CurrentWeaponId"))
	if weapon_id.begins_with("weapon."):
		weapon_id = weapon_id.substr(7)
	if weapon_id == "":
		var icon := str(_bridge.call("WeaponIcon"))
		if icon != "":
			weapon_id = icon.get_file().trim_prefix("weapon_").trim_suffix(".png")
	return weapon_id

# Rotation origin = grip-block center of the hand sprite (art/ART.md 3.1.0 §2.5): pistol / smg (5, 10), shotgun (5, 9.5).
func _weapon_grip() -> Vector2:
	if _weapon_id() == "shotgun":
		return WEAPON_GRIP_SHOTGUN
	return WEAPON_GRIP_PISTOL_SMG

func _draw_hand_weapon(player_pos: Vector2) -> void:
	var tex := _get_texture(_weapon_hand_path())
	var grip := _weapon_grip()
	var draw_size := WEAPON_HAND_SIZE
	if tex == null:
		tex = _get_texture(_weapon_sprite_path())
		grip = WEAPON_GRIP_FALLBACK
		draw_size = WEAPON_FALLBACK_SIZE
	if tex == null:
		return
	var aim := Vector2(float(_bridge.call("AimDirX")), float(_bridge.call("AimDirY")))
	if aim.length_squared() <= 0.000001:
		aim = Vector2.RIGHT
	var aim_angle := atan2(aim.y, aim.x)
	# The grip-block centre sits on the facing-side hand anchor; rotate around it toward auto-aim (nearest).
	var hand_pos := player_pos + _hand_offset(_player_dir)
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
			# Normal blend of the approx. body mask at alpha 0.35 (art/ART.md 3.2.0 §2.7).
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
		# 4-frame idle loop (art/ART.md 3.2.0 §2.4.1): (ElapsedMs / 300) % 4 + 1; missing frame falls back to 01.
		var merchant_frame := int(float(_bridge.call("ElapsedMs")) / MERCHANT_IDLE_FRAME_MS) % MERCHANT_IDLE_FRAME_COUNT + 1
		var merchant_tex := _get_texture(MERCHANT_IDLE_PATH % merchant_frame)
		if merchant_tex == null:
			merchant_tex = _get_texture(MERCHANT_IDLE_FALLBACK_PATH)
		if merchant_tex != null:
			var half := MERCHANT_DRAW_SIZE * 0.5
			draw_texture_rect(merchant_tex, Rect2(merchant_pos - Vector2(half, half), Vector2(MERCHANT_DRAW_SIZE, MERCHANT_DRAW_SIZE)), false)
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
	draw_circle(player_pos, contact_radius, Color(0.25, 0.65, 1.0, 0.10))
	_draw_enemies(player_pos)
	_draw_player(player_pos)
	_draw_hand_weapon(player_pos)
	_draw_bullets()
	_draw_flash_overlays()

# 9-slice / 3-slice UI drawing (docs/design/roguelike-assets.md 0.6.0 §9.3): caps stay 1:1, only the middle
# sections stretch. Pass top / bottom margins = 0 for a horizontal 3-slice; a missing texture draws nothing.
func _draw_nine_slice(tex: Texture2D, rect: Rect2, margin_left: float, margin_top: float, margin_right: float, margin_bottom: float) -> void:
	if tex == null:
		return
	var tex_w := float(tex.get_width())
	var tex_h := float(tex.get_height())
	if rect.size.x < margin_left + margin_right or rect.size.y < margin_top + margin_bottom or tex_w < margin_left + margin_right or tex_h < margin_top + margin_bottom:
		draw_texture_rect(tex, rect, false)
		return
	var src_x := [0.0, margin_left, tex_w - margin_right]
	var src_w := [margin_left, tex_w - margin_left - margin_right, margin_right]
	var dst_x := [rect.position.x, rect.position.x + margin_left, rect.position.x + rect.size.x - margin_right]
	var dst_w := [margin_left, rect.size.x - margin_left - margin_right, margin_right]
	var src_y := [0.0, margin_top, tex_h - margin_bottom]
	var src_h := [margin_top, tex_h - margin_top - margin_bottom, margin_bottom]
	var dst_y := [rect.position.y, rect.position.y + margin_top, rect.position.y + rect.size.y - margin_bottom]
	var dst_h := [margin_top, rect.size.y - margin_top - margin_bottom, margin_bottom]
	for row in 3:
		for col in 3:
			if float(dst_w[col]) <= 0.0 or float(dst_h[row]) <= 0.0 or float(src_w[col]) <= 0.0 or float(src_h[row]) <= 0.0:
				continue
			draw_texture_rect_region(tex, Rect2(dst_x[col], dst_y[row], dst_w[col], dst_h[row]), Rect2(src_x[col], src_y[row], src_w[col], src_h[row]))

# HUD bar: 3-slice frame (left / right caps 1:1) then proportionally cropped fill inside the inner cavity.
func _draw_hud_bar(slot: Rect2, inner: Rect2, frame_path: String, fill_path: String, cap_left: float, cap_right: float, ratio: float) -> void:
	_draw_nine_slice(_get_texture(frame_path), slot, cap_left, 0.0, cap_right, 0.0)
	if ratio <= 0.0 or inner.size.x <= 0.0 or inner.size.y <= 0.0:
		return
	var fill_tex := _get_texture(fill_path)
	if fill_tex == null:
		return
	var src_w := float(fill_tex.get_width()) * ratio
	var src_h := minf(float(fill_tex.get_height()), inner.size.y)
	draw_texture_rect_region(fill_tex, Rect2(inner.position.x, inner.position.y, inner.size.x * ratio, inner.size.y), Rect2(0.0, 0.0, src_w, src_h))

# Boss bar (docs/design/roguelike-assets.md 0.6.0 §9.3.2.1): first alive enemy whose id starts with "enemy.boss_".
func _draw_boss_bar() -> void:
	var count := int(_bridge.call("EnemyCount"))
	var boss_index := -1
	for i in count:
		if str(_bridge.call("EnemyId", i)).begins_with("enemy.boss_"):
			boss_index = i
			break
	if boss_index < 0:
		return
	var frame_tex := _get_texture(UI_HUD_BOSS_BAR_FRAME_PATH)
	if frame_tex == null:
		return
	draw_texture_rect(frame_tex, HUD_BOSS_BAR_RECT, false)
	var max_hp := int(_bridge.call("EnemyMaxHp", boss_index))
	var hp := int(_bridge.call("EnemyHp", boss_index))
	var ratio := 0.0 if max_hp <= 0 else clampf(float(hp) / float(max_hp), 0.0, 1.0)
	if ratio <= 0.0:
		return
	var fill_tex := _get_texture(UI_HUD_BOSS_BAR_FILL_PATH)
	if fill_tex == null:
		return
	var src_h := minf(float(fill_tex.get_height()), HUD_BOSS_INNER.size.y)
	draw_texture_rect_region(fill_tex, Rect2(HUD_BOSS_INNER.position.x, HUD_BOSS_INNER.position.y, HUD_BOSS_INNER.size.x * ratio, HUD_BOSS_INNER.size.y), Rect2(0.0, 0.0, float(fill_tex.get_width()) * ratio, src_h))

func _draw_hud(map_size: Vector2) -> void:
	var font := _get_font()
	var hp := int(_bridge.call("PlayerHp"))
	var max_hp := int(_bridge.call("PlayerMaxHp"))
	var hp_ratio := clampf(float(hp) / float(maxi(1, max_hp)), 0.0, 1.0)
	_draw_hud_bar(HUD_HP_SLOT, HUD_HP_INNER, UI_HUD_BAR_FRAME_PATH, UI_HUD_BAR_FILL_HP_PATH, HUD_BAR_CAP_LEFT, HUD_BAR_CAP_RIGHT, hp_ratio)
	draw_string(font, Vector2(18.0, 26.0), "HP %d/%d" % [hp, max_hp], HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(1.0, 1.0, 1.0))

	var xp := int(_bridge.call("Xp"))
	var xp_need := int(_bridge.call("XpToNextLevel"))
	var level := int(_bridge.call("Level"))
	var xp_ratio := 0.0 if xp_need <= 0 else clampf(float(xp) / float(xp_need), 0.0, 1.0)
	_draw_hud_bar(HUD_XP_SLOT, HUD_XP_INNER, UI_HUD_BAR_FRAME_PATH, UI_HUD_BAR_FILL_XP_PATH, HUD_BAR_CAP_LEFT, HUD_BAR_CAP_RIGHT, xp_ratio)
	var xp_text := "Lv %d  XP %d/%d" % [level, xp, xp_need] if xp_need > 0 else "Lv %d  XP MAX" % level
	draw_string(font, Vector2(18.0, 46.0), xp_text, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color(1.0, 1.0, 1.0))

	_draw_boss_bar()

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
	var card_tex := _get_texture(UI_CHOICE_CARD_PATH)
	var badge_tex := _get_texture(UI_CHOICE_BADGE_PATH)
	for i in count:
		var rect := Rect2(start_x + i * (CARD_SIZE.x + CARD_GAP), top_y, CARD_SIZE.x, CARD_SIZE.y)
		# Card 9-slice: margins L19 T21 R19 B14 (middle 58 x 93 -> 162 x 215).
		_draw_nine_slice(card_tex, rect, 19.0, 21.0, 19.0, 14.0)
		# Badge 16 x 16 drawn at an exact 2x integer scale in the 32 x 32 slot at (+8, +8).
		if badge_tex != null:
			draw_texture_rect(badge_tex, Rect2(rect.position + Vector2(8.0, 8.0), Vector2(32.0, 32.0)), false)
		var number_text := str(i + 1)
		var number_w := font.get_string_size(number_text, HORIZONTAL_ALIGNMENT_LEFT, -1, 18).x
		draw_string(font, Vector2(rect.position.x + 24.0 - number_w * 0.5, rect.position.y + 30.0), number_text, HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Color(0.1, 0.1, 0.1))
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
	var panel := SHOP_PANEL_RECT
	# Shop panel 9-slice: margins L28 T28 R29 B28 (middle 103 x 72 -> 463 x 284).
	_draw_nine_slice(_get_texture(UI_SHOP_PANEL_PATH), panel, 28.0, 28.0, 29.0, 28.0)
	draw_string(font, panel.position + Vector2(28.0, 46.0), "Merchant  (Gold %d)" % int(_bridge.call("Gold")), HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color(1.0, 0.92, 0.6))
	var row_tex := _get_texture(UI_SHOP_ROW_PATH)
	var stock_count := int(_bridge.call("StockCount"))
	for i in stock_count:
		var row_y := panel.position.y + 56.0 + i * 66.0
		# Row 3-slice: 300 x 16 at (panel.x + 20, row_y + 8) = first row (240, 164, 300, 16); caps L6 / R8 1:1.
		_draw_nine_slice(row_tex, Rect2(panel.position.x + 20.0, row_y + 8.0, SHOP_ROW_SIZE.x, SHOP_ROW_SIZE.y), 6.0, 0.0, 8.0, 0.0)
		var owned := bool(_bridge.call("StockOwned", i))
		var label := "%d) %s  %d gold%s" % [
			i + 1,
			str(_bridge.call("StockName", i)),
			int(_bridge.call("StockPrice", i)),
			"  [equipped]" if owned else "",
		]
		draw_string(font, Vector2(panel.position.x + 32.0, row_y + 24.0), label, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(1.0, 1.0, 1.0))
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
	draw_string(font, Vector2(panel.position.x + 28.0, panel.position.y + panel.size.y - 48.0), upgrade_label, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(0.95, 0.85, 0.4))
	draw_string(font, Vector2(panel.position.x + 28.0, panel.position.y + panel.size.y - 20.0), "1-%d buy   U upgrade   E / Esc close" % stock_count, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color(0.75, 0.8, 0.9))

func _draw_end_overlay(_map_size: Vector2) -> void:
	if not _finished:
		return
	if bool(_bridge.call("MerchantOpen")) or int(_bridge.call("ChoiceCount")) > 0:
		return
	var font := _get_font()
	var outcome := str(_bridge.call("OutcomeName"))
	var won := outcome == "Won"
	var color := Color(0.45, 0.95, 0.55) if won else Color(0.95, 0.35, 0.35)
	var box := END_PANEL_RECT
	# End panel 9-slice: margins L18 T18 R18 B32 (middle 92 x 46 -> 444 x 170; bottom 32 px stays 1:1).
	_draw_nine_slice(_get_texture(UI_END_PANEL_PATH), box, 18.0, 18.0, 18.0, 32.0)
	# Outcome banner 3-slice across the panel top: victory caps L8 / R8, defeat caps L7 / R6.
	var banner_rect := Rect2(box.position.x, box.position.y, END_BANNER_SIZE.x, END_BANNER_SIZE.y)
	if won:
		_draw_nine_slice(_get_texture(UI_END_BANNER_VICTORY_PATH), banner_rect, 8.0, 0.0, 8.0, 0.0)
	else:
		_draw_nine_slice(_get_texture(UI_END_BANNER_DEFEAT_PATH), banner_rect, 7.0, 0.0, 6.0, 0.0)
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
