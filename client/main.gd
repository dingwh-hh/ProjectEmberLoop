extends Node2D
## Roguelike scene (docs/design/roguelike-core.md, docs/design/roguelike-assets.md).
## Draws rooms / exit door / player / enemies / bullets / ground buff points / merchant / current
## weapon, the level-up three-choice UI and the merchant UI, and forwards input to Core's
## RoguelikeRun through CombatBridge.cs.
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
const PLAYER_SPRITE_PATH := "res://Art/Sprites/player_idle_01.png"
const PLAYER_DRAW_SIZE := 64.0
const WEAPON_SPRITE_PATH := "res://Art/Sprites/weapon_%s.png"
const BUFF_POINT_DRAW_SIZE := 32.0
const MERCHANT_DRAW_SIZE := 96.0
const WEAPON_DRAW_SIZE := Vector2(64.0, 32.0)
const CARD_SIZE := Vector2(200.0, 250.0)
const CARD_GAP := 24.0

var _bridge: Object
var _autoplay := false
var _accumulator := 0.0
var _finished := false
var _enemy_texture: Texture2D
var _merchant_texture: Texture2D
var _textures := {}
var _font: Font

func _ready() -> void:
	_autoplay = OS.get_cmdline_user_args().has("--autoplay")
	_bridge = load("res://CombatBridge.cs").new()
	_bridge.call("InitWithSeed", SEED)
	if _autoplay:
		var summary: String = _bridge.call("RunAutoplayToEnd")
		print(summary)
		get_tree().quit(0)
		return
	_enemy_texture = load("res://Art/Sprites/enemy_a_hit_01.png")
	_merchant_texture = load("res://Art/Sprites/merchant_idle_01.png")
	var system_font := SystemFont.new()
	system_font.font_names = PackedStringArray(["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "sans-serif"])
	_font = system_font
	get_window().size = Vector2i(int(_bridge.call("MapWidth")), int(_bridge.call("MapHeight")))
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

func _weapon_sprite_path() -> String:
	var icon := str(_bridge.call("WeaponIcon"))
	if icon != "":
		return icon
	var weapon_id := str(_bridge.call("CurrentWeaponId"))
	if weapon_id.begins_with("weapon."):
		weapon_id = weapon_id.substr(7)
	return WEAPON_SPRITE_PATH % weapon_id

func _get_font() -> Font:
	return _font if _font != null else ThemeDB.fallback_font

func _draw() -> void:
	if _bridge == null:
		return
	var map_size := Vector2(float(_bridge.call("MapWidth")), float(_bridge.call("MapHeight")))
	draw_rect(Rect2(Vector2.ZERO, map_size), Color(0.08, 0.09, 0.12))
	draw_rect(Rect2(Vector2.ZERO, map_size), Color(0.35, 0.38, 0.45), false, 2.0)
	_draw_world(map_size)
	_draw_hud(map_size)
	_draw_choice_ui(map_size)
	_draw_merchant_ui(map_size)
	_draw_end_overlay(map_size)

func _draw_world(map_size: Vector2) -> void:
	# Exit door: only opens once the room is cleared (shop rooms are open on entry).
	var exit_pos := Vector2(float(_bridge.call("ExitX")), float(_bridge.call("ExitY")))
	var door_radius := float(_bridge.call("DoorRadius"))
	var door_open := bool(_bridge.call("DoorOpen"))
	var door_color := Color(0.35, 0.95, 0.5) if door_open else Color(0.55, 0.25, 0.25)
	draw_circle(exit_pos, door_radius, Color(door_color.r, door_color.g, door_color.b, 0.22))
	draw_arc(exit_pos, door_radius, 0.0, TAU, 32, door_color, 2.0)
	draw_string(_get_font(), exit_pos + Vector2(-16.0, 5.0), "EXIT", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, door_color)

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
			# Hit flash: red-tinted highlight overlay while hitFlashRemainingMs > 0.
			draw_rect(rect, Color(1.0, 0.3, 0.3, 0.6))
		var hp := int(_bridge.call("EnemyHp", i))
		var max_hp := int(_bridge.call("EnemyMaxHp", i))
		var bar_y := rect.position.y - 8.0
		draw_rect(Rect2(pos.x - ENEMY_DRAW_RADIUS, bar_y, ENEMY_DRAW_RADIUS * 2.0, 4.0), Color(0.15, 0.15, 0.15))
		if max_hp > 0:
			draw_rect(Rect2(pos.x - ENEMY_DRAW_RADIUS, bar_y, ENEMY_DRAW_RADIUS * 2.0 * float(hp) / float(max_hp), 4.0), Color(0.3, 0.9, 0.4))

	var player_pos := Vector2(float(_bridge.call("PlayerX")), float(_bridge.call("PlayerY")))
	var contact_radius := float(_bridge.call("ContactRadius"))
	draw_circle(player_pos, contact_radius, Color(0.25, 0.65, 1.0, 0.25))
	var player_tex := _get_texture(PLAYER_SPRITE_PATH)
	if player_tex != null:
		draw_texture_rect(player_tex, Rect2(player_pos - Vector2(PLAYER_DRAW_SIZE, PLAYER_DRAW_SIZE) * 0.5, Vector2(PLAYER_DRAW_SIZE, PLAYER_DRAW_SIZE)), false)
	else:
		draw_circle(player_pos, PLAYER_DRAW_RADIUS, Color(0.35, 0.8, 1.0))
	var weapon_tex := _get_texture(_weapon_sprite_path())
	if weapon_tex != null:
		draw_texture_rect(weapon_tex, Rect2(player_pos + Vector2(14.0, -WEAPON_DRAW_SIZE.y * 0.5), WEAPON_DRAW_SIZE), false)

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
	var xp_next := int(_bridge.call("XpToNextLevel"))
	var level := int(_bridge.call("Level"))
	var xp_ratio := 0.0 if xp_next <= 0 else float(xp) / float(xp_next)
	draw_rect(Rect2(12.0, 34.0, 240.0, 14.0), Color(0.12, 0.12, 0.15))
	draw_rect(Rect2(12.0, 34.0, 240.0 * clampf(xp_ratio, 0.0, 1.0), 14.0), Color(0.3, 0.6, 0.95))
	draw_rect(Rect2(12.0, 34.0, 240.0, 14.0), Color(0.8, 0.82, 0.9), false, 1.0)
	var xp_text := "Lv %d  XP %d/%d" % [level, xp, xp_next] if xp_next > 0 else "Lv %d  XP MAX" % level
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
