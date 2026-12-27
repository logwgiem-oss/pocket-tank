import pygame
import random
import math
import sys
import traceback
import os

def main():
    pygame.init()

    # Viewport resolution (480x320 scales cleanly to any Raspberry Pi screen/window)
    WIDTH, HEIGHT = 480, 320
    WORLD_WIDTH = 1200
    HUD_HEIGHT = 56
    PLAY_HEIGHT = HEIGHT - HUD_HEIGHT

    # Start in a window smaller than the Raspberry Pi display (~75% of screen)
    info = pygame.display.Info()
    disp_w = info.current_w if info.current_w > 0 else 800
    disp_h = info.current_h if info.current_h > 0 else 480
    win_w = max(320, int(disp_w * 0.75))
    win_h = max(210, int(disp_h * 0.75))

    try:
        screen = pygame.display.set_mode((win_w, win_h), pygame.RESIZABLE)
    except Exception:
        screen = pygame.display.set_mode((win_w, win_h))

    pygame.display.set_caption("Tank Game")
    canvas = pygame.Surface((WIDTH, HEIGHT))

    clock = pygame.time.Clock()
    title_font = pygame.font.SysFont(None, 46, bold=True)
    big_font = pygame.font.SysFont(None, 30, bold=True)
    btn_font = pygame.font.SysFont(None, 20, bold=True)
    hud_font = pygame.font.SysFont(None, 17, bold=True)

    # Classic Tank Game Colors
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

    # Home & Game Over Buttons
    home_play_btn = pygame.Rect(WIDTH // 2 - 85, 185, 170, 48)
    go_restart_btn = pygame.Rect(WIDTH // 2 - 85, 165, 170, 44)
    go_home_btn = pygame.Rect(WIDTH // 2 - 85, 220, 170, 40)

    # Bottom Button Bar: L | R | A+ | A- | FIRE | P+ | P- | RST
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

    def to_virtual_pos(pos):
        sw, sh = screen.get_size()
        return (
            int(pos[0] * (WIDTH / max(1, sw))),
            int(pos[1] * (HEIGHT / max(1, sh)))
        )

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
        """Applies an immediate step on tap, or continuous smooth movement when held."""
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
                "size": random.randint(2, 4),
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

    def solve_ai_shot(ai, p1, terrain):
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
        spread_factor = max(0.35, 1.15 - (ai["shots_taken"] * 0.2))
        ang_err = random.uniform(-8.5, 8.5) * spread_factor
        pwr_err = random.uniform(-13.0, 13.0) * spread_factor

        ai["target_angle"] = max(95, min(175, best_angle + ang_err))
        ai["target_power"] = max(15, min(100, best_power + pwr_err))

    def draw_tank(surf, screen_x, y, angle, color, scale=1.0):
        ix = int(screen_x)
        w, h = int(24 * scale), int(10 * scale)
        r = int(7 * scale)
        barrel = int(16 * scale)
        pygame.draw.rect(surf, color, (ix - w // 2, y - h, w, h))
        pygame.draw.circle(surf, color, (ix, y - h), r)
        rad = math.radians(angle)
        bx = ix + math.cos(rad) * barrel
        by = (y - h) - math.sin(rad) * barrel
        pygame.draw.line(surf, WHITE, (ix, y - h), (bx, by), max(2, int(3 * scale)))

    def explode(terrain, ex, ey, radius=28):
        for x in range(max(0, int(ex - radius)), min(WORLD_WIDTH, int(ex + radius))):
            dx = x - ex
            depth = math.sqrt(max(0, radius**2 - dx**2))
            if terrain[x] < ey + depth:
                terrain[x] = min(PLAY_HEIGHT - 8, int(max(terrain[x], ey + depth)))

    def draw_button(surf, rect, text, bg_color, font_obj=btn_font):
        pygame.draw.rect(surf, bg_color, rect)
        pygame.draw.rect(surf, WHITE, rect, 2)
        lbl = font_obj.render(text, True, WHITE)
        surf.blit(lbl, (rect.centerx - lbl.get_width() // 2, rect.centery - lbl.get_height() // 2))

    app_screen = "HOME"
    state = new_match()
    held_btn = None
    held_delay = 0

    def handle_pointer_down(vpos):
        nonlocal app_screen, state, held_btn, held_delay
        if app_screen == "HOME":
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
                        # Apply immediate tap step AND arm press-and-hold
                        apply_control_step(state["p1"], label, is_tap=True)
                        held_btn = label
                        held_delay = 220  # Wait 220ms before continuous repeat starts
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
                try:
                    screen = pygame.display.set_mode((event.w, event.h), pygame.RESIZABLE)
                except Exception:
                    pass
                
            elif event.type == pygame.MOUSEBUTTONDOWN:
                handle_pointer_down(to_virtual_pos(event.pos))

            elif event.type == pygame.FINGERDOWN:
                # Direct touchscreen support (normalized 0.0-1.0 coordinates)
                handle_pointer_down((int(event.x * WIDTH), int(event.y * HEIGHT)))
                        
            elif event.type in (pygame.MOUSEBUTTONUP, pygame.FINGERUP):
                held_btn = None

        # Continuous repeat when finger stays pressed on L, R, A+, A-, P+, P-
        if app_screen == "PLAYING" and state["turn"] == "P1" and held_btn:
            if held_delay > 0:
                held_delay -= dt
            else:
                apply_control_step(state["p1"], held_btn, is_tap=False)

        # Update explosion particles & shockwave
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

        # Smart AI Turn Sequence & Bullet Physics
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
                    solve_ai_shot(ai, state["p1"], state["terrain"])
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

            # --- CAMERA TRACKING ---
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

        # --- RENDERING ---
        canvas.fill(SKY)

        if app_screen == "HOME":
            pygame.draw.rect(canvas, GROUND_TOP, (0, 260, WIDTH, 10))
            pygame.draw.rect(canvas, GROUND_FILL, (0, 270, WIDTH, 50))
            draw_tank(canvas, 95, 260, 40, P1_COLOR, scale=1.5)
            draw_tank(canvas, WIDTH - 95, 260, 140, AI_COLOR, scale=1.5)

            title = title_font.render("TANK GAME", True, YELLOW)
            sub = hud_font.render("Raspberry Pi Touch Edition", True, (190, 210, 230))
            canvas.blit(title, (WIDTH // 2 - title.get_width() // 2, 55))
            canvas.blit(sub, (WIDTH // 2 - sub.get_width() // 2, 102))

            draw_button(canvas, home_play_btn, "START GAME", BTN_GREEN, big_font)

        elif app_screen in ("PLAYING", "GAME_OVER"):
            cam_i = int(state["cam_x"])

            # Visible slice of Terrain
            for sx in range(WIDTH):
                wx = cam_i + sx
                if 0 <= wx < WORLD_WIDTH:
                    y = state["terrain"][wx]
                    pygame.draw.line(canvas, GROUND_TOP, (sx, y), (sx, y + 6))
                    pygame.draw.line(canvas, GROUND_FILL, (sx, y + 6), (sx, PLAY_HEIGHT))

            # Tanks
            p1_wx = int(state["p1"]["x"])
            ai_wx = int(state["ai"]["x"])
            p1_y = state["terrain"][p1_wx]
            ai_y = state["terrain"][ai_wx]
            draw_tank(canvas, p1_wx - cam_i, p1_y, state["p1"]["angle"], P1_COLOR)
            draw_tank(canvas, ai_wx - cam_i, ai_y, state["ai"]["angle"], AI_COLOR)

            # Projectile
            if state["proj"]:
                px_s = int(state["proj"]["x"] - cam_i)
                py_s = int(state["proj"]["y"])
                pygame.draw.circle(canvas, YELLOW, (px_s, py_s), 4)

            # Particle Explosion & Shockwave Ring
            if state["shockwave"]:
                sw = state["shockwave"]
                sw_surf = pygame.Surface((WIDTH, PLAY_HEIGHT), pygame.SRCALPHA)
                pygame.draw.circle(
                    sw_surf,
                    (255, 200, 90, max(0, sw["alpha"])),
                    (int(sw["x"] - cam_i), int(sw["y"])),
                    int(sw["r"]),
                    2
                )
                canvas.blit(sw_surf, (0, 0))

            for pt in state["particles"]:
                px_s = int(pt["x"] - cam_i)
                py_s = int(pt["y"])
                if 0 <= px_s < WIDTH and 0 <= py_s < PLAY_HEIGHT:
                    pygame.draw.rect(canvas, pt["color"], (px_s, py_s, pt["size"], pt["size"]))

            # Top HUD: Health Bars
            pygame.draw.rect(canvas, (40, 40, 40), (8, 8, 84, 12))
            pygame.draw.rect(canvas, P1_COLOR, (8, 8, int(0.84 * state["p1"]["hp"]), 12))
            canvas.blit(hud_font.render(f"P1: {state['p1']['hp']}", True, WHITE), (8, 22))

            pygame.draw.rect(canvas, (40, 40, 40), (100, 8, 84, 12))
            pygame.draw.rect(canvas, AI_COLOR, (100, 8, int(0.84 * state["ai"]["hp"]), 12))
            canvas.blit(hud_font.render(f"AI: {state['ai']['hp']}", True, WHITE), (100, 22))

            # Mini-Radar Strip
            radar_x, radar_y, radar_w, radar_h = 194, 8, 96, 14
            pygame.draw.rect(canvas, (30, 38, 55), (radar_x, radar_y, radar_w, radar_h))
            pygame.draw.rect(canvas, (90, 110, 140), (radar_x, radar_y, radar_w, radar_h), 1)
            cam_rx = radar_x + int((cam_i / WORLD_WIDTH) * radar_w)
            cam_rw = max(8, int((WIDTH / WORLD_WIDTH) * radar_w))
            pygame.draw.rect(canvas, (70, 85, 115), (cam_rx, radar_y + 1, cam_rw, radar_h - 2))
            p1_rx = radar_x + int((p1_wx / WORLD_WIDTH) * radar_w)
            ai_rx = radar_x + int((ai_wx / WORLD_WIDTH) * radar_w)
            pygame.draw.circle(canvas, P1_COLOR, (p1_rx, radar_y + 7), 3)
            pygame.draw.circle(canvas, AI_COLOR, (ai_rx, radar_y + 7), 3)

            # Angle / Power / Fuel Readout
            info_txt = hud_font.render(
                f"A:{int(state['p1']['angle'])}  P:{int(state['p1']['power'])}  F:{int(state['p1']['fuel'])}",
                True, YELLOW
            )
            canvas.blit(info_txt, (302, 10))

            # Bottom Control Button Bar (L, R, A+, A-, FIRE, P+, P-, RST)
            pygame.draw.rect(canvas, BAR_BG, (0, PLAY_HEIGHT, WIDTH, HUD_HEIGHT))
            pygame.draw.line(canvas, (70, 85, 110), (0, PLAY_HEIGHT), (WIDTH, PLAY_HEIGHT), 2)

            for label, rect, base_color in controls:
                if label == "FIRE":
                    color = BTN_FIRE if state["turn"] == "P1" else (95, 40, 40)
                    draw_button(canvas, rect, label, color, big_font)
                else:
                    color = BTN_PRESSED if held_btn == label else base_color
                    draw_button(canvas, rect, label, color, btn_font)

            if app_screen == "GAME_OVER":
                overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                overlay.fill(OVERLAY_BG)
                canvas.blit(overlay, (0, 0))

                panel = pygame.Rect(WIDTH // 2 - 125, 45, 250, 230)
                pygame.draw.rect(canvas, (28, 36, 56), panel)
                pygame.draw.rect(canvas, YELLOW, panel, 2)

                over_lbl = title_font.render(state["winner"], True, YELLOW)
                score_lbl = btn_font.render(f"P1 HP: {state['p1']['hp']}   |   AI HP: {state['ai']['hp']}", True, WHITE)
                canvas.blit(over_lbl, (WIDTH // 2 - over_lbl.get_width() // 2, 65))
                canvas.blit(score_lbl, (WIDTH // 2 - score_lbl.get_width() // 2, 118))

                draw_button(canvas, go_restart_btn, "RESTART", BTN_GREEN, btn_font)
                draw_button(canvas, go_home_btn, "HOME MENU", BTN_BG, hud_font)

        scaled_surf = pygame.transform.smoothscale(canvas, screen.get_size())
        screen.blit(scaled_surf, (0, 0))
        pygame.display.flip()

if __name__ == "__main__":
    try:
        main()
    except Exception:
        log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "crash.log")
        with open(log_path, "w") as f:
            traceback.print_exc(file=f)
        raise
