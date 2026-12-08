import sys
import pygame
from config import (
    BLACK, CYAN, DARK_GRAY, GOLD, GRAY, GREEN, HEIGHT, LIGHT_GRAY,
    RED, SNAKE_COLOR_PRESETS, WHITE, WIDTH, load_settings, save_settings
)
from db import DatabaseManager
from game import SnakeGame


class Button:
    def __init__(self, rect, text, color=(55, 62, 75), hover_color=(80, 92, 115)):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.color = color
        self.hover_color = hover_color

    def draw(self, surface, font):
        mouse_pos = pygame.mouse.get_pos()
        is_hover = self.rect.collidepoint(mouse_pos)
        pygame.draw.rect(
            surface,
            self.hover_color if is_hover else self.color,
            self.rect,
            border_radius=8,
        )
        pygame.draw.rect(surface, LIGHT_GRAY, self.rect, width=2, border_radius=8)
        label = font.render(self.text, True, WHITE)
        surface.blit(label, label.get_rect(center=self.rect.center))

    def is_clicked(self, event):
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        )


def main_menu_screen(screen, clock, fonts, username, db_connected):
    title_font, font, small_font = fonts
    input_box = pygame.Rect(WIDTH // 2 - 140, 175, 280, 42)
    input_active = True
    error_msg = ""

    btn_w, btn_h = 220, 44
    cx = WIDTH // 2 - btn_w // 2
    play_btn = Button((cx, 245, btn_w, btn_h), "Play", color=(40, 130, 65), hover_color=(55, 165, 85))
    lb_btn = Button((cx, 302, btn_w, btn_h), "Leaderboard")
    settings_btn = Button((cx, 359, btn_w, btn_h), "Settings")
    quit_btn = Button((cx, 416, btn_w, btn_h), "Quit", color=(140, 45, 45), hover_color=(180, 60, 60))

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit", username

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                input_active = input_box.collidepoint(event.pos)

            if event.type == pygame.KEYDOWN and input_active:
                if event.key == pygame.K_BACKSPACE:
                    username = username[:-1]
                elif event.key == pygame.K_RETURN:
                    if username.strip():
                        return "play", username.strip()
                    error_msg = "Please enter a username first!"
                elif len(username) < 20 and event.unicode.isprintable() and event.unicode != " ":
                    username += event.unicode
                    error_msg = ""

            if play_btn.is_clicked(event):
                if username.strip():
                    return "play", username.strip()
                error_msg = "Please enter a username first!"
            if lb_btn.is_clicked(event):
                return "leaderboard", username
            if settings_btn.is_clicked(event):
                return "settings", username
            if quit_btn.is_clicked(event):
                return "quit", username

        screen.fill(BLACK)
        title = title_font.render("SNAKE", True, GREEN)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 45))

        sub = small_font.render("TSIS 4 — PostgreSQL & Advanced Gameplay", True, LIGHT_GRAY)
        screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, 102))

        # Username Prompt
        prompt = small_font.render("Enter Username:", True, WHITE)
        screen.blit(prompt, (input_box.x, input_box.y - 24))

        pygame.draw.rect(screen, DARK_GRAY, input_box, border_radius=6)
        border_col = CYAN if input_active else LIGHT_GRAY
        pygame.draw.rect(screen, border_col, input_box, width=2, border_radius=6)

        cursor = "|" if (pygame.time.get_ticks() // 500) % 2 == 0 and input_active else ""
        name_surf = font.render(username + cursor, True, WHITE)
        screen.blit(name_surf, (input_box.x + 12, input_box.y + 8))

        if error_msg:
            err_surf = small_font.render(error_msg, True, RED)
            screen.blit(err_surf, (WIDTH // 2 - err_surf.get_width() // 2, 222))

        for btn in (play_btn, lb_btn, settings_btn, quit_btn):
            btn.draw(screen, font)

        db_status = "DB: Connected" if db_connected else "DB: Offline (Local Mode)"
        db_col = GREEN if db_connected else RED
        db_surf = small_font.render(db_status, True, db_col)
        screen.blit(db_surf, (12, HEIGHT - 26))

        pygame.display.update()
        clock.tick(30)


def game_over_screen(screen, clock, fonts, username, score, level, personal_best):
    title_font, font, small_font = fonts
    btn_w, btn_h = 220, 46
    cx = WIDTH // 2 - btn_w // 2
    retry_btn = Button((cx, 330, btn_w, btn_h), "Retry", color=(40, 130, 65), hover_color=(55, 165, 85))
    menu_btn = Button((cx, 392, btn_w, btn_h), "Main Menu")

    is_new_record = score > 0 and score >= personal_best

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            if retry_btn.is_clicked(event):
                return "play"
            if menu_btn.is_clicked(event):
                return "menu"

        screen.fill(BLACK)
        over_surf = title_font.render("GAME OVER", True, RED)
        screen.blit(over_surf, (WIDTH // 2 - over_surf.get_width() // 2, 55))

        player_surf = small_font.render(f"Player: {username}", True, LIGHT_GRAY)
        screen.blit(player_surf, (WIDTH // 2 - player_surf.get_width() // 2, 120))

        card = pygame.Rect(WIDTH // 2 - 170, 155, 340, 145)
        pygame.draw.rect(screen, DARK_GRAY, card, border_radius=10)
        pygame.draw.rect(screen, LIGHT_GRAY, card, width=2, border_radius=10)

        s_txt = font.render(f"Final Score: {score}", True, WHITE)
        l_txt = font.render(f"Level Reached: {level}", True, WHITE)
        b_txt = font.render(f"Personal Best: {personal_best}", True, GOLD)

        screen.blit(s_txt, (card.x + 24, card.y + 18))
        screen.blit(l_txt, (card.x + 24, card.y + 56))
        screen.blit(b_txt, (card.x + 24, card.y + 94))

        if is_new_record:
            rec_txt = small_font.render("NEW PERSONAL BEST!", True, GOLD)
            screen.blit(rec_txt, (WIDTH // 2 - rec_txt.get_width() // 2, 305))

        retry_btn.draw(screen, font)
        menu_btn.draw(screen, font)

        pygame.display.update()
        clock.tick(30)


def leaderboard_screen(screen, clock, fonts, db):
    title_font, font, small_font = fonts
    rows = db.get_top_10()
    back_btn = Button((WIDTH // 2 - 100, HEIGHT - 65, 200, 44), "Back")

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            if back_btn.is_clicked(event) or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
            ):
                return "menu"

        screen.fill(BLACK)
        title = title_font.render("TOP 10 LEADERBOARD", True, GOLD)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 24))

        # Table Header
        header_y = 85
        pygame.draw.rect(screen, DARK_GRAY, (25, header_y - 6, WIDTH - 50, 32), border_radius=6)
        cols_x = [38, 95, 265, 355, 430]
        headers = ["#", "Username", "Score", "Lvl", "Date"]
        for hx, text in zip(cols_x, headers):
            h_surf = small_font.render(text, True, CYAN)
            screen.blit(h_surf, (hx, header_y))

        if not rows:
            empty_msg = font.render(
                "No records found (or DB offline).", True, LIGHT_GRAY
            )
            screen.blit(empty_msg, (WIDTH // 2 - empty_msg.get_width() // 2, 200))
        else:
            for idx, (uname, sc, lvl, played_at) in enumerate(rows, start=1):
                ry = 122 + (idx - 1) * 31
                row_col = GOLD if idx == 1 else (WHITE if idx <= 3 else LIGHT_GRAY)
                values = [str(idx), uname[:16], str(sc), str(lvl), played_at]
                for cx, val in zip(cols_x, values):
                    v_surf = small_font.render(val, True, row_col)
                    screen.blit(v_surf, (cx, ry))

        back_btn.draw(screen, font)
        pygame.display.update()
        clock.tick(30)


def settings_screen(screen, clock, fonts, settings):
    title_font, font, small_font = fonts
    current_color = list(settings.get("snake_color", [50, 205, 50]))
    grid_on = settings.get("grid_overlay", True)
    sound_on = settings.get("sound", True)

    grid_btn = Button((WIDTH // 2 + 20, 140, 140, 40), "ON" if grid_on else "OFF")
    sound_btn = Button((WIDTH // 2 + 20, 200, 140, 40), "ON" if sound_on else "OFF")
    save_btn = Button(
        (WIDTH // 2 - 120, HEIGHT - 75, 240, 46),
        "Save & Back",
        color=(40, 130, 65),
        hover_color=(55, 165, 85),
    )

    swatch_rects = []
    start_x = WIDTH // 2 - (len(SNAKE_COLOR_PRESETS) * 58) // 2
    for i, (_, rgb) in enumerate(SNAKE_COLOR_PRESETS):
        swatch_rects.append((pygame.Rect(start_x + i * 58, 305, 44, 44), rgb))

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit", settings

            if grid_btn.is_clicked(event):
                grid_on = not grid_on
                grid_btn.text = "ON" if grid_on else "OFF"

            if sound_btn.is_clicked(event):
                sound_on = not sound_on
                sound_btn.text = "ON" if sound_on else "OFF"

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for rect, rgb in swatch_rects:
                    if rect.collidepoint(event.pos):
                        current_color = list(rgb)

            if save_btn.is_clicked(event):
                settings["snake_color"] = current_color
                settings["grid_overlay"] = grid_on
                settings["sound"] = sound_on
                save_settings(settings)
                return "menu", settings

        screen.fill(BLACK)
        title = title_font.render("SETTINGS", True, WHITE)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 40))

        # Toggles
        g_lbl = font.render("Grid Overlay:", True, WHITE)
        screen.blit(g_lbl, (WIDTH // 2 - 170, 148))
        grid_btn.draw(screen, font)

        s_lbl = font.render("Sound Effects:", True, WHITE)
        screen.blit(s_lbl, (WIDTH // 2 - 170, 208))
        sound_btn.draw(screen, font)

        # Color Picker
        c_lbl = font.render("Snake Color:", True, WHITE)
        screen.blit(c_lbl, (WIDTH // 2 - c_lbl.get_width() // 2, 265))

        for rect, rgb in swatch_rects:
            pygame.draw.rect(screen, tuple(rgb), rect, border_radius=8)
            if list(rgb) == current_color:
                pygame.draw.rect(screen, WHITE, rect.inflate(8, 8), width=3, border_radius=10)

        # Preview Snake Segment
        preview_lbl = small_font.render("Preview:", True, LIGHT_GRAY)
        screen.blit(preview_lbl, (WIDTH // 2 - 90, 382))
        for i in range(4):
            seg_rect = pygame.Rect(WIDTH // 2 - 10 + i * 24, 380, 22, 22)
            pygame.draw.rect(screen, tuple(current_color), seg_rect, border_radius=4)

        save_btn.draw(screen, font)
        pygame.display.update()
        clock.tick(30)


def main():
    pygame.mixer.pre_init(44100, -16, 1, 512)
    pygame.init()

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Snake — TSIS 4")
    clock = pygame.time.Clock()

    title_font = pygame.font.SysFont("Verdana", 36, bold=True)
    font = pygame.font.SysFont("Verdana", 20)
    small_font = pygame.font.SysFont("Verdana", 14, bold=True)
    hud_font = pygame.font.SysFont("Verdana", 17, bold=True)

    settings = load_settings()
    db = DatabaseManager()

    state = "menu"
    username = "Player1"
    last_score = 0
    last_level = 1
    personal_best = 0

    while state != "quit":
        if state == "menu":
            state, username = main_menu_screen(
                screen, clock, (title_font, font, small_font), username, db.connected
            )

        elif state == "play":
            personal_best = db.get_personal_best(username)
            game = SnakeGame(
                screen,
                clock,
                (font, small_font, hud_font),
                settings,
                username,
                personal_best,
            )
            state, last_score, last_level = game.run()
            if state == "game_over":
                db.save_session(username, last_score, last_level)
                personal_best = max(personal_best, db.get_personal_best(username), last_score)

        elif state == "game_over":
            state = game_over_screen(
                screen,
                clock,
                (title_font, font, small_font),
                username,
                last_score,
                last_level,
                personal_best,
            )

        elif state == "leaderboard":
            state = leaderboard_screen(screen, clock, (title_font, font, small_font), db)

        elif state == "settings":
            state, settings = settings_screen(
                screen, clock, (title_font, font, small_font), settings
            )

    db.close()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()