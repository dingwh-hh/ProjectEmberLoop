extends Node2D
## Roguelike scene (docs/design/roguelike-core.md 0.4.2, docs/design/roguelike-assets.md 1.1.0, art/ART.md 3.7.0).
## Draws the street scene image (Scenes/scene_street_01.png) plus the 6 buildings and 6 cars of Core's per-RoomId
## obstacle layout (read-only from CombatBridge, same data as the collision layer) or the subway tiled room
## (ground / decor / walls), the chapter theme door (32 x 64
## top-down T1 sliding door at exit.x + 28), the 4-direction animated player (one / two weapon-hold frame sets), enemies and Boss, the hand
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
const ENEMY_BAR_WIDTH := ENEMY_DRAW_RADIUS * 2.0
const ENEMY_FALLBACK_COLOR := Color(1.0, 0.42, 0.6)
const ENEMY_BAR_BG_COLOR := Color(0.15, 0.15, 0.15)
const ENEMY_BAR_FILL_COLOR := Color(0.3, 0.9, 0.4)
const PLAYER_FALLBACK_COLOR := Color(0.35, 0.8, 1.0)
const BULLET_RADIUS := 4.0
const PLAYER_DRAW_RADIUS := 10.0
const BUFF_POINT_DRAW_SIZE := 64.0  # 32 x 32 icon drawn at 2x nearest (art/ART.md 3.7.0 §3).
const MERCHANT_DRAW_SIZE := 96.0
const CARD_SIZE := Vector2(240.0, 248.0)
const CARD_GAP := 24.0

# Sprite paths (art/ART.md 6.0.0 §2.2 / §2.4): the player uses 8-direction frames (n/ne/e/se/s/sw/w/nw) and carries
# the weapon hold set (one / two); regular enemies and Boss keep 4-direction frames with no hold; a missing frame
# draws a plain circle placeholder.
const PLAYER_IDLE_PATH := "res://Art/Sprites/Player/player_%s_idle_%s_%02d.png"
const PLAYER_WALK_PATH := "res://Art/Sprites/Player/player_%s_walk_%s_%02d.png"
const ENEMY_FRAME_PATH := "res://Art/Sprites/Enemies/enemy_%s_%s_%s_%02d.png"
const BOSS_FRAME_PATH := "res://Art/Sprites/Boss/enemy_boss_%s_%s_%s_%02d.png"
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
# Street prop layer (art/ART.md 3.7.0 §4.3): 6 buildings + 6 cars (right-facing and _left facing); the canvas
# includes the right / bottom 8 px shadow extension and the anchor is the top-left corner (0, 0).
const PROP_BUILDING_PATHS := [
	"res://Art/Sprites/Props/prop_street_building_01.png",
	"res://Art/Sprites/Props/prop_street_building_02.png",
	"res://Art/Sprites/Props/prop_street_building_03.png",
	"res://Art/Sprites/Props/prop_street_building_04.png",
	"res://Art/Sprites/Props/prop_street_building_05.png",
	"res://Art/Sprites/Props/prop_street_building_06.png",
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
const MERCHANT_IDLE_PATH := "res://Art/Sprites/merchant_idle_%02d.png"

# UI textures (docs/design/roguelike-assets.md 1.1.0 §9.2): all 12 UI sprites live under res://Art/Sprites/UI/.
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

# UI font (docs/design/roguelike-assets.md 1.1.0 §9.3, art/ART.md 3.7.0 §3.2): Fusion Pixel 12 px Proportional
# zh_hans loaded as a FontFile with antialiasing = NONE; nominal font sizes are unchanged.
const UI_FONT_PATH := "res://Fonts/fusion-pixel-12px-proportional-zh_hans.ttf"

# UI palette (docs/design/roguelike-assets.md 1.1.0 §9.3.1): plan-1 ten-colour palette (hard-edged, no
# gradients / translucency; every text and widget draw call uses these colours, the 12 ui_* textures too).
const UI_COLOR_BG := Color8(10, 14, 20)        # #0a0e14 deepest background / empty slots / chips
const UI_COLOR_FACE := Color8(29, 40, 54)      # #1d2836 icon frame face (same tone as ui_choice_card / ui_shop_row face)
const UI_COLOR_LINE := Color8(36, 49, 63)      # #24313f hairlines / separators / dots / brackets
const UI_COLOR_ACCENT := Color8(79, 214, 222)  # #4fd6de main accent / equipped outline / diamond
const UI_COLOR_SUB := Color8(125, 149, 168)    # #7d95a8 secondary text / keycap outline / brackets
const UI_COLOR_WARM := Color8(227, 201, 143)   # #e3c98f titles / gold / coins / price chips
const UI_COLOR_TEXT := Color8(230, 238, 243)   # #e6eef3 primary text
const UI_COLOR_GREEN := Color8(57, 255, 136)   # #39ff88 victory
const UI_COLOR_RED := Color8(255, 59, 92)      # #ff3b5c defeat

# UI layout (docs/design/roguelike-assets.md 1.1.0 §9.3): HUD slots (16, 16, 240, 16) / (16, 40, 240, 16),
# 3-slice caps 5 / 12, inner cavities (21, 20, 223, 7) / (21, 44, 223, 7); boss frame (400, 16, 160, 16)
# 1:1, inner (414, 20, 132, 7).
const HUD_HP_SLOT := Rect2(16.0, 16.0, 240.0, 16.0)
const HUD_XP_SLOT := Rect2(16.0, 40.0, 240.0, 16.0)
const HUD_HP_INNER := Rect2(21.0, 20.0, 223.0, 7.0)
const HUD_XP_INNER := Rect2(21.0, 44.0, 223.0, 7.0)
const HUD_BAR_CAP_LEFT := 5.0
const HUD_BAR_CAP_RIGHT := 12.0
const HUD_BOSS_BAR_RECT := Rect2(400.0, 16.0, 160.0, 16.0)
const HUD_BOSS_INNER := Rect2(414.0, 20.0, 132.0, 7.0)
const HUD_XP_SEGMENT := 16.0
const HUD_XP_SEGMENT_COUNT := 14
# Choice cards: 3 x 240 x 248 at x = 96 / 360 / 624, y = 176; 9-slice margins L12 T12 R12 B12.
const CHOICE_CARD_MARGIN := 12.0
# Shop panel (224, 104, 512, 336) 9-slice L24 T24 R24 B24; product cards 464 x 80 at (248, 168 / 256),
# upgrade card 464 x 48 at (248, 352); ui_shop_row 9-slice margins L12 T7 R12 B7.
const SHOP_PANEL_RECT := Rect2(224.0, 104.0, 512.0, 336.0)
const SHOP_PANEL_MARGIN := 24.0
const SHOP_CARD_X := 248.0
const SHOP_CARD_TOP := 168.0
const SHOP_CARD_WIDTH := 464.0
const SHOP_CARD_HEIGHT := 80.0
const SHOP_CARD_STEP := 88.0
const SHOP_CARD_SLOTS := 2
const SHOP_ROW_MARGIN_LEFT := 12.0
const SHOP_ROW_MARGIN_TOP := 7.0
const SHOP_UPGRADE_Y := 352.0
const SHOP_UPGRADE_HEIGHT := 48.0
# End panel (120, 160, 720, 224) 9-slice L16 T16 R16 B40; outcome banner (120, 160, 720, 32) caps L8 / R8.
const END_PANEL_RECT := Rect2(120.0, 160.0, 720.0, 224.0)
const END_BANNER_SIZE := Vector2(720.0, 32.0)

# Frame cadence (ART.md 2.4): idle 2 frames x 400 ms, walk 4 frames x 100 ms, hit 3 frames x 40 ms.
const PLAYER_IDLE_FRAME_MS := 400.0
const PLAYER_WALK_FRAME_MS := 100.0
const ENEMY_IDLE_FRAME_MS := 400.0
const ENEMY_WALK_FRAME_MS := 100.0
const HIT_FRAME_MS := 40.0
const HIT_FRAME_COUNT := 3
const HIT_TOTAL_MS := 120.0
# Enemy / Boss facing smoothing (art/ART.md 5.0.0 §2.4): the displayed 4-direction only switches once the same
# candidate direction has stayed stable for ENEMY_DIR_HOLD_MS (ElapsedMs, pause-frozen), so 45-degree boundary
# jitter never flickers frames. Presentation only; movement / attack / bullets are untouched.
const ENEMY_DIR_HOLD_MS := 150.0
# Merchant idle animation (art/ART.md 3.7.0 §2.4.1): 4 frames x 300 ms = 1.2 s loop; a missing frame draws a plain circle placeholder.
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
# Hand weapon rotation origin = grip-block center (art/ART.md 3.7.0 §2.5): pistol / smg (5, 10), shotgun (5, 9.5).
const WEAPON_GRIP_PISTOL_SMG := Vector2(5.0, 10.0)
const WEAPON_GRIP_SHOTGUN := Vector2(5.0, 9.5)
const WEAPON_GRIP_FALLBACK := Vector2(2.0, 4.0)
const WEAPON_HAND_SIZE := Vector2(16.0, 16.0)
const WEAPON_FALLBACK_SIZE := Vector2(16.0, 8.0)
const HIT_FLASH_OVERLAY_ALPHA := 0.35
# Boss presentation (docs/design/roguelike-core.md 0.4.2 4.10.7, art/ART.md 3.7.0 4.1 semantic colours):
# phase 2 permanent electric-purple #9d4edd overlay at alpha ~0.25 + 200 ms white flash on phase switch;
# telegraph warning in neon yellow #ffe14d; enemy bullets in danger neon red #ff3b5c.
const BOSS_PHASE2_TINT := Color(0.616, 0.306, 0.867, 0.25)
const BOSS_PHASE_FLASH_MS := 200.0
const BOSS_TELEGRAPH_FILL := Color(1.0, 0.882, 0.302, 0.18)
const BOSS_TELEGRAPH_LINE := Color8(255, 225, 77)
const BOSS_FAN_WARN_RADIUS := 240.0
const BOSS_RING_WARN_RADIUS := 240.0
const BOSS_DASH_WARN_HALF_WIDTH := 18.0
const BOSS_SUMMON_MARKER_RADIUS := 12.0
const ENEMY_BULLET_RADIUS := 5.0
const ENEMY_BULLET_COLOR := Color8(255, 59, 92)
const ENEMY_BULLET_OUTLINE := Color(0.18, 0.05, 0.08)

# 4-direction frame order matching atan2 angle bins (art/ART.md 6.0.0 §2.2 / §2.4) for regular enemies and Boss:
# 0 deg = e, 90 = s, 180 = w, 270 = n (clockwise on screen, +Y down).
const DIRS_4 := ["e", "s", "w", "n"]
# 8-direction frame order for the player (art/ART.md 6.0.0 §2.2 / §2.4): 45-degree bins, 0 deg = e, clockwise.
const DIRS_8 := ["e", "se", "s", "sw", "w", "nw", "n", "ne"]
# Player walk presentation layer (art/ART.md 6.0.0 §2.4): 1 px body bob (two peaks per 400 ms walk cycle) and a
# small hand-weapon sway; both are 0 when idle / standing still and never touch player_pos.
const PLAYER_WALK_BOB_PX := 1.0
const PLAYER_WEAPON_SWAY_RAD := 0.0698131700797732

var _bridge: Object
var _autoplay := false
var _accumulator := 0.0
var _finished := false
var _textures := {}
var _flash_textures := {}
var _font: Font

var _player_dir := "s"
var _player_walking := false
var _player_walk_start_ms := -1.0
var _enemy_anim := {}
var _enemy_sprite_info_cache := {}
var _pending_flashes: Array = []
var _boss_phase_changes_seen := 0
var _boss_phase_flash_start_ms := -1.0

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
	var ui_font := FontFile.new()
	var font_err := ui_font.load_dynamic_font(UI_FONT_PATH)
	if font_err == OK:
		ui_font.antialiasing = TextServer.FONT_ANTIALIASING_NONE
		_font = ui_font
	else:
		push_warning("UI font missing: %s" % UI_FONT_PATH)
		_font = ThemeDB.fallback_font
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
		_update_boss_events()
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
	_player_walk_start_ms = -1.0
	_enemy_anim.clear()
	_pending_flashes.clear()
	_boss_phase_changes_seen = 0
	_boss_phase_flash_start_ms = -1.0
	_scene_key = ""
	_scene_floor02.clear()
	_scene_decor.clear()
	_scene_props.clear()
	_scene_props_key = ""

# 4-direction binning (art/ART.md 5.0.0 §2.4): +X (east) = 0 deg, clockwise positive (matches atan2).
# Equals round(angle / (PI / 2)) for non-boundary vectors; exact 45-degree boundaries use the documented
# half-open bin [theta - 45 deg, theta + 45 deg): 45 deg -> s, 135 -> w, 225 -> n, 315 (-45) -> e, i.e.
# floor((normalized_angle + 45 deg) / 90 deg) mod 4 with the angle normalized to [0, 360).
func _dir_from_vector(v: Vector2) -> String:
	if v.length_squared() <= 0.000001:
		return ""
	var angle := atan2(v.y, v.x)
	var normalized := fposmod(angle, TAU)
	var index := int(floor((normalized + PI / 4.0) / (PI / 2.0))) % 4
	return DIRS_4[index]

# Player 8-direction binning (art/ART.md 6.0.0 §2.4): 45-degree half-open bins, 0 deg = east, clockwise positive;
# floor((normalized_angle + 22.5 deg) / 45 deg) mod 8, so 22.5 -> se, 67.5 -> s, 112.5 -> sw, 157.5 -> w,
# 202.5 -> nw, 247.5 -> n, 292.5 -> ne, 337.5 -> e. Enemies / Boss keep _dir_from_vector (4 directions).
func _dir_from_vector_player(v: Vector2) -> String:
	if v.length_squared() <= 0.000001:
		return ""
	var angle := atan2(v.y, v.x)
	var normalized := fposmod(angle, TAU)
	# Small epsilon keeps exact 22.5-degree boundaries on the documented half-open side despite atan2 float error.
	var index := int(floor((normalized + PI / 8.0 + 0.000001) / (PI / 4.0))) % 8
	return DIRS_8[index]

func _update_player_state(move: Vector2) -> void:
	var elapsed := float(_bridge.call("ElapsedMs"))
	if move.length_squared() > 0.000001:
		var dir := _dir_from_vector_player(move)
		if dir != "":
			_player_dir = dir
		if not _player_walking:
			# Walk frame phase starts at the moment walking begins; direction switches keep the phase.
			_player_walk_start_ms = elapsed
		_player_walking = true
	else:
		_player_walking = false
		_player_walk_start_ms = -1.0

# Walk presentation helpers (art/ART.md 6.0.0 §2.4): phase 0..1 over the 400 ms walk cycle; idle / standing still
# returns 0 so both the body bob and the weapon sway reset to zero.
func _player_walk_phase(elapsed: float) -> float:
	if not _player_walking or _player_walk_start_ms < 0.0:
		return 0.0
	return fposmod((elapsed - _player_walk_start_ms) / (PLAYER_WALK_FRAME_MS * 4.0), 1.0)

func _player_bob_offset(elapsed: float) -> float:
	if not _player_walking:
		return 0.0
	return -PLAYER_WALK_BOB_PX * absf(sin(TAU * _player_walk_phase(elapsed)))

func _player_weapon_sway(elapsed: float) -> float:
	if not _player_walking:
		return 0.0
	return PLAYER_WEAPON_SWAY_RAD * sin(TAU * _player_walk_phase(elapsed))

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
				"pending_dir": "",
				"pending_since": elapsed,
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
			# Buffered facing: hold the current frame direction until one candidate stays stable for ENEMY_DIR_HOLD_MS.
			if dir == str(rec["dir"]):
				rec["pending_dir"] = dir
				rec["pending_since"] = elapsed
			elif dir == str(rec["pending_dir"]):
				if elapsed - float(rec["pending_since"]) >= ENEMY_DIR_HOLD_MS:
					rec["dir"] = dir
			else:
				rec["pending_dir"] = dir
				rec["pending_since"] = elapsed
		var hit_start := float(rec["hit_start"])
		if hit_start >= 0.0 and elapsed - hit_start >= HIT_TOTAL_MS:
			rec["hit_start"] = -1.0
	for uid in _enemy_anim.keys():
		if not seen.has(uid):
			_enemy_anim.erase(uid)

# Phase-switch white flash trigger (docs/design/roguelike-core.md 4.10.7): the bridge counts
# BossPhaseChanged events consumed in DrainEvents; presentation only compares the counter and stamps
# the current ElapsedMs (pause-frozen), never a system clock.
func _update_boss_events() -> void:
	if _bridge == null:
		return
	var changes := int(_bridge.call("BossPhaseChangedCount"))
	if changes > _boss_phase_changes_seen:
		_boss_phase_changes_seen = changes
		_boss_phase_flash_start_ms = float(_bridge.call("ElapsedMs"))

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

# White flash mask (art/ART.md 3.7.0 §2.7): 近似 body 蒙版（形态学 + 颜色启发式；排除脚底阴影；含误差范围）.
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
	# Foot shadow ellipse box (inclusive pixel bounds, art/ART.md 3.7.0 §2.3): 64 px (20,48)-(43,54), Boss (40,96)-(87,110).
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
	# Area envelope guard (art/ART.md 3.7.0 §2.7: mask area 57-77% of opaque): the smaller foot shadow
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

# Hand grip anchor offsets relative to player_pos (art/ART.md 6.0.0 §2.5), 8 directions split by weapon hold:
# hold "one" (single-hand) uses table B-1, hold "two" (two-handed) uses table C; values are measured from
# player_<hold>_idle_<dir>_01.png (hand block center - pivot (32, 52)) in .cache/evidence/IT-020/measure-results.md
# (table B-1 / table C, 8 directions). Defaults fall back to the "s" row of the selected table.
func _hand_offset(dir: String, hold: String = "one") -> Vector2:
	if hold == "two":
		match dir:
			"n":
				return Vector2(3.0, -26.5)
			"ne":
				return Vector2(10.0, -24.0)
			"e":
				return Vector2(9.5, -22.5)
			"se":
				return Vector2(2.0, -20.5)
			"s":
				return Vector2(-1.5, -21.5)
			"sw":
				return Vector2(1.5, -21.5)
			"w":
				return Vector2(-9.5, -21.5)
			"nw":
				return Vector2(-8.5, -20.0)
		return Vector2(-1.5, -21.5)
	match dir:
		"n":
			return Vector2(-10.0, -23.5)
		"ne":
			return Vector2(10.5, -27.5)
		"e":
			return Vector2(1.5, -19.5)
		"se":
			return Vector2(10.5, -23.5)
		"s":
			return Vector2(-10.5, -23.0)
		"sw":
			return Vector2(-8.0, -24.5)
		"w":
			return Vector2(-8.0, -24.5)
		"nw":
			return Vector2(-10.5, -26.5)
	return Vector2(-10.5, -23.0)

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

func _draw_tile(tex: Texture2D, kind: String, col: int, row: int) -> void:
	var rect := Rect2(float(col) * TILE_SIZE, float(row) * TILE_SIZE, TILE_SIZE, TILE_SIZE)
	if tex != null:
		draw_texture_rect(tex, rect, false)
	else:
		draw_rect(rect, _tile_fallback_color(kind))

# Street prop list read from Core's obstacle layout (docs/design/roguelike-core.md 4.11.1, same data as the
# collision layer): this layer only maps kind / type index / facing to textures and caches per RoomId.
# Wall bands are part of the layout but not drawn as props; traffic lights are baked into scene_street_01.png
# so "traffic_light" is skipped here too (never fall through to a car texture); subway rooms have wall bands only.
func _ensure_street_props() -> void:
	var room_id := str(_bridge.call("RoomId"))
	var key := "%d:%s" % [int(_bridge.call("ChapterIndex")), room_id]
	if key == _scene_props_key:
		return
	_scene_props_key = key
	_scene_props.clear()
	var count := int(_bridge.call("ObstacleCount"))
	for i in count:
		var kind := str(_bridge.call("ObstacleKind", i))
		var type_idx := int(_bridge.call("ObstacleTypeIndex", i))
		var path := ""
		if kind == "traffic_light":
			continue
		if kind == "building":
			if type_idx < 0 or type_idx >= PROP_BUILDING_PATHS.size():
				continue
			path = PROP_BUILDING_PATHS[type_idx]
		elif kind == "car":
			if type_idx < 0 or type_idx >= PROP_CAR_PATHS.size():
				continue
			path = PROP_CAR_LEFT_PATHS[type_idx] if int(_bridge.call("ObstacleFacing", i)) == 1 else PROP_CAR_PATHS[type_idx]
		else:
			continue
		var rect := Rect2(
			float(_bridge.call("ObstacleDrawX", i)),
			float(_bridge.call("ObstacleDrawY", i)),
			float(_bridge.call("ObstacleDrawWidth", i)),
			float(_bridge.call("ObstacleDrawHeight", i)))
		_scene_props.append({"path": path, "rect": rect})

func _draw_scene(theme: String, map_size: Vector2) -> void:
	# Street theme (art/ART.md 3.7.0 §4.3): base 960 x 540 scene image, then 6 buildings and 6 cars above it.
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
	# Resolve the 5 tile textures once per frame instead of formatting a path and looking up a texture per tile.
	var floor_01_tex := _get_texture(_tile_path(theme, "floor_01"))
	var floor_02_tex := _get_texture(_tile_path(theme, "floor_02"))
	var wall_tex := _get_texture(_tile_path(theme, "wall_01"))
	var decor_01_tex := _get_texture(_tile_path(theme, "decor_01"))
	var decor_02_tex := _get_texture(_tile_path(theme, "decor_02"))
	# z-order 1: ground tiles (floor_01 base + deterministic sparse floor_02 variants).
	for row in range(1, GRID_ROWS - 1):
		for col in range(1, GRID_COLS - 1):
			var kind := "floor_02" if _scene_floor02.has(Vector2i(col, row)) else "floor_01"
			_draw_tile(floor_02_tex if kind == "floor_02" else floor_01_tex, kind, col, row)
	# z-order 2: decor tiles (4-8 deterministic placements per room).
	for entry in _scene_decor:
		var cell: Vector3i = entry
		_draw_tile(decor_01_tex if cell.z == 0 else decor_02_tex, "decor_01" if cell.z == 0 else "decor_02", cell.x, cell.y)
	# z-order 3: wall tiles (top row, bottom row, left / right columns).
	for col in GRID_COLS:
		_draw_tile(wall_tex, "wall_01", col, 0)
		_draw_tile(wall_tex, "wall_01", col, GRID_ROWS - 1)
	for row in range(1, GRID_ROWS - 1):
		_draw_tile(wall_tex, "wall_01", 0, row)
		_draw_tile(wall_tex, "wall_01", GRID_COLS - 1, row)

func _draw_door(theme: String) -> void:
	var exit_pos := Vector2(float(_bridge.call("ExitX")), float(_bridge.call("ExitY")))
	var door_open := bool(_bridge.call("DoorOpen"))
	var path := (DOOR_OPEN_PATH if door_open else DOOR_CLOSED_PATH) % theme
	var tex := _get_texture(path)
	# Top-down 32 x 64 T1 sliding door at x = exit.x + 28, y = exit.y - 32 (art/ART.md 3.7.0 §2.6), on the right wall band.
	var rect := Rect2(exit_pos.x + 28.0, exit_pos.y - 32.0, 32.0, 64.0)
	if tex != null:
		draw_texture_rect(tex, rect, false)
	else:
		var color := Color8(57, 255, 136) if door_open else Color8(255, 59, 92)
		draw_rect(Rect2(exit_pos - Vector2(20.0, 32.0), Vector2(40.0, 64.0)), color, false, 2.0)

func _enemy_sprite_info(enemy_id: String) -> Dictionary:
	if _enemy_sprite_info_cache.has(enemy_id):
		return _enemy_sprite_info_cache[enemy_id]
	var info := _enemy_sprite_info_uncached(enemy_id)
	_enemy_sprite_info_cache[enemy_id] = info
	return info

func _enemy_sprite_info_uncached(enemy_id: String) -> Dictionary:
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

func _draw_enemies(player_pos: Vector2, elapsed: float) -> void:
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
		var rect := Rect2(pos - pivot, Vector2(size, size))
		if tex != null:
			draw_texture_rect(tex, rect, false)
			if is_boss and int(_bridge.call("EnemyBossPhase", i)) >= 2:
				# Phase 2 permanent electric-purple #9d4edd overlay (alpha ~0.25) over the whole frame.
				draw_texture_rect(tex, rect, false, BOSS_PHASE2_TINT)
		else:
			draw_circle(pos, ENEMY_DRAW_RADIUS, ENEMY_FALLBACK_COLOR)

		# White flash overlay (EH-1): only while the configured hitFlashMs > 0; hit frame timing is independent.
		var flash_remaining := float(_bridge.call("EnemyHitFlashRemainingMs", i))
		var flash_ms := float(_bridge.call("EnemyHitFlashMs", i))
		if tex != null and flash_ms > 0.0 and flash_remaining > 0.0:
			_pending_flashes.append({"path": tex_path, "rect": rect})
		# Phase-switch white flash (200 ms, same body-mask overlay as the hit flash; hit flash rules unchanged).
		if is_boss and tex != null and _boss_phase_flash_start_ms >= 0.0 and elapsed - _boss_phase_flash_start_ms < BOSS_PHASE_FLASH_MS:
			_pending_flashes.append({"path": tex_path, "rect": rect})

		# Boss hides the 4 px world-layer bar and uses only the HUD top Boss bar (4.10.7).
		if not is_boss:
			var hp := int(_bridge.call("EnemyHp", i))
			var max_hp := int(_bridge.call("EnemyMaxHp", i))
			var bar_w := ENEMY_BAR_WIDTH
			var bar_y := rect.position.y - 8.0
			draw_rect(Rect2(pos.x - bar_w * 0.5, bar_y, bar_w, 4.0), ENEMY_BAR_BG_COLOR)
			if max_hp > 0:
				draw_rect(Rect2(pos.x - bar_w * 0.5, bar_y, bar_w * float(hp) / float(max_hp), 4.0), ENEMY_BAR_FILL_COLOR)

# ---------- boss telegraphs / enemy bullets (docs/design/roguelike-core.md 0.4.2 4.10.4 / 4.10.7) ----------
# All warnings are geometry primitives (no text, no new textures) read from bridge fields each frame; the
# Boss index is rescanned every frame and every vertex is recomputed from the current Boss position.

func _draw_boss_telegraphs(map_size: Vector2) -> void:
	var boss_index := -1
	var count := int(_bridge.call("EnemyCount"))
	for i in count:
		if str(_bridge.call("EnemyId", i)).begins_with("enemy.boss_"):
			boss_index = i
			break
	if boss_index < 0 or str(_bridge.call("EnemyBossAttackState", boss_index)) != "telegraph":
		return
	var boss_pos := Vector2(float(_bridge.call("EnemyX", boss_index)), float(_bridge.call("EnemyY", boss_index)))
	match str(_bridge.call("EnemyBossAttackType", boss_index)):
		"fan":
			_draw_fan_telegraph(boss_pos, boss_index)
		"ring":
			_draw_ring_telegraph(boss_pos)
		"dash":
			_draw_dash_telegraph(boss_pos, boss_index, map_size)
		"summon":
			_draw_summon_telegraph(boss_index)

func _draw_fan_telegraph(boss_pos: Vector2, index: int) -> void:
	var dir := Vector2(float(_bridge.call("EnemyBossLockDirX", index)), float(_bridge.call("EnemyBossLockDirY", index)))
	if dir.length_squared() <= 0.000001:
		return
	dir = dir.normalized()
	var half := deg_to_rad(float(int(_bridge.call("EnemyBossAttackSpreadDeg", index))) * 0.5)
	var base_angle := atan2(dir.y, dir.x)
	var points := PackedVector2Array([boss_pos])
	var segments := 16
	for s in segments + 1:
		var angle := base_angle - half + 2.0 * half * float(s) / float(segments)
		points.append(boss_pos + Vector2(cos(angle), sin(angle)) * BOSS_FAN_WARN_RADIUS)
	draw_colored_polygon(points, BOSS_TELEGRAPH_FILL)
	var left := base_angle - half
	var right := base_angle + half
	draw_line(boss_pos, boss_pos + Vector2(cos(left), sin(left)) * BOSS_FAN_WARN_RADIUS, BOSS_TELEGRAPH_LINE, 2.0)
	draw_line(boss_pos, boss_pos + Vector2(cos(right), sin(right)) * BOSS_FAN_WARN_RADIUS, BOSS_TELEGRAPH_LINE, 2.0)
	if half > 0.0001:
		draw_arc(boss_pos, BOSS_FAN_WARN_RADIUS, left, right, 24, BOSS_TELEGRAPH_LINE, 2.0)

func _draw_ring_telegraph(boss_pos: Vector2) -> void:
	draw_circle(boss_pos, BOSS_RING_WARN_RADIUS, BOSS_TELEGRAPH_FILL)
	draw_arc(boss_pos, BOSS_RING_WARN_RADIUS, 0.0, TAU, 48, BOSS_TELEGRAPH_LINE, 2.0)

# Dash corridor: length = min(dashSpeed x dashDurationMs, distance to the map edge, distance to the first
# obstacle body along the locked direction) from Core (docs/design/roguelike-core.md 4.10.7 / 4.11.2, same
# obstacles as the collision layer); the corridor polygon is clipped to the map rectangle and rebuilt from
# the current Boss position every frame.
func _draw_dash_telegraph(boss_pos: Vector2, index: int, map_size: Vector2) -> void:
	var dir := Vector2(float(_bridge.call("EnemyBossLockDirX", index)), float(_bridge.call("EnemyBossLockDirY", index)))
	if dir.length_squared() <= 0.000001:
		return
	dir = dir.normalized()
	var dash_speed := float(int(_bridge.call("EnemyBossAttackDashSpeed", index)))
	var dash_duration := float(int(_bridge.call("EnemyBossAttackDashDurationMs", index)))
	var cfg_length := dash_speed * dash_duration / 1000.0
	var length := float(_bridge.call("EnemyBossDashCorridorLength", index, cfg_length))
	if length <= 0.0:
		return
	var perp := Vector2(-dir.y, dir.x) * BOSS_DASH_WARN_HALF_WIDTH
	var end_pos := boss_pos + dir * length
	var poly := PackedVector2Array([boss_pos + perp, boss_pos - perp, end_pos - perp, end_pos + perp])
	poly = _clip_polygon_to_map(poly, map_size)
	if poly.size() < 3:
		return
	draw_colored_polygon(poly, BOSS_TELEGRAPH_FILL)
	for i in poly.size():
		draw_line(poly[i], poly[(i + 1) % poly.size()], BOSS_TELEGRAPH_LINE, 2.0)
	draw_line(boss_pos, end_pos, BOSS_TELEGRAPH_LINE, 1.0)

func _clip_polygon_to_map(poly: PackedVector2Array, map_size: Vector2) -> PackedVector2Array:
	var out := _clip_polygon_axis(poly, 0, 0.0, true)
	out = _clip_polygon_axis(out, 0, map_size.x, false)
	out = _clip_polygon_axis(out, 1, 0.0, true)
	out = _clip_polygon_axis(out, 1, map_size.y, false)
	return out

func _clip_polygon_axis(poly: PackedVector2Array, axis: int, boundary: float, keep_greater: bool) -> PackedVector2Array:
	var out := PackedVector2Array()
	if poly.is_empty():
		return out
	var prev := poly[poly.size() - 1]
	var prev_value := prev.x if axis == 0 else prev.y
	var prev_inside := prev_value >= boundary if keep_greater else prev_value <= boundary
	for point in poly:
		var value := point.x if axis == 0 else point.y
		var inside := value >= boundary if keep_greater else value <= boundary
		if inside != prev_inside:
			var denom := value - prev_value
			if absf(denom) > 0.000001:
				var t := (boundary - prev_value) / denom
				out.append(prev.lerp(point, t))
		if inside:
			out.append(point)
		prev = point
		prev_value = value
		prev_inside = inside
	return out

# Summon markers read the legal landing points from Core (docs/design/roguelike-core.md 4.11.3): the bridge
# previews the same FindSummonPoints result the release will spawn; skipped summons draw nothing.
func _draw_summon_telegraph(index: int) -> void:
	var point_count := int(_bridge.call("EnemyBossSummonPointCount", index))
	for i in point_count:
		var marker := Vector2(
			float(_bridge.call("EnemyBossSummonPointX", index, i)),
			float(_bridge.call("EnemyBossSummonPointY", index, i)))
		draw_circle(marker, BOSS_SUMMON_MARKER_RADIUS, BOSS_TELEGRAPH_FILL)
		draw_arc(marker, BOSS_SUMMON_MARKER_RADIUS, 0.0, TAU, 16, BOSS_TELEGRAPH_LINE, 2.0)

func _draw_player(player_pos: Vector2, elapsed: float) -> void:
	var hold := _weapon_hold()
	var frame := 1
	var path := ""
	var bob_y := 0.0
	if _player_walking:
		# Walk frame phase is aligned to the moment walking began (direction switches keep the phase).
		var elapsed_walk := elapsed - _player_walk_start_ms if _player_walk_start_ms >= 0.0 else 0.0
		frame = int(maxf(elapsed_walk, 0.0) / PLAYER_WALK_FRAME_MS) % 4 + 1
		path = PLAYER_WALK_PATH % [hold, _player_dir, frame]
		bob_y = _player_bob_offset(elapsed)
	else:
		frame = int(elapsed / PLAYER_IDLE_FRAME_MS) % 2 + 1
		path = PLAYER_IDLE_PATH % [hold, _player_dir, frame]
	var tex := _get_texture(path)
	# Body bob only shifts the presentation rect, player_pos is never modified.
	var rect := Rect2(player_pos - PLAYER_PIVOT + Vector2(0.0, bob_y), Vector2(PLAYER_SPRITE_SIZE, PLAYER_SPRITE_SIZE))
	if tex != null:
		draw_texture_rect(tex, rect, false)
	else:
		draw_circle(player_pos + Vector2(0.0, bob_y), PLAYER_DRAW_RADIUS, PLAYER_FALLBACK_COLOR)

func _weapon_id() -> String:
	var weapon_id := str(_bridge.call("CurrentWeaponId"))
	if weapon_id.begins_with("weapon."):
		weapon_id = weapon_id.substr(7)
	if weapon_id == "":
		var icon := str(_bridge.call("WeaponIcon"))
		if icon != "":
			weapon_id = icon.get_file().trim_prefix("weapon_").trim_suffix(".png")
	return weapon_id

# Current weapon hold set ("one" / "two") from the bridge; unknown / missing values fall back to "one".
func _weapon_hold() -> String:
	var hold := str(_bridge.call("WeaponHold", _weapon_id()))
	if hold != "one" and hold != "two":
		return "one"
	return hold

# Rotation origin = grip-block center of the hand sprite (art/ART.md 3.7.0 §2.5): pistol / smg (5, 10), shotgun (5, 9.5).
func _weapon_grip() -> Vector2:
	if _weapon_id() == "shotgun":
		return WEAPON_GRIP_SHOTGUN
	return WEAPON_GRIP_PISTOL_SMG

func _draw_hand_weapon(player_pos: Vector2, elapsed: float) -> void:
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
	# Walk presentation: weapon follows the same body bob and adds a small sway angle (0 when idle / still).
	var bob_y := _player_bob_offset(elapsed)
	var hand_pos := player_pos + _hand_offset(_player_dir, _weapon_hold()) + Vector2(0.0, bob_y)
	draw_set_transform(hand_pos, aim_angle + _player_weapon_sway(elapsed), Vector2.ONE)
	draw_texture_rect(tex, Rect2(-grip, draw_size), false)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

func _draw_bullets() -> void:
	var bullet_count := int(_bridge.call("BulletCount"))
	for i in bullet_count:
		var bullet_pos := Vector2(float(_bridge.call("BulletX", i)), float(_bridge.call("BulletY", i)))
		draw_circle(bullet_pos, BULLET_RADIUS, Color(1.0, 0.85, 0.3))

# Enemy bullets (RG-25 / RG-26): danger neon red #ff3b5c with a dark rim so they read differently from
# the amber player bullets; read from the bridge every frame (Core clears them on Boss death / restart).
func _draw_enemy_bullets() -> void:
	var count := int(_bridge.call("EnemyBulletCount"))
	for i in count:
		var pos := Vector2(float(_bridge.call("EnemyBulletX", i)), float(_bridge.call("EnemyBulletY", i)))
		draw_circle(pos, ENEMY_BULLET_RADIUS + 1.0, ENEMY_BULLET_OUTLINE)
		draw_circle(pos, ENEMY_BULLET_RADIUS, ENEMY_BULLET_COLOR)

func _draw_flash_overlays() -> void:
	for entry in _pending_flashes:
		var rect: Rect2 = entry["rect"]
		var path := str(entry["path"])
		var flash_tex := _get_flash_texture(path)
		if flash_tex != null:
			# Normal blend of the approx. body mask at alpha 0.35 (art/ART.md 3.7.0 §2.7).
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

func _draw_world(map_size: Vector2, theme: String) -> void:
	var elapsed := float(_bridge.call("ElapsedMs"))
	_pending_flashes.clear()
	_draw_door(theme)

	# Merchant only exists in shop rooms (RG-11).
	if str(_bridge.call("RoomType")) == "shop":
		var merchant_pos := Vector2(float(_bridge.call("MerchantX")), float(_bridge.call("MerchantY")))
		var interact_radius := float(_bridge.call("MerchantInteractRadius"))
		draw_circle(merchant_pos, interact_radius, Color(1.0, 0.85, 0.4, 0.10))
		draw_arc(merchant_pos, interact_radius, 0.0, TAU, 32, Color(1.0, 0.85, 0.4, 0.6), 2.0)
		# 4-frame idle loop (art/ART.md 3.7.0 §2.4.1): (ElapsedMs / 300) % 4 + 1; a missing frame draws a plain circle placeholder.
		var merchant_frame := int(elapsed / MERCHANT_IDLE_FRAME_MS) % MERCHANT_IDLE_FRAME_COUNT + 1
		var merchant_tex := _get_texture(MERCHANT_IDLE_PATH % merchant_frame)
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
	_draw_boss_telegraphs(map_size)
	_draw_enemies(player_pos, elapsed)
	_draw_player(player_pos, elapsed)
	_draw_hand_weapon(player_pos, elapsed)
	_draw_bullets()
	_draw_enemy_bullets()
	_draw_flash_overlays()

# 9-slice / 3-slice UI drawing (docs/design/roguelike-assets.md 1.1.0 §9.3): caps stay 1:1, only the middle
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

# HUD bar: 3-slice frame (left / right caps 1:1) then a proportionally cropped fill inside the inner cavity
# (HP: source (0, 0, 64 * ratio, 7) -> target (21, 20, 223 * ratio, 7); the 8th source row is cropped off).
func _draw_hud_bar(slot: Rect2, inner: Rect2, frame_tex: Texture2D, fill_path: String, cap_left: float, cap_right: float, ratio: float) -> void:
	_draw_nine_slice(frame_tex, slot, cap_left, 0.0, cap_right, 0.0)
	if ratio <= 0.0 or inner.size.x <= 0.0 or inner.size.y <= 0.0:
		return
	var fill_tex := _get_texture(fill_path)
	if fill_tex == null:
		return
	var src_w := float(fill_tex.get_width()) * ratio
	var src_h := minf(float(fill_tex.get_height()), inner.size.y)
	draw_texture_rect_region(fill_tex, Rect2(inner.position.x, inner.position.y, inner.size.x * ratio, inner.size.y), Rect2(0.0, 0.0, src_w, src_h))

# XP fill (docs/design/roguelike-assets.md 1.1.0 §9.3.2): 16 px segments tiled 1:1, never scaled:
# n = clamp(round(ratio * 223 / 16), 0, 14), fw = min(223, n * 16); each tile copies the source
# (0, 0, 16, 7) segment to (21 + k * 16, 44, 16, 7); the cut only falls on 16 px boundaries.
func _draw_xp_fill(inner: Rect2, fill_path: String, ratio: float) -> void:
	if ratio <= 0.0 or inner.size.x <= 0.0 or inner.size.y <= 0.0:
		return
	var fill_tex := _get_texture(fill_path)
	if fill_tex == null:
		return
	var n := clampi(int(round(ratio * inner.size.x / HUD_XP_SEGMENT)), 0, HUD_XP_SEGMENT_COUNT)
	if n <= 0:
		return
	var fw := minf(inner.size.x, float(n) * HUD_XP_SEGMENT)
	var seg_h := minf(float(fill_tex.get_height()), inner.size.y)
	for k in n:
		var x := inner.position.x + float(k) * HUD_XP_SEGMENT
		var w := minf(HUD_XP_SEGMENT, inner.position.x + fw - x)
		if w <= 0.0:
			break
		draw_texture_rect_region(fill_tex, Rect2(x, inner.position.y, w, inner.size.y), Rect2(0.0, 0.0, w, seg_h))

# Boss bar (docs/design/roguelike-assets.md 1.1.0 §9.3.2.1): first alive enemy whose id starts with
# "enemy.boss_"; frame 1:1 at (400, 16, 160, 16), inner cavity (414, 20, 132, 7).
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

# ---------- UI text / widget helpers (IT-004 plan 1 ten-colour palette) ----------

func _text_width(font: Font, text: String, font_size: int) -> float:
	return font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x

func _draw_centered_text(font: Font, center_x: float, baseline_y: float, text: String, font_size: int, color: Color) -> void:
	var text_w := _text_width(font, text, font_size)
	draw_string(font, Vector2(center_x - text_w * 0.5, baseline_y), text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, color)

func _draw_right_text(font: Font, right_x: float, baseline_y: float, text: String, font_size: int, color: Color) -> void:
	var text_w := _text_width(font, text, font_size)
	draw_string(font, Vector2(right_x - text_w, baseline_y), text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, color)

# Baseline y that vertically centres a text line on center_y (used by the 32 x 32 choice badge number).
func _centered_baseline(font: Font, font_size: int, center_y: float) -> float:
	return center_y + (font.get_ascent(font_size) - font.get_descent(font_size)) * 0.5

func _draw_diamond(center: Vector2, radius: int, color: Color) -> void:
	for dy in range(-radius, radius + 1):
		var half := radius - absi(dy)
		draw_rect(Rect2(center.x - float(half), center.y + float(dy), float(half * 2 + 1), 1.0), color)

func _draw_coin(top_left: Vector2) -> void:
	# 7 x 7 diamond coin (rows 1 / 3 / 5 / 7 / 5 / 3 / 1) = diamond radius 3.
	_draw_diamond(top_left + Vector2(3.0, 3.0), 3, UI_COLOR_WARM)

func _draw_dot_row(x_start: float, x_end: float, y: float, color: Color) -> void:
	var x := x_start
	while x <= x_end:
		draw_rect(Rect2(x, y, 2.0, 2.0), color)
		x += 8.0

func _draw_box_stroke(rect: Rect2, color: Color) -> void:
	draw_rect(Rect2(rect.position.x, rect.position.y, rect.size.x, 1.0), color)
	draw_rect(Rect2(rect.position.x, rect.position.y + rect.size.y - 1.0, rect.size.x, 1.0), color)
	draw_rect(Rect2(rect.position.x, rect.position.y, 1.0, rect.size.y), color)
	draw_rect(Rect2(rect.position.x + rect.size.x - 1.0, rect.position.y, 1.0, rect.size.y), color)

# 1 px outline with the outer corner pixels cut (plan-1 1 px chamfer; equipped shop card overlay).
func _draw_chamfer_stroke(rect: Rect2, color: Color) -> void:
	draw_rect(Rect2(rect.position.x + 1.0, rect.position.y, rect.size.x - 2.0, 1.0), color)
	draw_rect(Rect2(rect.position.x + 1.0, rect.position.y + rect.size.y - 1.0, rect.size.x - 2.0, 1.0), color)
	draw_rect(Rect2(rect.position.x, rect.position.y + 1.0, 1.0, rect.size.y - 2.0), color)
	draw_rect(Rect2(rect.position.x + rect.size.x - 1.0, rect.position.y + 1.0, 1.0, rect.size.y - 2.0), color)

func _draw_corner_brackets(rect: Rect2, inset: float, length: float, color: Color) -> void:
	var x0 := rect.position.x + inset
	var y0 := rect.position.y + inset
	var x1 := rect.position.x + rect.size.x - 1.0 - inset
	var y1 := rect.position.y + rect.size.y - 1.0 - inset
	draw_rect(Rect2(x0, y0, length, 1.0), color)
	draw_rect(Rect2(x0, y0, 1.0, length), color)
	draw_rect(Rect2(x1 - length + 1.0, y0, length, 1.0), color)
	draw_rect(Rect2(x1, y0, 1.0, length), color)
	draw_rect(Rect2(x0, y1, length, 1.0), color)
	draw_rect(Rect2(x0, y1 - length + 1.0, 1.0, length), color)
	draw_rect(Rect2(x1 - length + 1.0, y1, length, 1.0), color)
	draw_rect(Rect2(x1, y1 - length + 1.0, 1.0, length), color)

# Keycap: deep bg + 1 px #7d95a8 border + 1 px top #24313f line; 14 px text; width = text width + 8 px.
func _draw_keycap(font: Font, x: float, y: float, height: float, label: String) -> float:
	var width := _text_width(font, label, 14) + 8.0
	draw_rect(Rect2(x, y, width, height), UI_COLOR_BG)
	_draw_box_stroke(Rect2(x, y, width, height), UI_COLOR_SUB)
	draw_rect(Rect2(x + 1.0, y + 1.0, width - 2.0, 1.0), UI_COLOR_LINE)
	draw_string(font, Vector2(x + 4.0, y + height - 4.0), label, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, UI_COLOR_TEXT)
	return width

# Price chip: deep bg + 1 px warm border; optional 7 x 7 coin at (x + 8, y + h / 2 - 4);
# text right-aligned at (x + w - 9, y + h - 8) with 16 px warm type.
func _draw_price_chip(font: Font, rect: Rect2, text: String, show_coin: bool) -> void:
	draw_rect(rect, UI_COLOR_BG)
	_draw_box_stroke(rect, UI_COLOR_WARM)
	if show_coin:
		_draw_coin(Vector2(rect.position.x + 8.0, rect.position.y + rect.size.y * 0.5 - 4.0))
	_draw_right_text(font, rect.position.x + rect.size.x - 9.0, rect.position.y + rect.size.y - 8.0, text, 16, UI_COLOR_WARM)

# Choice card skill icon frame: face #1d2836 + 1 px line + inset-4 line + inset-4 corner brackets (#7d95a8, length 6).
func _draw_icon_frame(rect: Rect2) -> void:
	draw_rect(rect, UI_COLOR_FACE)
	_draw_box_stroke(rect, UI_COLOR_LINE)
	_draw_box_stroke(rect.grow(-4.0), UI_COLOR_LINE)
	_draw_corner_brackets(rect, 4.0, 6.0, UI_COLOR_SUB)

# Shop product icon frame: face #1d2836 + 1 px line + inset-2 corner brackets (#7d95a8, length 4).
func _draw_weapon_icon_frame(rect: Rect2) -> void:
	draw_rect(rect, UI_COLOR_FACE)
	_draw_box_stroke(rect, UI_COLOR_LINE)
	_draw_corner_brackets(rect, 2.0, 4.0, UI_COLOR_SUB)

# Word / CJK-aware greedy wrap measured with font.get_string_size; hard cap at max_lines.
func _wrap_text_lines(font: Font, text: String, max_width: float, font_size: int, max_lines: int) -> PackedStringArray:
	var lines := PackedStringArray()
	if text == "":
		return lines
	for paragraph in text.split("\n"):
		var tokens := PackedStringArray()
		var ascii_token := ""
		for i in paragraph.length():
			var ch := paragraph.substr(i, 1)
			var code := ch.unicode_at(0)
			if code > 32 and code < 128:
				ascii_token += ch
				continue
			if ascii_token != "":
				tokens.append(ascii_token)
				ascii_token = ""
			tokens.append(ch)
		if ascii_token != "":
			tokens.append(ascii_token)
		var line := ""
		for token in tokens:
			var candidate := line + token
			if line != "" and _text_width(font, candidate, font_size) > max_width:
				lines.append(line.strip_edges(false, true))
				if lines.size() >= max_lines:
					return lines
				line = "" if token == " " else token
			elif line != "" or token != " ":
				line = candidate
		if line != "":
			lines.append(line.strip_edges(false, true))
			if lines.size() >= max_lines:
				return lines
	return lines

func _draw_hud(map_size: Vector2) -> void:
	var font := _get_font()
	var hp := int(_bridge.call("PlayerHp"))
	var max_hp := int(_bridge.call("PlayerMaxHp"))
	var hp_ratio := clampf(float(hp) / float(maxi(1, max_hp)), 0.0, 1.0)
	var hud_frame_tex := _get_texture(UI_HUD_BAR_FRAME_PATH)
	_draw_hud_bar(HUD_HP_SLOT, HUD_HP_INNER, hud_frame_tex, UI_HUD_BAR_FILL_HP_PATH, HUD_BAR_CAP_LEFT, HUD_BAR_CAP_RIGHT, hp_ratio)
	# HP text sits outside the bar on the right: left baseline (264, 29), 14 px, #e6eef3.
	draw_string(font, Vector2(264.0, 29.0), "HP %d/%d" % [hp, max_hp], HORIZONTAL_ALIGNMENT_LEFT, -1, 14, UI_COLOR_TEXT)

	var xp := int(_bridge.call("Xp"))
	var xp_need := int(_bridge.call("XpToNextLevel"))
	var level := int(_bridge.call("Level"))
	var xp_ratio := 0.0 if xp_need <= 0 else clampf(float(xp) / float(xp_need), 0.0, 1.0)
	_draw_nine_slice(hud_frame_tex, HUD_XP_SLOT, HUD_BAR_CAP_LEFT, 0.0, HUD_BAR_CAP_RIGHT, 0.0)
	_draw_xp_fill(HUD_XP_INNER, UI_HUD_BAR_FILL_XP_PATH, xp_ratio)
	var xp_text := "Lv %d  XP %d/%d" % [level, xp, xp_need] if xp_need > 0 else "Lv %d  XP MAX" % level
	# XP text: left baseline (264, 53), 12 px, #4fd6de.
	draw_string(font, Vector2(264.0, 53.0), xp_text, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, UI_COLOR_ACCENT)

	_draw_boss_bar()

	# Gold / weapon line: 5 x 5 warm diamond, centre (18, 70) + text baseline (24, 80), 15 px, #e3c98f.
	_draw_diamond(Vector2(18.0, 70.0), 2, UI_COLOR_WARM)
	var gold := int(_bridge.call("Gold"))
	var weapon_line := "Gold %d   %s Lv %d/%d" % [
		gold,
		str(_bridge.call("CurrentWeaponName")),
		int(_bridge.call("WeaponLevel")),
		int(_bridge.call("WeaponMaxLevel")),
	]
	draw_string(font, Vector2(24.0, 80.0), weapon_line, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, UI_COLOR_WARM)

	# Room line: left baseline (16, 528), 13 px, #e6eef3.
	var room_line := "Ch %d  Room %d  %s  [%s]  %s  %d ms" % [
		int(_bridge.call("ChapterIndex")) + 1,
		int(_bridge.call("RoomIndex")) + 1,
		str(_bridge.call("RoomId")),
		str(_bridge.call("RoomType")),
		"CLEARED" if bool(_bridge.call("RoomCleared")) else "FIGHT",
		int(_bridge.call("ElapsedMs")),
	]
	draw_string(font, Vector2(16.0, 528.0), room_line, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, UI_COLOR_TEXT)

	# Owned skills / buffs line: left baseline (16, 504), 12 px, #7d95a8; only when something is owned.
	var owned := PackedStringArray()
	for i in int(_bridge.call("OwnedSkillCount")):
		owned.append("%s x%d" % [str(_bridge.call("OwnedSkillName", i)), int(_bridge.call("OwnedSkillStacks", i))])
	for i in int(_bridge.call("OwnedBuffCount")):
		owned.append("[buff] %s x%d" % [str(_bridge.call("OwnedBuffName", i)), int(_bridge.call("OwnedBuffStacks", i))])
	if owned.size() > 0:
		draw_string(font, Vector2(16.0, 504.0), ", ".join(owned), HORIZONTAL_ALIGNMENT_LEFT, map_size.x - 32.0, 12, UI_COLOR_SUB)

func _draw_choice_ui(map_size: Vector2) -> void:
	var count := int(_bridge.call("ChoiceCount"))
	if count <= 0:
		return
	var font := _get_font()
	draw_rect(Rect2(Vector2.ZERO, map_size), Color(0.0, 0.0, 0.0, 0.55))
	# Title: centred baseline (480, 96), 22 px, #e3c98f; 5 x 5 warm diamonds at y = 88, x = 480 +/- (w / 2 + 18).
	var title := "Level Up! Choose a skill  [1-%d]" % count
	var title_w := _text_width(font, title, 22)
	_draw_centered_text(font, 480.0, 96.0, title, 22, UI_COLOR_WARM)
	_draw_diamond(Vector2(480.0 - title_w * 0.5 - 18.0, 88.0), 2, UI_COLOR_WARM)
	_draw_diamond(Vector2(480.0 + title_w * 0.5 + 18.0, 88.0), 2, UI_COLOR_WARM)
	# Cards: 240 x 248 at x = 96 / 360 / 624 (start_x = (960 - total_w) / 2, gap 24), y = 176.
	var total_w := CARD_SIZE.x * count + CARD_GAP * (count - 1)
	var start_x := (map_size.x - total_w) * 0.5
	var top_y := (map_size.y - CARD_SIZE.y) * 0.5 + 30.0
	var card_tex := _get_texture(UI_CHOICE_CARD_PATH)
	var badge_tex := _get_texture(UI_CHOICE_BADGE_PATH)
	for i in count:
		var rect := Rect2(start_x + i * (CARD_SIZE.x + CARD_GAP), top_y, CARD_SIZE.x, CARD_SIZE.y)
		# Card 9-slice: margins L12 T12 R12 B12 (middle 72 x 104 -> 216 x 224).
		_draw_nine_slice(card_tex, rect, CHOICE_CARD_MARGIN, CHOICE_CARD_MARGIN, CHOICE_CARD_MARGIN, CHOICE_CARD_MARGIN)
		# Badge 16 x 16 at an exact 2x integer scale in the 32 x 32 slot at (+8, +8).
		if badge_tex != null:
			draw_texture_rect(badge_tex, Rect2(rect.position + Vector2(8.0, 8.0), Vector2(32.0, 32.0)), false)
		var number_text := str(i + 1)
		_draw_centered_text(font, rect.position.x + 24.0, _centered_baseline(font, 18, rect.position.y + 24.0), number_text, 18, UI_COLOR_WARM)
		# Skill icon frame 96 x 96 at (+72, +16) with the 32 x 32 icon drawn at 3x nearest on top.
		var icon_rect := Rect2(rect.position + Vector2(72.0, 16.0), Vector2(96.0, 96.0))
		_draw_icon_frame(icon_rect)
		var icon := _get_texture(str(_bridge.call("ChoiceSkillIcon", i)))
		if icon != null:
			draw_texture_rect(icon, icon_rect, false)
		# Separator: y = card.y + 120, x = card.x + 16 .. card.x + 223 (208 px), 1 px #24313f.
		draw_rect(Rect2(rect.position.x + 16.0, rect.position.y + 120.0, 208.0, 1.0), UI_COLOR_LINE)
		draw_string(font, rect.position + Vector2(16.0, 144.0), str(_bridge.call("ChoiceSkillName", i)), HORIZONTAL_ALIGNMENT_LEFT, -1, 18, UI_COLOR_TEXT)
		var stack_text := "Stacks %d/%d  %s" % [
			int(_bridge.call("ChoiceSkillStacks", i)),
			int(_bridge.call("ChoiceSkillMaxStacks", i)),
			str(_bridge.call("ChoiceSkillFamily", i)),
		]
		draw_string(font, rect.position + Vector2(16.0, 164.0), stack_text, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, UI_COLOR_SUB)
		var desc_lines := _wrap_text_lines(font, str(_bridge.call("ChoiceSkillDesc", i)), rect.size.x - 32.0, 13, 3)
		for k in desc_lines.size():
			draw_string(font, rect.position + Vector2(16.0, 192.0 + float(k) * 16.0), desc_lines[k], HORIZONTAL_ALIGNMENT_LEFT, -1, 13, UI_COLOR_TEXT)

func _draw_merchant_ui(map_size: Vector2) -> void:
	if not bool(_bridge.call("MerchantOpen")):
		return
	var font := _get_font()
	draw_rect(Rect2(Vector2.ZERO, map_size), Color(0.0, 0.0, 0.0, 0.5))
	var panel := SHOP_PANEL_RECT
	# Shop panel 9-slice: margins L24 T24 R24 B24 (middle 112 x 80 -> 464 x 288).
	_draw_nine_slice(_get_texture(UI_SHOP_PANEL_PATH), panel, SHOP_PANEL_MARGIN, SHOP_PANEL_MARGIN, SHOP_PANEL_MARGIN, SHOP_PANEL_MARGIN)

	# Title bar: Merchant baseline (248, 136), 20 px; 7 x 7 coin at (654, 124); gold right-aligned (712, 136), 16 px.
	draw_string(font, Vector2(248.0, 136.0), "Merchant", HORIZONTAL_ALIGNMENT_LEFT, -1, 20, UI_COLOR_WARM)
	_draw_coin(Vector2(654.0, 124.0))
	_draw_right_text(font, 712.0, 136.0, "%d" % int(_bridge.call("Gold")), 16, UI_COLOR_WARM)
	# Separator (248, 152) .. (711, 152) and 2 x 2 dot row y = 156 every 8 px to x <= 704.
	draw_rect(Rect2(248.0, 152.0, 464.0, 1.0), UI_COLOR_LINE)
	_draw_dot_row(248.0, 704.0, 156.0, UI_COLOR_LINE)

	var row_tex := _get_texture(UI_SHOP_ROW_PATH)
	var stock_count := int(_bridge.call("StockCount"))
	var visible_cards := mini(stock_count, SHOP_CARD_SLOTS)
	for i in visible_cards:
		# Product cards: 464 x 80 at x = 248, y = 168 / 256; 9-slice margins L12 T7 R12 B7.
		var card_rect := Rect2(SHOP_CARD_X, SHOP_CARD_TOP + float(i) * SHOP_CARD_STEP, SHOP_CARD_WIDTH, SHOP_CARD_HEIGHT)
		var owned := bool(_bridge.call("StockOwned", i))
		_draw_nine_slice(row_tex, card_rect, SHOP_ROW_MARGIN_LEFT, SHOP_ROW_MARGIN_TOP, SHOP_ROW_MARGIN_LEFT, SHOP_ROW_MARGIN_TOP)
		if owned:
			# Equipped state: 1 px chamfered #4fd6de outline + #4fd6de corner brackets overlay.
			_draw_chamfer_stroke(card_rect, UI_COLOR_ACCENT)
			_draw_corner_brackets(card_rect, 4.0, 6.0, UI_COLOR_ACCENT)
		else:
			_draw_corner_brackets(card_rect, 4.0, 6.0, UI_COLOR_LINE)
		# Keycap 24 x 24 at (card.x + 8, card.y + 28); label baseline (card.x + 12, card.y + 48).
		_draw_keycap(font, card_rect.position.x + 8.0, card_rect.position.y + 28.0, 24.0, str(i + 1))
		# Icon frame 64 x 64 at (+40, +8); weapon image 64 x 32 drawn 1:1 at (+40, +24).
		_draw_weapon_icon_frame(Rect2(card_rect.position.x + 40.0, card_rect.position.y + 8.0, 64.0, 64.0))
		var icon := _get_texture(str(_bridge.call("StockIcon", i)))
		if icon != null:
			draw_texture_rect(icon, Rect2(card_rect.position.x + 40.0, card_rect.position.y + 24.0, 64.0, 32.0), false)
		# Name baseline (+120, +40), 16 px, #e6eef3; sub line (+120, +62), 13 px, #7d95a8.
		draw_string(font, Vector2(card_rect.position.x + 120.0, card_rect.position.y + 40.0), str(_bridge.call("StockName", i)), HORIZONTAL_ALIGNMENT_LEFT, -1, 16, UI_COLOR_TEXT)
		var sub_line := "Lv %d  DMG %d" % [int(_bridge.call("StockLevel", i)), int(_bridge.call("StockDamage", i))]
		draw_string(font, Vector2(card_rect.position.x + 120.0, card_rect.position.y + 62.0), sub_line, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, UI_COLOR_SUB)
		if owned:
			# Equipped label 132 x 24 at (+320, +28); EQUIPPED baseline (label.x + 3, label.y + 18), 16 px.
			var label_rect := Rect2(card_rect.position.x + 320.0, card_rect.position.y + 28.0, 132.0, 24.0)
			draw_rect(label_rect, UI_COLOR_BG)
			_draw_box_stroke(label_rect, UI_COLOR_ACCENT)
			draw_string(font, Vector2(card_rect.position.x + 323.0, card_rect.position.y + 46.0), "EQUIPPED", HORIZONTAL_ALIGNMENT_LEFT, -1, 16, UI_COLOR_ACCENT)
		else:
			# Price chip 72 x 32 at (+380, +24).
			var chip_rect := Rect2(card_rect.position.x + 380.0, card_rect.position.y + 24.0, 72.0, 32.0)
			_draw_price_chip(font, chip_rect, str(int(_bridge.call("StockPrice", i))), true)

	# Upgrade card: separator (248, 344) .. (711, 344); card 464 x 48 at (248, 352); 9-slice L12 T7 R12 B7.
	draw_rect(Rect2(248.0, 344.0, 464.0, 1.0), UI_COLOR_LINE)
	var upgrade_rect := Rect2(SHOP_CARD_X, SHOP_UPGRADE_Y, SHOP_CARD_WIDTH, SHOP_UPGRADE_HEIGHT)
	_draw_nine_slice(row_tex, upgrade_rect, SHOP_ROW_MARGIN_LEFT, SHOP_ROW_MARGIN_TOP, SHOP_ROW_MARGIN_LEFT, SHOP_ROW_MARGIN_TOP)
	_draw_corner_brackets(upgrade_rect, 4.0, 6.0, UI_COLOR_LINE)
	_draw_keycap(font, 256.0, 364.0, 24.0, "U")
	draw_string(font, Vector2(288.0, 382.0), "Upgrade %s" % str(_bridge.call("CurrentWeaponName")), HORIZONTAL_ALIGNMENT_LEFT, -1, 16, UI_COLOR_TEXT)
	draw_string(font, Vector2(474.0, 382.0), "Lv %d/%d" % [int(_bridge.call("WeaponLevel")), int(_bridge.call("WeaponMaxLevel"))], HORIZONTAL_ALIGNMENT_LEFT, -1, 13, UI_COLOR_SUB)
	var upgrade_chip := Rect2(636.0, 364.0, 64.0, 24.0)
	var upgrade_cost := int(_bridge.call("UpgradeCost"))
	if upgrade_cost < 0:
		_draw_price_chip(font, upgrade_chip, "MAX", false)
	else:
		_draw_price_chip(font, upgrade_chip, str(upgrade_cost), true)

	# Keycap hint bar: keycaps 18 px tall at y = 410..427, hint text baseline y = 426, 13 px; starts at x = 248.
	var hint_x := 248.0
	var hint_segments := [
		["key", "1"], ["key", "2"], ["text", " buy   "], ["key", "U"],
		["text", " upgrade   "], ["key", "E"], ["text", " / "], ["key", "Esc"], ["text", " close"],
	]
	for segment in hint_segments:
		var label := str(segment[1])
		if str(segment[0]) == "key":
			hint_x += _draw_keycap(font, hint_x, 410.0, 18.0, label) + 4.0
		else:
			draw_string(font, Vector2(hint_x, 426.0), label, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, UI_COLOR_SUB)
			hint_x += _text_width(font, label, 13)
	# Total width must stay within the panel content column (x <= 712, width <= 464).
	assert(hint_x <= 712.0, "shop keycap hint bar overflow")

func _draw_end_overlay(_map_size: Vector2) -> void:
	if not _finished:
		return
	if bool(_bridge.call("MerchantOpen")) or int(_bridge.call("ChoiceCount")) > 0:
		return
	var font := _get_font()
	var outcome := str(_bridge.call("OutcomeName"))
	var won := outcome == "Won"
	var outcome_color := UI_COLOR_GREEN if won else UI_COLOR_RED
	var box := END_PANEL_RECT
	# End panel 9-slice: margins L16 T16 R16 B40 (middle 96 x 40 -> 688 x 168; bottom 40 px cap 1:1).
	_draw_nine_slice(_get_texture(UI_END_PANEL_PATH), box, 16.0, 16.0, 16.0, 40.0)
	# Outcome banner 3-slice across the panel top: caps L8 / R8 (middle 112 -> 704).
	var banner_rect := Rect2(box.position.x, box.position.y, END_BANNER_SIZE.x, END_BANNER_SIZE.y)
	if won:
		_draw_nine_slice(_get_texture(UI_END_BANNER_VICTORY_PATH), banner_rect, 8.0, 0.0, 8.0, 0.0)
	else:
		_draw_nine_slice(_get_texture(UI_END_BANNER_DEFEAT_PATH), banner_rect, 8.0, 0.0, 8.0, 0.0)
	# Bottom decoration band (box.y + 192 .. box.y + 219): 1 px top line + deep bg, dot rows, centre diamond.
	var band_x := box.position.x + 4.0
	var band_y := box.position.y + 192.0
	var band_w := box.size.x - 8.0
	draw_rect(Rect2(band_x, band_y, band_w, 1.0), UI_COLOR_LINE)
	draw_rect(Rect2(band_x, band_y + 1.0, band_w, 27.0), UI_COLOR_BG)
	_draw_dot_row(box.position.x + 16.0, 456.0, box.position.y + 204.0, UI_COLOR_LINE)
	_draw_dot_row(504.0, box.position.x + box.size.x - 17.0, box.position.y + 204.0, UI_COLOR_LINE)
	_draw_diamond(Vector2(480.0, box.position.y + 205.0), 2, UI_COLOR_ACCENT)
	# Text: centred baselines (480, box.y + 80 / + 112 / + 160), 34 / 14 / 16 px.
	_draw_centered_text(font, 480.0, box.position.y + 80.0, "VICTORY" if won else "DEFEATED", 34, outcome_color)
	var stats := "Rooms %d   Level ups %d   Skills %d   Buffs %d   Merchant %d" % [
		int(_bridge.call("RoomsCleared")),
		int(_bridge.call("LevelUps")),
		int(_bridge.call("SkillsPicked")),
		int(_bridge.call("BuffsPicked")),
		int(_bridge.call("MerchantBuys")),
	]
	_draw_centered_text(font, 480.0, box.position.y + 112.0, stats, 14, UI_COLOR_TEXT)
	_draw_centered_text(font, 480.0, box.position.y + 160.0, "Press R to restart   Esc to quit", 16, UI_COLOR_WARM)
