import pygame
import random
import math
import sys
import traceback
import os

def main():
    pygame.init()

    # Virtual layout grid (scales mathematically to any window/fullscreen size at 100% native sharpness)
    WIDTH, HEIGHT = 480, 320
    WORLD_WIDTH = 1200
    HUD_HEIGHT = 56
    PLAY_HEIGHT = HEIGHT - HUD_HEIGHT

    info = pygame.display.Info()
    disp_w = info.current_w if info.current_w > 0 else 800
    disp_h = info.current_h if info.current_h > 0 else 480
    win_h = max(240, int(disp_h * 0.75))
    win_w = min(disp_w - 20, int(win_h * 1.5))

    is_fullscreen = False
    try:
        screen = pygame.display.set_mode((win_w, win_h), pygame.RESIZABLE)
    except Exception:
        screen = pygame.display.set_mode((win_w, win_h))

    pygame.display.set_caption("Pocket Tank")
    clock = pygame.time.Clock()

    # Colors
    SKY = (20, 28, 45)
    GROUND_TOP = (60, 155, 75)
    GROUND_FILL = (85, 60, 40)
    P1_COLOR = (65, 165, 255)
    AI_COLOR = (255, 75, 75)
    WHITE = (245, 245, 245)
    YELLOW = (255, 215, 0)
    BAR_BG = (18, 22, 34)
    BTN_BG = (48, 58, 80)
    BTN_PRESSED = (85, 105, 140)
    BTN_FIRE = (205, 50, 50)
    BTN_RST = (165, 95, 35)
    BTN_GREEN = (50, 150, 90)
    OVERLAY_BG = (12, 16, 28, 220)

    # Virtual 480x320 hitboxes
    diff_buttons = [
        ("EASY",   pygame.Rect(WIDTH // 2 - 135, 132, 84, 34)),
        ("NORMAL", pygame.Rect(WIDTH // 2 - 42,  132, 84, 34)),
        ("HARD",   pygame.Rect(WIDTH // 2 + 51,  132, 84, 34)),
    ]
    home_play_btn = pygame.Rect(WIDTH // 2 - 85, 182, 170, 48)
    go_restart_btn = pygame.Rect(WIDTH // 2 - 85, 165, 170, 44)
    go_home_btn = pygame.Rect(WIDTH // 2 - 85, 220, 170, 40)

    by = PLAY_HEIGHT + 6
    bh = HUD_HEIGHT - 12
    controls = [
        ("L",    pygame.Rect(4,   by, 44, bh), BTN_BG),
        ("R",    pygame.Rect(51,  by, 44, bh), BTN_BG),
        ("A+",   pygame.Rect(100, by, 48, bh), BTN_BG),
        ("A-",   pygame.Rect(151, by, 48, bh), BTN_BG),
        ("FIRE", pygame.Rect(204, by, 114, bh), BTN_FIRE),
        ("P+",   pygame.Rect(323, by, 48, bh), BTN_BG),
        ("P-",   pygame.Rect(374, by, 48, bh), BTN_BG),
        ("RST",  pygame.Rect(427, by, 49, bh), BTN_RST),
    ]

    def get_viewport():
        sw, sh = screen.get_size()
        scale = min(sw / float(WIDTH), sh / float(HEIGHT))
        vw = max(1, int(WIDTH * scale))
        vh = max(1, int(HEIGHT * scale))
        ox = (sw - vw) // 2
        oy = (sh - vh) // 2
        return ox, oy, vw, vh, scale

    def s_rect(rect, vp):
        """Converts a virtual 480x320 Rect into native screen pixel coordinates."""
        ox, oy, _, _, scale = vp
        return pygame.Rect(
            ox + int(rect.x * scale),
            oy + int(rect.y * scale),
            max(1, int(rect.w * scale)),
            max(1, int(rect.h * scale))
        )

    def s_pt(vx, vy, vp):
        ox, oy, _, _, scale = vp
        return (ox + int(vx * scale), oy + int(vy * scale))

    font_cache = {}
    def get_scaled_font(base_size, scale):
        px = max(11, int(base_size * scale))
        if px not in font_cache:
            font_cache[px] = pygame.font.SysFont("sans", px, bold=True)
        return font_cache[px]

    def draw_crisp_text(target_surf, text, vx, vy, base_size, color, vp, center_x=False, center_y=False):
        ox, oy, _, _, scale = vp
        f = get_scaled_font(base_size, scale)
        lbl = f.render(text, True, color)
        px = ox + int(vx * scale) - (lbl.get_width() // 2 if center_x else 0)
        py = oy + int(vy * scale) - (lbl.get_height() // 2 if center_y else 0)
        target_surf.blit(lbl, (px, py))

    def to_virtual_pos(pos):
        ox, oy, _, _, scale = get_viewport()
        vx = int((pos[0] - ox) / max(0.01, scale))
        vy = int((pos[1] - oy) / max(0.01, scale))
        return (max(0, min(WIDTH - 1, vx)), max(0, min(HEIGHT - 1, vy)))

    def generate_terrain():
        terrain = []
        h = random.randint(145, 195)
        slope = 0
        for x in range(WORLD_WIDTH):
            if x % 28 == 0:
                slope = random.uniform(-1.45, 1.45)
            h += slope
            h = max(95, min(PLAY_HEIGHT - 22, h))
            terrain.append(int(h))
        return terrain

    def flatten_pad(terrain, center_x, radius=22):
        y = terrain[center_x]
        for x in range(max(0, center_x - radius), min(WORLD_WIDTH, center_x + radius)):
            terrain[x] = y

    def new_match():
        terrain = generate_terrain()
        p1_x = 140
        ai_x = WORLD_WIDTH - 140
        flatten_pad(terrain, p1_x)
        flatten_pad(terrain, ai_x)
        return {
            "terrain": terrain,
            "cam_x": 0.0,
            "hold_timer": 0,
            "next_turn": "P1",
            "impact_pos": None,
            "particles": [],
            "shockwave": None,
            "p1": {"x": p1_x, "hp": 100, "angle": 45, "power": 65, "fuel": 80},
            "ai": {
                "x": ai_x,
                "hp": 100,
                "angle": 135,
                "power": 65,
                "fuel": 80,
                "move_timer": 0,
                "shots_taken": 0,
                "target_x": ai_x,
                "target_angle": 135,
                "target_power": 65,
                "last_hit_x": None
            },
            "turn": "P1",
            "proj": None,
            "winner": ""
        }

    def apply_control_step(p1, label, is_tap=False):
        move_step = 4.0 if is_tap else 1.5
        fuel_cost = 1.5 if is_tap else 0.5
        val_step = 2.0 if is_tap else 1.0

        if label == "L" and p1["fuel"] > 0 and p1["x"] > 24:
            p1["x"] = max(24, p1["x"] - move_step)
            p1["fuel"] = max(0, p1["fuel"] - fuel_cost)
        elif label == "R" and p1["fuel"] > 0 and p1["x"] < WORLD_WIDTH // 2 - 40:
            p1["x"] = min(WORLD_WIDTH // 2 - 40, p1["x"] + move_step)
            p1["fuel"] = max(0, p1["fuel"] - fuel_cost)
        elif label == "A+":
            p1["angle"] = min(180, p1["angle"] + val_step)
        elif label == "A-":
            p1["angle"] = max(0, p1["angle"] - val_step)
        elif label == "P+":
            p1["power"] = min(100, p1["power"] + val_step)
        elif label == "P-":
            p1["power"] = max(10, p1["power"] - val_step)

    def spawn_explosion(state, wx, wy):
        state["impact_pos"] = (max(0, min(WORLD_WIDTH - 1, wx)), min(PLAY_HEIGHT - 5, wy))
        state["shockwave"] = {"x": wx, "y": wy, "r": 4.0, "alpha": 255}
        colors = [
            (255, 220, 80),
            (255, 130, 35),
            (110, 80, 55),
            (75, 165, 85),
            (180, 180, 190),
        ]
        for _ in range(28):
            ang = random.uniform(math.pi * 1.05, math.pi * 1.95)
            spd = random.uniform(1.2, 5.2)
            state["particles"].append({
                "x": float(wx),
                "y": float(wy - 2),
                "vx": math.cos(ang) * spd,
                "vy": math.sin(ang) * spd,
                "life": random.randint(24, 46),
                "size": random.uniform(2.0, 4.0),
                "color": random.choice(colors)
            })

    def fire_shot(tank, terrain):
        rad = math.radians(tank["angle"])
        spd = tank["power"] * 0.175
        tx = int(tank["x"])
        px = tx + math.cos(rad) * 16
        py = (terrain[tx] - 10) - math.sin(rad) * 16
        return {
            "x": px,
            "y": py,
            "vx": math.cos(rad) * spd,
            "vy": -math.sin(rad) * spd
        }

    def plan_ai_move(ai, terrain):
        curr_x = int(ai["x"])
        min_x = WORLD_WIDTH // 2 + 60
        max_x = WORLD_WIDTH - 40

        left_y = terrain[max(min_x, curr_x - 16)]
        right_y = terrain[min(max_x, curr_x + 16)]
        in_crater = (terrain[curr_x] - left_y > 8) or (terrain[curr_x] - right_y > 8)
        danger_close = ai["last_hit_x"] is not None and abs(ai["last_hit_x"] - curr_x) < 65

        if in_crater or danger_close or random.random() < 0.70:
            move_dist = random.randint(45, 90)
            direction = random.choice([-1, 1])
            if danger_close:
                direction = 1 if ai["last_hit_x"] < curr_x else -1
            target = max(min_x, min(max_x, curr_x + direction * move_dist))
            if abs(target - curr_x) < 15:
                target = max(min_x, min(max_x, curr_x - direction * move_dist))
            ai["target_x"] = target
        else:
            ai["target_x"] = curr_x
        ai["move_timer"] = 1200

    def solve_ai_shot(ai, p1, terrain, diff_mode):
        best_angle = 135
        best_power = 65
        best_dist = 9999.0

        tx_target = p1["x"]
        ty_target = terrain[int(tx_target)] - 6
        start_x = int(ai["x"])
        start_y = terrain[start_x] - 10

        for ang in range(110, 165, 5):
            rad = math.radians(ang)
            cos_a = math.cos(rad)
            sin_a = math.sin(rad)
            for pwr in range(25, 101, 5):
                spd = pwr * 0.175
                sx = start_x + cos_a * 16
                sy = start_y - sin_a * 16
                vx = cos_a * spd
                vy = -sin_a * spd

                for _ in range(320):
                    sx += vx
                    sy += vy
                    vy += 0.16
                    ix, iy = int(sx), int(sy)
                    if ix < 0 or ix >= WORLD_WIDTH or iy > PLAY_HEIGHT:
                        break
                    if iy >= terrain[ix]:
                        d = math.hypot(ix - tx_target, iy - ty_target)
                        if d < best_dist:
                            best_dist = d
                            best_angle = ang
                            best_power = pwr
                        break

        ai["shots_taken"] += 1
        diff_mult = {"EASY": 1.45, "NORMAL": 1.0, "HARD": 0.55}[diff_mode]
        spread_factor = max(0.30, (1.15 - (ai["shots_taken"] * 0.2)) * diff_mult)
        ang_err = random.uniform(-8.5, 8.5) * spread_factor
        pwr_err = random.uniform(-13.0, 13.0) * spread_factor

        ai["target_angle"] = max(95, min(175, best_angle + ang_err))
        ai["target_power"] = max(15, min(100, best_power + pwr_err))

    def draw_tank_native(surf, vx, vy, angle, color, vp, tank_scale=1.0):
        """Draws tanks directly at native screen resolution for smooth, non-pixelated lines."""
        ox, oy, _, _, scale = vp
        s = scale * tank_scale
        cx = ox + int(vx * scale)
        cy = oy + int(vy * scale)
        w = max(8, int(24 * s))
        h = max(4, int(10 * s))
        r = max(3, int(7 * s))
        barrel = max(6, int(16 * s))

        pygame.draw.rect(surf, color, (cx - w // 2, cy - h, w, h))
        pygame.draw.circle(surf, color, (cx, cy - h), r)
        rad = math.radians(angle)
        bx = cx + math.cos(rad) * barrel
        by = (cy - h) - math.sin(rad) * barrel
        pygame.draw.line(surf, WHITE, (cx, cy - h), (int(bx), int(by)), max(2, int(3 * s)))

    def explode(terrain, ex, ey, radius=28):
        for x in range(max(0, int(ex - radius)), min(WORLD_WIDTH, int(ex + radius))):
            dx = x - ex
            depth = math.sqrt(max(0, radius**2 - dx**2))
            if terrain[x] < ey + depth:
                terrain[x] = min(PLAY_HEIGHT - 8, int(max(terrain[x], ey + depth)))

    def draw_button_box(surf, rect, bg_color, vp):
        sr = s_rect(rect, vp)
        border = max(1, int(2 * vp[4]))
        pygame.draw.rect(surf, bg_color, sr)
        pygame.draw.rect(surf, WHITE, sr, border)

    app_screen = "HOME"
    difficulty = "NORMAL"
    state = new_match()
    held_btn = None
    held_delay = 0

    def handle_pointer_down(vpos):
        nonlocal app_screen, difficulty, state, held_btn, held_delay
        if app_screen == "HOME":
            for d_name, d_rect in diff_buttons:
                if d_rect.collidepoint(vpos):
                    difficulty = d_name
                    return
            if home_play_btn.collidepoint(vpos):
                state = new_match()
                app_screen = "PLAYING"
        elif app_screen == "PLAYING":
            for label, rect, _ in controls:
                if rect.collidepoint(vpos):
                    if label == "RST":
                        state = new_match()
                        held_btn = None
                    elif label == "FIRE" and state["turn"] == "P1":
                        state["proj"] = fire_shot(state["p1"], state["terrain"])
                        state["turn"] = "P1_FLY"
                        held_btn = None
                    elif state["turn"] == "P1":
                        apply_control_step(state["p1"], label, is_tap=True)
                        held_btn = label
                        held_delay = 220
                    break
        elif app_screen == "GAME_OVER":
            if go_restart_btn.collidepoint(vpos):
                state = new_match()
                app_screen = "PLAYING"
            elif go_home_btn.collidepoint(vpos):
                app_screen = "HOME"

    while True:
        dt = clock.tick(60)
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
                
            elif event.type == pygame.VIDEORESIZE:
                if not is_fullscreen:
                    try:
                        screen = pygame.display.set_mode((event.w, event.h), pygame.RESIZABLE)
                    except Exception:
                        pass

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    is_fullscreen = not is_fullscreen
                    if is_fullscreen:
                        screen = pygame.display.set_mode((disp_w, disp_h), pygame.FULLSCREEN)
                    else:
                        screen = pygame.display.set_mode((win_w, win_h), pygame.RESIZABLE)
                elif app_screen == "HOME" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    state = new_match()
                    app_screen = "PLAYING"
                elif app_screen == "PLAYING" and state["turn"] == "P1":
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        state["proj"] = fire_shot(state["p1"], state["terrain"])
                        state["turn"] = "P1_FLY"
                        held_btn = None
                    elif event.key == pygame.K_r:
                        state = new_match()
                elif app_screen == "GAME_OVER" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    state = new_match()
                    app_screen = "PLAYING"
                
            elif event.type == pygame.MOUSEBUTTONDOWN:
                handle_pointer_down(to_virtual_pos(event.pos))

            elif event.type == pygame.FINGERDOWN:
                sw, sh = screen.get_size()
                handle_pointer_down(to_virtual_pos((int(event.x * sw), int(event.y * sh))))
                        
            elif event.type in (pygame.MOUSEBUTTONUP, pygame.FINGERUP):
                held_btn = None

        if app_screen == "PLAYING" and state["turn"] == "P1":
            keys = pygame.key.get_pressed()
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                apply_control_step(state["p1"], "L", is_tap=False)
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                apply_control_step(state["p1"], "R", is_tap=False)
            if keys[pygame.K_UP]:
                apply_control_step(state["p1"], "A+", is_tap=False)
            if keys[pygame.K_DOWN]:
                apply_control_step(state["p1"], "A-", is_tap=False)
            if keys[pygame.K_w]:
                apply_control_step(state["p1"], "P+", is_tap=False)
            if keys[pygame.K_s]:
                apply_control_step(state["p1"], "P-", is_tap=False)

        if app_screen == "PLAYING" and state["turn"] == "P1" and held_btn:
            if held_delay > 0:
                held_delay -= dt
            else:
                apply_control_step(state["p1"], held_btn, is_tap=False)

        for pt in state["particles"][:]:
            pt["x"] += pt["vx"]
            pt["y"] += pt["vy"]
            pt["vy"] += 0.16
            pt["life"] -= 1
            if pt["life"] <= 0:
                state["particles"].remove(pt)

        if state["shockwave"]:
            state["shockwave"]["r"] += 2.2
            state["shockwave"]["alpha"] -= 16
            if state["shockwave"]["alpha"] <= 0:
                state["shockwave"] = None

        if app_screen == "PLAYING":
            ai = state["ai"]

            if state["turn"] == "IMPACT_HOLD":
                state["hold_timer"] -= dt
                if state["hold_timer"] <= 0:
                    state["impact_pos"] = None
                    if state["p1"]["hp"] <= 0:
                        state["winner"] = "AI WINS!"
                        app_screen = "GAME_OVER"
                    elif state["ai"]["hp"] <= 0:
                        state["winner"] = "YOU WIN!"
                        app_screen = "GAME_OVER"
                    elif state["next_turn"] == "AI_MOVE":
                        state["ai"]["fuel"] = 80
                        plan_ai_move(state["ai"], state["terrain"])
                        state["turn"] = "AI_MOVE"
                    else:
                        state["p1"]["fuel"] = 80
                        state["turn"] = "P1"

            elif state["turn"] == "AI_MOVE":
                ai["move_timer"] -= dt
                if ai["move_timer"] > 0 and ai["fuel"] > 0 and abs(ai["x"] - ai["target_x"]) > 2.0:
                    step = 1.5 if ai["target_x"] > ai["x"] else -1.5
                    ai["x"] += step
                    ai["fuel"] = max(0, ai["fuel"] - 0.5)
                else:
                    solve_ai_shot(ai, state["p1"], state["terrain"], difficulty)
                    state["turn"] = "AI_AIM"

            elif state["turn"] == "AI_AIM":
                diff = ai["target_angle"] - ai["angle"]
                if abs(diff) > 1.5:
                    ai["angle"] += 1.5 if diff > 0 else -1.5
                else:
                    ai["angle"] = ai["target_angle"]
                    ai["power"] = ai["target_power"]
                    state["proj"] = fire_shot(ai, state["terrain"])
                    state["turn"] = "AI_FLY"

            if state["proj"]:
                p = state["proj"]
                p["x"] += p["vx"]
                p["y"] += p["vy"]
                p["vy"] += 0.16

                ix, iy = int(p["x"]), int(p["y"])
                hit = False
                
                if ix < 0 or ix >= WORLD_WIDTH or iy > PLAY_HEIGHT:
                    hit = True
                elif iy >= state["terrain"][ix]:
                    explode(state["terrain"], ix, iy)
                    hit = True
                    if state["turn"] == "P1_FLY":
                        state["ai"]["last_hit_x"] = ix
                    for key in ["p1", "ai"]:
                        tx = int(state[key]["x"])
                        ty = state["terrain"][tx] - 6
                        dist = math.hypot(tx - ix, ty - iy)
                        if dist < 36:
                            dmg = int((36 - dist) * 1.35)
                            state[key]["hp"] = max(0, state[key]["hp"] - dmg)

                if hit:
                    spawn_explosion(state, ix, iy)
                    state["proj"] = None
                    state["hold_timer"] = 850
                    state["next_turn"] = "AI_MOVE" if state["turn"] == "P1_FLY" else "P1"
                    state["turn"] = "IMPACT_HOLD"

            if state["proj"]:
                desired_cam = state["proj"]["x"] - WIDTH * 0.5
                state["cam_x"] += (desired_cam - state["cam_x"]) * 0.25
            elif state["turn"] == "IMPACT_HOLD" and state["impact_pos"]:
                desired_cam = state["impact_pos"][0] - WIDTH * 0.5
                state["cam_x"] += (desired_cam - state["cam_x"]) * 0.15
            elif state["turn"] in ("AI_MOVE", "AI_AIM"):
                desired_cam = state["ai"]["x"] - WIDTH * 0.65
                state["cam_x"] += (desired_cam - state["cam_x"]) * 0.10
            else:
                desired_cam = state["p1"]["x"] - WIDTH * 0.35
                state["cam_x"] += (desired_cam - state["cam_x"]) * 0.10

            state["cam_x"] = max(0.0, min(float(WORLD_WIDTH - WIDTH), state["cam_x"]))

        # --- NATIVE RESOLUTION RENDERING (ZERO PIXELATION) ---
        screen.fill((12, 16, 26))
        vp = get_viewport()
        ox, oy, vw, vh, scale = vp

        # Viewport Sky Background
        pygame.draw.rect(screen, SKY, (ox, oy, vw, vh))

        if app_screen == "HOME":
            pygame.draw.rect(screen, GROUND_TOP, s_rect(pygame.Rect(0, 260, WIDTH, 10), vp))
            pygame.draw.rect(screen, GROUND_FILL, s_rect(pygame.Rect(0, 270, WIDTH, 50), vp))
            draw_tank_native(screen, 85, 260, 40, P1_COLOR, vp, tank_scale=1.5)
            draw_tank_native(screen, WIDTH - 85, 260, 140, AI_COLOR, vp, tank_scale=1.5)

            draw_crisp_text(screen, "POCKET TANK", WIDTH // 2, 50, 36, YELLOW, vp, center_x=True)
            draw_crisp_text(screen, "Touch & Keyboard Artillery Battle", WIDTH // 2, 92, 14, (190, 210, 230), vp, center_x=True)

            for d_name, d_rect in diff_buttons:
                col = BTN_PRESSED if difficulty == d_name else BTN_BG
                draw_button_box(screen, d_rect, col, vp)
                draw_crisp_text(screen, d_name, d_rect.centerx, d_rect.centery, 13, WHITE, vp, center_x=True, center_y=True)

            draw_button_box(screen, home_play_btn, BTN_GREEN, vp)
            draw_crisp_text(screen, "START GAME", home_play_btn.centerx, home_play_btn.centery, 22, WHITE, vp, center_x=True, center_y=True)

        elif app_screen in ("PLAYING", "GAME_OVER"):
            cam_i = int(state["cam_x"])
            play_bottom_px = oy + int(PLAY_HEIGHT * scale)

            # Smooth Native-Resolution Terrain Polygon & Grass Ridge
            dirt_pts = [(ox, play_bottom_px)]
            grass_pts = []
            step_wx = max(1, int(2 / max(0.5, scale)))
            for wx_off in range(0, WIDTH + step_wx, step_wx):
                wx = min(WORLD_WIDTH - 1, cam_i + min(WIDTH, wx_off))
                sx_px = ox + int(min(WIDTH, wx_off) * scale)
                sy_px = oy + int(state["terrain"][wx] * scale)
                dirt_pts.append((sx_px, sy_px))
                grass_pts.append((sx_px, sy_px))
            dirt_pts.append((ox + vw, play_bottom_px))

            pygame.draw.polygon(screen, GROUND_FILL, dirt_pts)
            if len(grass_pts) > 1:
                pygame.draw.lines(screen, GROUND_TOP, False, grass_pts, max(3, int(6 * scale)))

            # Tanks
            p1_wx = int(state["p1"]["x"])
            ai_wx = int(state["ai"]["x"])
            p1_y = state["terrain"][p1_wx]
            ai_y = state["terrain"][ai_wx]
            draw_tank_native(screen, p1_wx - cam_i, p1_y, state["p1"]["angle"], P1_COLOR, vp)
            draw_tank_native(screen, ai_wx - cam_i, ai_y, state["ai"]["angle"], AI_COLOR, vp)

            # Projectile
            if state["proj"]:
                px_s, py_s = s_pt(state["proj"]["x"] - cam_i, state["proj"]["y"], vp)
                pygame.draw.circle(screen, YELLOW, (px_s, py_s), max(3, int(4 * scale)))

            # Particle Explosion & Shockwave Ring
            if state["shockwave"]:
                sw = state["shockwave"]
                sw_surf = pygame.Surface((vw, int(PLAY_HEIGHT * scale)), pygame.SRCALPHA)
                pygame.draw.circle(
                    sw_surf,
                    (255, 200, 90, max(0, sw["alpha"])),
                    (int((sw["x"] - cam_i) * scale), int(sw["y"] * scale)),
                    max(2, int(sw["r"] * scale)),
                    max(1, int(2 * scale))
                )
                screen.blit(sw_surf, (ox, oy))

            for pt in state["particles"]:
                vx_rel = pt["x"] - cam_i
                if 0 <= vx_rel < WIDTH and 0 <= pt["y"] < PLAY_HEIGHT:
                    px_s, py_s = s_pt(vx_rel, pt["y"], vp)
                    psz = max(2, int(pt["size"] * scale))
                    pygame.draw.rect(screen, pt["color"], (px_s, py_s, psz, psz))

            # Top HUD Health Bars
            pygame.draw.rect(screen, (40, 40, 40), s_rect(pygame.Rect(8, 8, 84, 12), vp))
            pygame.draw.rect(screen, P1_COLOR, s_rect(pygame.Rect(8, 8, int(0.84 * state["p1"]["hp"]), 12), vp))
            draw_crisp_text(screen, f"P1: {state['p1']['hp']}", 8, 22, 13, WHITE, vp)

            pygame.draw.rect(screen, (40, 40, 40), s_rect(pygame.Rect(100, 8, 84, 12), vp))
            pygame.draw.rect(screen, AI_COLOR, s_rect(pygame.Rect(100, 8, int(0.84 * state["ai"]["hp"]), 12), vp))
            draw_crisp_text(screen, f"AI: {state['ai']['hp']}", 100, 22, 13, WHITE, vp)

            # Mini-Radar Strip
            radar_r = s_rect(pygame.Rect(194, 8, 96, 14), vp)
            pygame.draw.rect(screen, (30, 38, 55), radar_r)
            pygame.draw.rect(screen, (90, 110, 140), radar_r, 1)
            cam_rx = 194 + int((cam_i / WORLD_WIDTH) * 96)
            cam_rw = max(8, int((WIDTH / WORLD_WIDTH) * 96))
            pygame.draw.rect(screen, (70, 85, 115), s_rect(pygame.Rect(cam_rx, 9, cam_rw, 12), vp))
            p1_rx, p1_ry = s_pt(194 + (p1_wx / WORLD_WIDTH) * 96, 15, vp)
            ai_rx, ai_ry = s_pt(194 + (ai_wx / WORLD_WIDTH) * 96, 15, vp)
            pygame.draw.circle(screen, P1_COLOR, (p1_rx, p1_ry), max(2, int(3 * scale)))
            pygame.draw.circle(screen, AI_COLOR, (ai_rx, ai_ry), max(2, int(3 * scale)))

            # Angle / Power / Fuel Readout
            draw_crisp_text(
                screen,
                f"A:{int(state['p1']['angle'])}  P:{int(state['p1']['power'])}  F:{int(state['p1']['fuel'])}",
                302, 8, 13, YELLOW, vp
            )

            # Bottom Control Button Bar
            pygame.draw.rect(screen, BAR_BG, s_rect(pygame.Rect(0, PLAY_HEIGHT, WIDTH, HUD_HEIGHT), vp))
            p1_line_start = s_pt(0, PLAY_HEIGHT, vp)
            p1_line_end = s_pt(WIDTH, PLAY_HEIGHT, vp)
            pygame.draw.line(screen, (70, 85, 110), p1_line_start, p1_line_end, max(1, int(2 * scale)))

            for label, rect, base_color in controls:
                if label == "FIRE":
                    color = BTN_FIRE if state["turn"] == "P1" else (95, 40, 40)
                    sz = 22
                else:
                    color = BTN_PRESSED if held_btn == label else base_color
                    sz = 15
                draw_button_box(screen, rect, color, vp)
                draw_crisp_text(screen, label, rect.centerx, rect.centery, sz, WHITE, vp, center_x=True, center_y=True)

            if app_screen == "GAME_OVER":
                overlay = pygame.Surface((vw, vh), pygame.SRCALPHA)
                overlay.fill(OVERLAY_BG)
                screen.blit(overlay, (ox, oy))

                panel = pygame.Rect(WIDTH // 2 - 125, 45, 250, 230)
                spanel = s_rect(panel, vp)
                pygame.draw.rect(screen, (28, 36, 56), spanel)
                pygame.draw.rect(screen, YELLOW, spanel, max(1, int(2 * scale)))

                draw_crisp_text(screen, state["winner"], WIDTH // 2, 76, 34, YELLOW, vp, center_x=True)
                draw_crisp_text(
                    screen,
                    f"P1 HP: {state['p1']['hp']}   |   AI HP: {state['ai']['hp']}",
                    WIDTH // 2, 120, 15, WHITE, vp, center_x=True
                )

                draw_button_box(screen, go_restart_btn, BTN_GREEN, vp)
                draw_crisp_text(screen, "RESTART", go_restart_btn.centerx, go_restart_btn.centery, 16, WHITE, vp, center_x=True, center_y=True)

                draw_button_box(screen, go_home_btn, BTN_BG, vp)
                draw_crisp_text(screen, "HOME MENU", go_home_btn.centerx, go_home_btn.centery, 13, WHITE, vp, center_x=True, center_y=True)

        pygame.display.flip()

if __name__ == "__main__":
    try:
        main()
    except Exception:
        log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "crash.log")
        with open(log_path, "w") as f:
            traceback.print_exc(file=f)
        raise
