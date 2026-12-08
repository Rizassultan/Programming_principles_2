import array
from collections import deque
import math
import random
import pygame
from config import (
    BASE_FPS, BLACK, BROWN, CELL, COLS, DARK_GRAY, FOOD_TYPES,
    FOODS_PER_LEVEL, FPS_STEP, GOLD, GRAY, HUD_H, LIGHT_GRAY,
    POISON_COLOR, POWERUP_FIELD_LIFETIME, POWERUP_TYPES, ROWS, WHITE, WIDTH
)


def generate_beep(frequency=440, duration_ms=90, volume=0.2):
    """Synthesizes a simple retro sound effect in memory using pygame.mixer."""
    if not pygame.mixer.get_init():
        return None
    sample_rate = 44100
    n_samples = int(sample_rate * duration_ms / 1000)
    buf = array.array("h")
    amplitude = int(32767 * volume)
    for i in range(n_samples):
        val = int(amplitude * math.sin(2 * math.pi * frequency * i / sample_rate))
        buf.append(val)
    return pygame.mixer.Sound(buffer=buf)


class SoundEffects:
    def __init__(self):
        self.eat = generate_beep(580, 70, 0.2)
        self.poison = generate_beep(180, 180, 0.25)
        self.powerup = generate_beep(820, 120, 0.2)
        self.shield_break = generate_beep(300, 140, 0.25)
        self.level_up = generate_beep(700, 160, 0.2)
        self.game_over = generate_beep(140, 350, 0.3)

    def play(self, sound, enabled):
        if enabled and sound is not None:
            sound.play()


def get_free_cells(blocked_sets):
    occupied = set().union(*blocked_sets)
    return [
        (x, y)
        for x in range(1, COLS - 1)
        for y in range(1, ROWS - 1)
        if (x, y) not in occupied
    ]


class Food:
    def __init__(self, blocked_sets):
        self.weight = random.choices(
            list(FOOD_TYPES), weights=[v[2] for v in FOOD_TYPES.values()]
        )[0]
        self.color, self.lifetime, _ = FOOD_TYPES[self.weight]
        self.born = pygame.time.get_ticks()
        free = get_free_cells(blocked_sets)
        self.pos = random.choice(free) if free else (COLS // 2, ROWS // 2)

    def time_left(self):
        return self.lifetime - (pygame.time.get_ticks() - self.born)

    def expired(self):
        return self.time_left() <= 0

    def draw(self, surface, font):
        x, y = self.pos
        rect = pygame.Rect(x * CELL, y * CELL + HUD_H, CELL, CELL)
        pygame.draw.rect(surface, self.color, rect, border_radius=6)
        label = font.render(str(self.weight), True, WHITE)
        surface.blit(label, label.get_rect(center=rect.center))
        frac = max(0.0, self.time_left() / self.lifetime)
        pygame.draw.rect(surface, WHITE, (rect.x, rect.bottom - 3, int(CELL * frac), 3))


class PoisonFood:
    def __init__(self, blocked_sets):
        self.color = POISON_COLOR
        self.lifetime = 11000
        self.born = pygame.time.get_ticks()
        free = get_free_cells(blocked_sets)
        self.pos = random.choice(free) if free else None

    def expired(self):
        return (pygame.time.get_ticks() - self.born) >= self.lifetime

    def draw(self, surface, font):
        if not self.pos:
            return
        x, y = self.pos
        rect = pygame.Rect(x * CELL, y * CELL + HUD_H, CELL, CELL)
        pygame.draw.rect(surface, self.color, rect, border_radius=6)
        pygame.draw.rect(surface, (255, 80, 80), rect, width=1, border_radius=6)
        label = font.render("X", True, WHITE)
        surface.blit(label, label.get_rect(center=rect.center))


class PowerUp:
    def __init__(self, blocked_sets):
        self.kind = random.choice(list(POWERUP_TYPES.keys()))
        cfg = POWERUP_TYPES[self.kind]
        self.color = cfg["color"]
        self.label = cfg["label"]
        self.duration = cfg["duration"]
        self.born = pygame.time.get_ticks()
        free = get_free_cells(blocked_sets)
        self.pos = random.choice(free) if free else None

    def time_left(self):
        return POWERUP_FIELD_LIFETIME - (pygame.time.get_ticks() - self.born)

    def expired(self):
        return self.time_left() <= 0

    def draw(self, surface, font):
        if not self.pos:
            return
        x, y = self.pos
        rect = pygame.Rect(x * CELL, y * CELL + HUD_H, CELL, CELL)
        pygame.draw.ellipse(surface, self.color, rect)
        pygame.draw.ellipse(surface, WHITE, rect, width=2)
        lbl = font.render(self.label, True, BLACK)
        surface.blit(lbl, lbl.get_rect(center=rect.center))


class SnakeGame:
    def __init__(self, screen, clock, fonts, settings, username, personal_best):
        self.screen = screen
        self.clock = clock
        self.font, self.small_font, self.hud_font = fonts
        self.settings = settings
        self.username = username
        self.personal_best = personal_best
        self.sounds = SoundEffects()

        self.border_walls = self._create_borders()
        self.obstacles = set()
        self.snake = [(6, ROWS // 2), (5, ROWS // 2), (4, ROWS // 2)]
        self.direction = (1, 0)
        self.next_dir = (1, 0)

        self.score = 0
        self.level = 1
        self.foods_eaten = 0
        self.grow = 0

        # Active power-up states
        self.speed_until = 0
        self.slow_until = 0
        self.has_shield = False

        self.food = Food([self.border_walls, self.obstacles, set(self.snake)])
        self.poison = PoisonFood(
            [self.border_walls, self.obstacles, set(self.snake), {self.food.pos}]
        )
        self.powerup = None
        self.next_powerup_spawn = pygame.time.get_ticks() + random.randint(4000, 8000)

    @staticmethod
    def _create_borders():
        walls = set()
        for x in range(COLS):
            walls |= {(x, 0), (x, ROWS - 1)}
        for y in range(ROWS):
            walls |= {(0, y), (COLS - 1, y)}
        return walls

    def _is_trapped(self, candidate_walls):
        """Ensures the snake head still has at least 25 reachable open tiles via BFS."""
        head = self.snake[0]
        body_set = set(self.snake[1:])
        visited = {head}
        queue = deque([head])
        min_open_space = max(25, len(self.snake) + 10)

        while queue:
            cx, cy = queue.popleft()
            if len(visited) >= min_open_space:
                return False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = cx + dx, cy + dy
                nxt = (nx, ny)
                if (
                    0 < nx < COLS - 1
                    and 0 < ny < ROWS - 1
                    and nxt not in visited
                    and nxt not in candidate_walls
                    and nxt not in body_set
                ):
                    visited.add(nxt)
                    queue.append(nxt)
        return True

    def generate_level_obstacles(self):
        """Starting from Level 3, spawns static wall blocks without trapping the snake."""
        self.obstacles.clear()
        if self.level < 3:
            return

        # Keep a 3-tile safety buffer around the snake head and forward path
        hx, hy = self.snake[0]
        safe_zone = {
            (hx + dx, hy + dy)
            for dx in range(-3, 4)
            for dy in range(-3, 4)
        }
        forbidden = self.border_walls | set(self.snake) | safe_zone

        num_blocks = min(6 + (self.level - 3) * 3, 24)
        attempts = 0
        while len(self.obstacles) < num_blocks and attempts < 200:
            attempts += 1
            rx = random.randint(2, COLS - 3)
            ry = random.randint(2, ROWS - 3)
            pos = (rx, ry)
            if pos in forbidden or pos in self.obstacles:
                continue

            test_walls = self.border_walls | self.obstacles | {pos}
            if not self._is_trapped(test_walls):
                self.obstacles.add(pos)

    def current_fps(self):
        now = pygame.time.get_ticks()
        fps = BASE_FPS + (self.level - 1) * FPS_STEP
        if now < self.speed_until:
            fps = int(fps * 1.5)
        elif now < self.slow_until:
            fps = max(4, int(fps * 0.6))
        return fps

    def spawn_food(self):
        blocked = [self.border_walls, self.obstacles, set(self.snake)]
        if self.poison and self.poison.pos:
            blocked.append({self.poison.pos})
        if self.powerup and self.powerup.pos:
            blocked.append({self.powerup.pos})
        self.food = Food(blocked)

    def spawn_poison(self):
        blocked = [self.border_walls, self.obstacles, set(self.snake), {self.food.pos}]
        if self.powerup and self.powerup.pos:
            blocked.append({self.powerup.pos})
        self.poison = PoisonFood(blocked)

    def spawn_powerup(self):
        blocked = [self.border_walls, self.obstacles, set(self.snake), {self.food.pos}]
        if self.poison and self.poison.pos:
            blocked.append({self.poison.pos})
        self.powerup = PowerUp(blocked)

    def run(self):
        sound_on = self.settings.get("sound", True)

        while True:
            now = pygame.time.get_ticks()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return ("quit", self.score, self.level)
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return ("menu", self.score, self.level)
                    keys = {
                        pygame.K_UP: (0, -1),
                        pygame.K_w: (0, -1),
                        pygame.K_DOWN: (0, 1),
                        pygame.K_s: (0, 1),
                        pygame.K_LEFT: (-1, 0),
                        pygame.K_a: (-1, 0),
                        pygame.K_RIGHT: (1, 0),
                        pygame.K_d: (1, 0),
                    }
                    if event.key in keys:
                        d = keys[event.key]
                        if (d[0] + self.direction[0], d[1] + self.direction[1]) != (0, 0):
                            self.next_dir = d

            self.direction = self.next_dir
            head = (self.snake[0][0] + self.direction[0], self.snake[0][1] + self.direction[1])

            all_walls = self.border_walls | self.obstacles
            hit_wall = head in all_walls
            hit_self = head in self.snake

            if hit_wall or hit_self:
                if self.has_shield:
                    self.has_shield = False
                    self.sounds.play(self.sounds.shield_break, sound_on)
                    # If hitting a border/obstacle, bounce/slide safely or wrap to safe cell
                    if hit_wall:
                        # Find a safe perpendicular or reverse turn so the snake survives
                        safe_moves = [
                            (dx, dy)
                            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                            if (self.snake[0][0] + dx, self.snake[0][1] + dy) not in all_walls
                            and (self.snake[0][0] + dx, self.snake[0][1] + dy) not in self.snake
                        ]
                        if safe_moves:
                            self.direction = self.next_dir = safe_moves[0]
                            head = (
                                self.snake[0][0] + self.direction[0],
                                self.snake[0][1] + self.direction[1],
                            )
                        else:
                            self.sounds.play(self.sounds.game_over, sound_on)
                            return ("game_over", self.score, self.level)
                else:
                    self.sounds.play(self.sounds.game_over, sound_on)
                    return ("game_over", self.score, self.level)

            self.snake.insert(0, head)

            # Check Normal Food
            if head == self.food.pos:
                self.score += 10 * self.food.weight
                self.grow += self.food.weight
                self.foods_eaten += 1
                self.sounds.play(self.sounds.eat, sound_on)

                if self.foods_eaten % FOODS_PER_LEVEL == 0:
                    self.level += 1
                    self.sounds.play(self.sounds.level_up, sound_on)
                    self.generate_level_obstacles()

                self.spawn_food()

            # Check Poison Food
            if self.poison and head == self.poison.pos:
                self.sounds.play(self.sounds.poison, sound_on)
                # Remove 2 segments (plus the normal tail pop below = net -2)
                for _ in range(2):
                    if self.snake:
                        self.snake.pop()
                self.spawn_poison()

            # Growth / Tail Management
            if self.grow > 0:
                self.grow -= 1
            elif self.snake:
                self.snake.pop()

            # Game over if poison reduced snake length to 1 or less
            if len(self.snake) <= 1:
                self.sounds.play(self.sounds.game_over, sound_on)
                return ("game_over", self.score, self.level)

            # Check Power-up Collection
            if self.powerup and head == self.powerup.pos:
                self.sounds.play(self.sounds.powerup, sound_on)
                if self.powerup.kind == "speed":
                    self.speed_until = now + self.powerup.duration
                    self.slow_until = 0
                elif self.powerup.kind == "slow":
                    self.slow_until = now + self.powerup.duration
                    self.speed_until = 0
                elif self.powerup.kind == "shield":
                    self.has_shield = True
                self.powerup = None
                self.next_powerup_spawn = now + random.randint(5000, 10000)

            # Expirations & Respawns
            if self.food.expired() or self.food.pos in all_walls:
                self.spawn_food()

            if self.poison is None or self.poison.expired() or self.poison.pos in all_walls:
                self.spawn_poison()

            if self.powerup is not None:
                if self.powerup.expired() or self.powerup.pos in all_walls:
                    self.powerup = None
                    self.next_powerup_spawn = now + random.randint(4000, 8000)
            elif now >= self.next_powerup_spawn:
                self.spawn_powerup()

            self._draw(now)
            self.clock.tick(self.current_fps())

    def _draw(self, now):
        self.screen.fill(GRAY)

        # Optional Grid Overlay
        if self.settings.get("grid_overlay", True):
            for x in range(1, COLS):
                pygame.draw.line(
                    self.screen, DARK_GRAY, (x * CELL, HUD_H), (x * CELL, ROWS * CELL + HUD_H)
                )
            for y in range(1, ROWS):
                pygame.draw.line(
                    self.screen, DARK_GRAY, (0, y * CELL + HUD_H), (WIDTH, y * CELL + HUD_H)
                )

        # Borders & Level 3+ Obstacles
        for w in self.border_walls:
            pygame.draw.rect(self.screen, BROWN, (w[0] * CELL, w[1] * CELL + HUD_H, CELL, CELL))
        for obs in self.obstacles:
            rect = pygame.Rect(obs[0] * CELL, obs[1] * CELL + HUD_H, CELL, CELL)
            pygame.draw.rect(self.screen, (150, 95, 55), rect)
            pygame.draw.rect(self.screen, (90, 55, 30), rect, width=2)

        # Items
        self.food.draw(self.screen, self.small_font)
        if self.poison:
            self.poison.draw(self.screen, self.small_font)
        if self.powerup:
            self.powerup.draw(self.screen, self.small_font)

        # Snake
        body_color = tuple(self.settings.get("snake_color", [50, 205, 50]))
        head_color = tuple(max(0, min(255, int(c * 0.7))) for c in body_color)
        for i, seg in enumerate(self.snake):
            rect = pygame.Rect(seg[0] * CELL, seg[1] * CELL + HUD_H, CELL, CELL)
            pygame.draw.rect(self.screen, head_color if i == 0 else body_color, rect, border_radius=4)
            if self.has_shield:
                pygame.draw.rect(self.screen, GOLD, rect, width=2, border_radius=4)

        # Top HUD Bar
        pygame.draw.rect(self.screen, BLACK, (0, 0, WIDTH, HUD_H))
        pygame.draw.line(self.screen, LIGHT_GRAY, (0, HUD_H - 1), (WIDTH, HUD_H - 1))

        best_display = max(self.personal_best, self.score)
        score_txt = self.hud_font.render(f"Score: {self.score}", True, WHITE)
        best_txt = self.hud_font.render(f"Best: {best_display}", True, GOLD)
        lvl_txt = self.hud_font.render(f"Lvl: {self.level}", True, WHITE)

        self.screen.blit(score_txt, (12, 12))
        self.screen.blit(best_txt, (145, 12))
        self.screen.blit(lvl_txt, (WIDTH - lvl_txt.get_width() - 12, 12))

        # Active Power-up Status Indicator in HUD
        status_parts = []
        if now < self.speed_until:
            status_parts.append(f"SPD {(self.speed_until - now) // 1000 + 1}s")
        if now < self.slow_until:
            status_parts.append(f"SLO {(self.slow_until - now) // 1000 + 1}s")
        if self.has_shield:
            status_parts.append("SHIELD")

        if status_parts:
            buff_txt = self.small_font.render(" | ".join(status_parts), True, GOLD)
            self.screen.blit(buff_txt, (WIDTH // 2 - buff_txt.get_width() // 2 + 25, 15))

        pygame.display.update()