import sys
import pygame

from persistence import (
    CAR_COLORS,
    DIFFICULTY_CONFIG,
    load_leaderboard,
    load_settings,
    record_score,
    save_settings,
)
from racer import FPS, HEIGHT, RaceSession, SoundManager, WIDTH
from ui import (
    Button,
    TextInput,
    draw_game_over_screen,
    draw_leaderboard_screen,
    draw_main_menu,
    draw_settings_screen,
)


def create_fonts() -> dict[str, pygame.font.Font]:
    return {
        "title": pygame.font.SysFont("Verdana", 38, bold=True),
        "header": pygame.font.SysFont("Verdana", 30, bold=True),
        "medium": pygame.font.SysFont("Verdana", 20, bold=True),
        "small": pygame.font.SysFont("Verdana", 16),
        "hud": pygame.font.SysFont("Verdana", 15, bold=True),
        "coin": pygame.font.SysFont("Verdana", 12, bold=True),
        "badge": pygame.font.SysFont("Verdana", 14, bold=True),
    }


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("TSIS 3 - Racer")
    clock = pygame.time.Clock()
    fonts = create_fonts()

    settings = load_settings()
    sound = SoundManager(enabled=settings["sound"])
    leaderboard = load_leaderboard()

    state = "menu"  # menu | playing | settings | leaderboard | game_over
    session: RaceSession | None = None
    last_result: dict | None = None

    username_input = TextInput(
        pygame.Rect(40, 168, WIDTH - 80, 42),
        settings["last_username"],
        fonts["medium"],
        max_len=16,
    )

    menu_buttons = {
        "play": Button(pygame.Rect(70, 240, WIDTH - 140, 48), "Play", fonts["medium"]),
        "leaderboard": Button(pygame.Rect(70, 302, WIDTH - 140, 48), "Leaderboard", fonts["medium"]),
        "settings": Button(pygame.Rect(70, 364, WIDTH - 140, 48), "Settings", fonts["medium"]),
        "quit": Button(pygame.Rect(70, 426, WIDTH - 140, 48), "Quit", fonts["medium"]),
    }

    settings_buttons: dict[str, Button] = {
        "sound": Button(pygame.Rect(220, 114, 130, 40), "ON", fonts["small"]),
        "back": Button(pygame.Rect(80, 500, WIDTH - 160, 46), "Back", fonts["medium"]),
    }
    color_names = list(CAR_COLORS.keys())
    for idx, c_name in enumerate(color_names):
        col = idx % 3
        row = idx // 3
        x = 40 + col * 110
        y = 228 + row * 44
        settings_buttons[f"color_{c_name}"] = Button(
            pygame.Rect(x, y, 100, 36), c_name, fonts["small"]
        )

    diff_names = list(DIFFICULTY_CONFIG.keys())
    for idx, d_name in enumerate(diff_names):
        x = 40 + idx * 110
        settings_buttons[f"diff_{d_name}"] = Button(
            pygame.Rect(x, 362, 100, 38), d_name, fonts["small"]
        )

    leaderboard_back = Button(pygame.Rect(80, 515, WIDTH - 160, 46), "Back", fonts["medium"])

    game_over_buttons = {
        "retry": Button(pygame.Rect(70, 395, WIDTH - 140, 48), "Retry", fonts["medium"]),
        "menu": Button(pygame.Rect(70, 456, WIDTH - 140, 48), "Main Menu", fonts["medium"]),
    }

    def start_new_race() -> None:
        nonlocal session, state
        clean_name = username_input.text.strip()[:16] or "Player1"
        username_input.text = clean_name
        settings["last_username"] = clean_name
        save_settings(settings)
        session = RaceSession(settings, sound, fonts)
        state = "playing"

    while True:
        dt = min(0.05, clock.tick(FPS) / 1000.0)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                save_settings(settings)
                pygame.quit()
                sys.exit()

            if state == "menu":
                username_input.handle_event(event)
                if menu_buttons["play"].handle_event(event):
                    start_new_race()
                elif menu_buttons["leaderboard"].handle_event(event):
                    leaderboard = load_leaderboard()
                    state = "leaderboard"
                elif menu_buttons["settings"].handle_event(event):
                    state = "settings"
                elif menu_buttons["quit"].handle_event(event):
                    save_settings(settings)
                    pygame.quit()
                    sys.exit()

            elif state == "settings":
                if settings_buttons["sound"].handle_event(event):
                    settings["sound"] = not settings["sound"]
                    sound.set_enabled(settings["sound"])
                    save_settings(settings)
                for c_name in color_names:
                    if settings_buttons[f"color_{c_name}"].handle_event(event):
                        settings["car_color"] = c_name
                        save_settings(settings)
                for d_name in diff_names:
                    if settings_buttons[f"diff_{d_name}"].handle_event(event):
                        settings["difficulty"] = d_name
                        save_settings(settings)
                if settings_buttons["back"].handle_event(event):
                    state = "menu"

            elif state == "leaderboard":
                if leaderboard_back.handle_event(event) or (
                    event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
                ):
                    state = "menu"

            elif state == "playing":
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    state = "menu"

            elif state == "game_over":
                if game_over_buttons["retry"].handle_event(event):
                    start_new_race()
                elif game_over_buttons["menu"].handle_event(event):
                    state = "menu"

        if state == "menu":
            draw_main_menu(screen, fonts, username_input, menu_buttons, settings)

        elif state == "settings":
            draw_settings_screen(screen, fonts, settings, settings_buttons)

        elif state == "leaderboard":
            draw_leaderboard_screen(screen, fonts, leaderboard, leaderboard_back)

        elif state == "playing" and session is not None:
            session.update(dt)
            session.draw(screen)
            if session.game_over or session.finished:
                final_score = session.total_score()
                final_dist = int(session.distance)
                final_coins = session.coins
                player_name = username_input.text.strip()[:16] or "Player1"
                leaderboard = record_score(player_name, final_score, final_dist, final_coins)
                last_result = {
                    "name": player_name,
                    "score": final_score,
                    "distance": final_dist,
                    "coins": final_coins,
                    "finished": session.finished,
                }
                state = "game_over"

        elif state == "game_over" and last_result is not None:
            draw_game_over_screen(
                screen,
                fonts,
                player_name=last_result["name"],
                score=last_result["score"],
                distance=last_result["distance"],
                coins=last_result["coins"],
                finished=last_result["finished"],
                buttons=game_over_buttons,
            )

        pygame.display.update()


if __name__ == "__main__":
    main()