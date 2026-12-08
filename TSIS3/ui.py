from typing import Dict, List, Optional, Tuple
import pygame

from persistence import CAR_COLORS, DIFFICULTY_CONFIG
from racer import HEIGHT, WIDTH

BG_DARK = (20, 24, 32)
PANEL_BG = (34, 40, 52)
BORDER_LIGHT = (95, 110, 135)
WHITE = (245, 247, 250)
MUTED = (165, 175, 190)
ACCENT = (55, 145, 240)
ACCENT_HOVER = (80, 168, 255)
GOLD = (255, 205, 50)
SUCCESS = (55, 195, 115)
DANGER = (215, 65, 65)


class Button:
    def __init__(
        self,
        rect: pygame.Rect,
        label: str,
        font: pygame.font.Font,
        bg: Tuple[int, int, int] = ACCENT,
        hover_bg: Tuple[int, int, int] = ACCENT_HOVER,
    ):
        self.rect = rect
        self.label = label
        self.font = font
        self.bg = bg
        self.hover_bg = hover_bg
        self.hovered = False

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                return True
        return False

    def draw(self, surface: pygame.Surface) -> None:
        color = self.hover_bg if self.hovered else self.bg
        pygame.draw.rect(surface, color, self.rect, border_radius=8)
        pygame.draw.rect(surface, WHITE, self.rect, 2, border_radius=8)
        txt = self.font.render(self.label, True, WHITE)
        surface.blit(txt, txt.get_rect(center=self.rect.center))


class TextInput:
    def __init__(self, rect: pygame.Rect, text: str, font: pygame.font.Font, max_len: int = 16):
        self.rect = rect
        self.text = text
        self.font = font
        self.max_len = max_len
        self.active = False

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.active = self.rect.collidepoint(event.pos)
        elif event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                self.active = False
            else:
                if event.unicode and event.unicode.isprintable() and len(self.text) < self.max_len:
                    self.text += event.unicode

    def draw(self, surface: pygame.Surface) -> None:
        border = GOLD if self.active else BORDER_LIGHT
        pygame.draw.rect(surface, PANEL_BG, self.rect, border_radius=7)
        pygame.draw.rect(surface, border, self.rect, 2, border_radius=7)
        display_str = self.text if self.text else "Enter name..."
        color = WHITE if self.text else MUTED
        txt = self.font.render(display_str, True, color)
        surface.blit(txt, (self.rect.x + 12, self.rect.centery - txt.get_height() // 2))


def draw_main_menu(
    surface: pygame.Surface,
    fonts: Dict[str, pygame.font.Font],
    username_input: TextInput,
    buttons: Dict[str, Button],
    settings: Dict,
) -> None:
    surface.fill(BG_DARK)
    title = fonts["title"].render("TURBO RACER", True, GOLD)
    sub = fonts["small"].render(f"Diff: {settings['difficulty']} | Car: {settings['car_color']}", True, MUTED)
    surface.blit(title, title.get_rect(center=(WIDTH // 2, 72)))
    surface.blit(sub, sub.get_rect(center=(WIDTH // 2, 108)))

    lbl = fonts["small"].render("Driver Name:", True, WHITE)
    surface.blit(lbl, (40, 140))
    username_input.draw(surface)

    for btn in buttons.values():
        btn.draw(surface)


def draw_settings_screen(
    surface: pygame.Surface,
    fonts: Dict[str, pygame.font.Font],
    settings: Dict,
    buttons: Dict[str, Button],
) -> None:
    surface.fill(BG_DARK)
    title = fonts["header"].render("SETTINGS", True, GOLD)
    surface.blit(title, title.get_rect(center=(WIDTH // 2, 52)))

    # Звук
    sound_lbl = fonts["medium"].render("Sound:", True, WHITE)
    surface.blit(sound_lbl, (40, 122))
    buttons["sound"].label = "ON" if settings["sound"] else "OFF"
    buttons["sound"].bg = SUCCESS if settings["sound"] else DANGER
    buttons["sound"].hover_bg = SUCCESS if settings["sound"] else DANGER
    buttons["sound"].draw(surface)

    # Цвет машины
    color_lbl = fonts["medium"].render(f"Car Color: {settings['car_color']}", True, WHITE)
    surface.blit(color_lbl, (40, 192))
    for name, btn in buttons.items():
        if name.startswith("color_"):
            c_name = name.replace("color_", "")
            btn.bg = CAR_COLORS[c_name]
            btn.hover_bg = CAR_COLORS[c_name]
            btn.draw(surface)
            if settings["car_color"] == c_name:
                pygame.draw.rect(surface, GOLD, btn.rect.inflate(6, 6), 3, border_radius=10)

    # Сложность
    diff_lbl = fonts["medium"].render(f"Difficulty: {settings['difficulty']}", True, WHITE)
    surface.blit(diff_lbl, (40, 325))
    for d_name in DIFFICULTY_CONFIG:
        btn = buttons[f"diff_{d_name}"]
        btn.bg = ACCENT if settings["difficulty"] == d_name else PANEL_BG
        btn.hover_bg = ACCENT_HOVER if settings["difficulty"] == d_name else BORDER_LIGHT
        btn.draw(surface)

    buttons["back"].draw(surface)


def draw_leaderboard_screen(
    surface: pygame.Surface,
    fonts: Dict[str, pygame.font.Font],
    entries: List[Dict],
    back_button: Button,
) -> None:
    surface.fill(BG_DARK)
    title = fonts["header"].render("TOP 10 LEADERBOARD", True, GOLD)
    surface.blit(title, title.get_rect(center=(WIDTH // 2, 46)))

    hdr_font = fonts["small"]
    surface.blit(hdr_font.render("#", True, MUTED), (24, 92))
    surface.blit(hdr_font.render("Name", True, MUTED), (56, 92))
    surface.blit(hdr_font.render("Dist", True, MUTED), (205, 92))
    surface.blit(hdr_font.render("Score", True, MUTED), (285, 92))
    pygame.draw.line(surface, BORDER_LIGHT, (20, 116), (WIDTH - 20, 116), 1)

    if not entries:
        empty = fonts["medium"].render("No records yet. Play a race!", True, MUTED)
        surface.blit(empty, empty.get_rect(center=(WIDTH // 2, 260)))
    else:
        for idx, item in enumerate(entries[:10], start=1):
            y = 126 + (idx - 1) * 34
            row_color = GOLD if idx == 1 else WHITE
            surface.blit(hdr_font.render(f"{idx}", True, row_color), (24, y))
            surface.blit(hdr_font.render(str(item["name"])[:13], True, row_color), (56, y))
            surface.blit(hdr_font.render(f"{item['distance']}m", True, MUTED), (205, y))
            surface.blit(hdr_font.render(f"{item['score']}", True, row_color), (285, y))

    back_button.draw(surface)


def draw_game_over_screen(
    surface: pygame.Surface,
    fonts: Dict[str, pygame.font.Font],
    player_name: str,
    score: int,
    distance: int,
    coins: int,
    finished: bool,
    buttons: Dict[str, Button],
) -> None:
    surface.fill(BG_DARK)
    heading_text = "COURSE COMPLETE!" if finished else "GAME OVER"
    heading_color = SUCCESS if finished else DANGER
    title = fonts["header"].render(heading_text, True, heading_color)
    surface.blit(title, title.get_rect(center=(WIDTH // 2, 95)))

    card = pygame.Rect(42, 150, WIDTH - 84, 210)
    pygame.draw.rect(surface, PANEL_BG, card, border_radius=10)
    pygame.draw.rect(surface, BORDER_LIGHT, card, 2, border_radius=10)

    lines = [
        f"Driver: {player_name}",
        f"Final Score: {score}",
        f"Distance: {distance}m",
        f"Coins Collected: {coins}",
    ]
    for i, text in enumerate(lines):
        col = GOLD if i == 1 else WHITE
        lbl = fonts["medium"].render(text, True, col)
        surface.blit(lbl, lbl.get_rect(center=(WIDTH // 2, 182 + i * 44)))

    for btn in buttons.values():
        btn.draw(surface)