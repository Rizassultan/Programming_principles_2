import math
import random
from typing import Dict, List, Optional, Tuple
import pygame

from persistence import CAR_COLORS, DIFFICULTY_CONFIG

WIDTH, HEIGHT, FPS = 400, 600, 60
ROAD_LEFT, ROAD_RIGHT = 40, 360
ROAD_WIDTH = ROAD_RIGHT - ROAD_LEFT
LANE_COUNT = 3
LANE_WIDTH = ROAD_WIDTH // LANE_COUNT
LANE_CENTERS = [ROAD_LEFT + LANE_WIDTH * i + LANE_WIDTH // 2 for i in range(LANE_COUNT)]

FINISH_DISTANCE = 1500  # метров до финиша заезда
N_COINS_FOR_BOOST = 10
ENEMY_BOOST = 1.5

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (62, 62, 68)
DARK_GRAY = (42, 42, 46)
GREEN = (34, 139, 34)
RED = (210, 40, 40)
YELLOW = (255, 235, 110)
CYAN = (60, 220, 255)
ORANGE = (255, 145, 30)
LIME = (90, 235, 120)

COIN_TYPES = [
    (1, (205, 127, 50), 0.60),
    (2, (192, 192, 192), 0.30),
    (5, (255, 200, 0), 0.10),
]


class SoundManager:
    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self.sounds: Dict[str, Optional[pygame.mixer.Sound]] = {}
        self._init_sounds()

    def _init_sounds(self) -> None:
        if not pygame.mixer.get_init():
            try:
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            except pygame.error:
                self.enabled = False
                return

        try:
            import numpy as np
        except ImportError:
            self.sounds = {"coin": None, "powerup": None, "crash": None, "shield": None}
            return

        sample_rate = 22050

        def tone(freq: float, duration: float, volume: float = 0.2, slide: float = 0.0) -> pygame.mixer.Sound:
            n_samples = int(sample_rate * duration)
            t = np.linspace(0, duration, n_samples, endpoint=False)
            inst_freq = freq + slide * t
            phase = 2 * np.pi * np.cumsum(inst_freq) / sample_rate
            env = np.linspace(1.0, 0.05, n_samples)
            wave = np.sin(phase) * env * volume
            pcm = np.int16(wave * 32767)
            return pygame.mixer.Sound(buffer=pcm.tobytes())

        try:
            self.sounds["coin"] = tone(780, 0.09, 0.18, slide=260)
            self.sounds["powerup"] = tone(520, 0.18, 0.22, slide=420)
            self.sounds["shield"] = tone(360, 0.14, 0.22, slide=-120)
            self.sounds["crash"] = tone(140, 0.28, 0.28, slide=-70)
        except Exception:
            self.sounds = {"coin": None, "powerup": None, "crash": None, "shield": None}

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled

    def play(self, name: str) -> None:
        if not self.enabled:
            return
        snd = self.sounds.get(name)
        if snd is not None:
            try:
                snd.play()
            except pygame.error:
                pass


class Player(pygame.sprite.Sprite):
    def __init__(self, car_color_name: str = "Blue"):
        super().__init__()
        self.color_name = car_color_name
        self.base_color = CAR_COLORS.get(car_color_name, CAR_COLORS["Blue"])
        self.image = pygame.Surface((40, 70), pygame.SRCALPHA)
        self._build_sprite()
        self.rect = self.image.get_rect(center=(LANE_CENTERS[1], HEIGHT - 70))
        self.slow_timer = 0.0

    def _build_sprite(self) -> None:
        self.image.fill((0, 0, 0, 0))
        pygame.draw.rect(self.image, self.base_color, (0, 0, 40, 70), border_radius=8)
        pygame.draw.rect(self.image, BLACK, (0, 0, 40, 70), 2, border_radius=8)
        pygame.draw.rect(self.image, YELLOW, (6, 10, 28, 14), border_radius=3)
        pygame.draw.rect(self.image, (25, 30, 40), (7, 46, 26, 12), border_radius=2)

    def update(self, dt: float, speed_mult: float = 1.0) -> None:
        if self.slow_timer > 0:
            self.slow_timer = max(0.0, self.slow_timer - dt)
        move_speed = 6.2 * speed_mult * (0.65 if self.slow_timer > 0 else 1.0)
        keys = pygame.key.get_pressed()
        if (keys[pygame.K_LEFT] or keys[pygame.K_a]) and self.rect.left > ROAD_LEFT + 4:
            self.rect.x -= move_speed
        if (keys[pygame.K_RIGHT] or keys[pygame.K_d]) and self.rect.right < ROAD_RIGHT - 4:
            self.rect.x += move_speed
        self.rect.left = max(ROAD_LEFT + 4, self.rect.left)
        self.rect.right = min(ROAD_RIGHT - 4, self.rect.right)


class TrafficCar(pygame.sprite.Sprite):
    ENEMY_PALETTE = [
        (210, 40, 40),
        (230, 120, 35),
        (165, 50, 180),
        (45, 165, 150),
    ]

    def __init__(self, lane_idx: int, y_pos: int = -80, extra_speed: float = 0.0):
        super().__init__()
        self.lane_idx = lane_idx
        self.extra_speed = extra_speed
        color = random.choice(self.ENEMY_PALETTE)
        self.image = pygame.Surface((40, 70), pygame.SRCALPHA)
        pygame.draw.rect(self.image, color, (0, 0, 40, 70), border_radius=8)
        pygame.draw.rect(self.image, BLACK, (0, 0, 40, 70), 2, border_radius=8)
        pygame.draw.rect(self.image, YELLOW, (6, 46, 28, 14), border_radius=3)
        self.rect = self.image.get_rect(center=(LANE_CENTERS[lane_idx], y_pos))

    def update(self, road_speed: float) -> bool:
        self.rect.y += road_speed * 0.82 + self.extra_speed
        if self.rect.top > HEIGHT:
            self.kill()
            return True
        return False


class Hazard(pygame.sprite.Sprite):
    """
    kinds:
      - 'oil': масляное пятно / зона замедления (замедляет игрока)
      - 'pothole': выбоина (наносит урон / сбивает, если нет защиты)
      - 'barrier': дорожный барьер (препятствие)
      - 'moving_barrier': динамический движущийся поперёк дороги барьер
    """

    def __init__(self, kind: str, lane_idx: int, y_pos: int = -40):
        super().__init__()
        self.kind = kind
        self.lane_idx = lane_idx
        self.move_dir = random.choice([-1, 1])

        if kind == "oil":
            w, h = 54, 34
            self.image = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.ellipse(self.image, (25, 25, 32, 225), (0, 0, w, h))
            pygame.draw.ellipse(self.image, (90, 90, 115, 180), (8, 6, 20, 10))
            self.rect = self.image.get_rect(center=(LANE_CENTERS[lane_idx], y_pos))
        elif kind == "pothole":
            w, h = 46, 28
            self.image = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.ellipse(self.image, (30, 26, 24), (0, 0, w, h))
            pygame.draw.ellipse(self.image, (85, 80, 76), (3, 3, w - 6, h - 6), 2)
            self.rect = self.image.get_rect(center=(LANE_CENTERS[lane_idx], y_pos))
        elif kind == "moving_barrier":
            w, h = 68, 20
            self.image = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.rect(self.image, ORANGE, (0, 0, w, h), border_radius=4)
            pygame.draw.rect(self.image, BLACK, (0, 0, w, h), 2, border_radius=4)
            for x in range(6, w - 6, 14):
                pygame.draw.line(self.image, BLACK, (x, 2), (x + 8, h - 2), 3)
            self.rect = self.image.get_rect(center=(WIDTH // 2, y_pos))
        else:  # 'barrier'
            w, h = 62, 20
            self.image = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.rect(self.image, (220, 70, 35), (0, 0, w, h), border_radius=4)
            pygame.draw.rect(self.image, WHITE, (0, 0, w, h), 2, border_radius=4)
            for x in range(6, w - 6, 14):
                pygame.draw.line(self.image, WHITE, (x, 2), (x + 8, h - 2), 2)
            self.rect = self.image.get_rect(center=(LANE_CENTERS[lane_idx], y_pos))

    def update(self, road_speed: float) -> None:
        self.rect.y += road_speed
        if self.kind == "moving_barrier":
            self.rect.x += self.move_dir * 2.4
            if self.rect.left <= ROAD_LEFT + 6:
                self.rect.left = ROAD_LEFT + 6
                self.move_dir = 1
            elif self.rect.right >= ROAD_RIGHT - 6:
                self.rect.right = ROAD_RIGHT - 6
                self.move_dir = -1
        if self.rect.top > HEIGHT + 20:
            self.kill()


class RoadStrip:
    """Динамическое событие на трассе: полоса нитро-ускорения или лежачий полицейский."""

    def __init__(self, kind: str, lane_idx: int, y_pos: int = -50):
        self.kind = kind  # 'nitro_strip' или 'speed_bump'
        self.lane_idx = lane_idx
        self.rect = pygame.Rect(0, 0, 56, 26)
        self.rect.center = (LANE_CENTERS[lane_idx], y_pos)
        self.triggered = False

    def update(self, road_speed: float) -> bool:
        self.rect.y += road_speed
        return self.rect.top > HEIGHT + 20

    def draw(self, surface: pygame.Surface) -> None:
        if self.kind == "nitro_strip":
            pygame.draw.rect(surface, (15, 95, 130), self.rect, border_radius=5)
            pygame.draw.rect(surface, CYAN, self.rect, 2, border_radius=5)
            cx, cy = self.rect.center
            pygame.draw.polygon(surface, CYAN, [(cx, cy - 8), (cx - 10, cy + 5), (cx + 10, cy + 5)])
        else:  # speed_bump
            pygame.draw.rect(surface, (235, 190, 30), self.rect, border_radius=6)
            pygame.draw.rect(surface, BLACK, self.rect, 2, border_radius=6)


class Coin(pygame.sprite.Sprite):
    def __init__(self, lane_idx: int, coin_font: pygame.font.Font):
        super().__init__()
        self.value, color, _ = random.choices(
            COIN_TYPES, weights=[t[2] for t in COIN_TYPES]
        )[0]
        size = 20 + self.value * 2
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(self.image, color, (size // 2, size // 2), size // 2)
        pygame.draw.circle(self.image, BLACK, (size // 2, size // 2), size // 2, 2)
        label = coin_font.render(str(self.value), True, BLACK)
        self.image.blit(label, label.get_rect(center=(size // 2, size // 2)))
        self.rect = self.image.get_rect(center=(LANE_CENTERS[lane_idx], -30))

    def update(self, road_speed: float) -> None:
        self.rect.y += road_speed
        if self.rect.top > HEIGHT + 20:
            self.kill()


class PowerUpItem(pygame.sprite.Sprite):
    """Подбираемый пауэр-ап на трассе с таймаутом исчезновения."""

    META = {
        "nitro": ("N", CYAN),
        "shield": ("S", LIME),
        "repair": ("R", ORANGE),
    }

    def __init__(self, kind: str, lane_idx: int, badge_font: pygame.font.Font, lifetime: float = 7.0):
        super().__init__()
        self.kind = kind
        self.lifetime = lifetime
        self.age = 0.0
        letter, color = self.META[kind]
        size = 30
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(self.image, (25, 30, 38), (size // 2, size // 2), size // 2)
        pygame.draw.circle(self.image, color, (size // 2, size // 2), size // 2, 3)
        txt = badge_font.render(letter, True, color)
        self.image.blit(txt, txt.get_rect(center=(size // 2, size // 2)))
        self.rect = self.image.get_rect(center=(LANE_CENTERS[lane_idx], -30))

    def update(self, dt: float, road_speed: float) -> None:
        self.age += dt
        self.rect.y += road_speed
        if self.age >= self.lifetime or self.rect.top > HEIGHT + 20:
            self.kill()


class RaceSession:
    """Управляет одним заездом, сложностью, пауэр-апами, дистанцией и очками."""

    def __init__(self, settings: Dict, sound: SoundManager, fonts: Dict[str, pygame.font.Font]):
        self.settings = settings
        self.sound = sound
        self.fonts = fonts
        self.diff_cfg = DIFFICULTY_CONFIG.get(settings["difficulty"], DIFFICULTY_CONFIG["Normal"])

        self.player = Player(settings["car_color"])
        self.traffic_group = pygame.sprite.Group()
        self.hazards_group = pygame.sprite.Group()
        self.coins_group = pygame.sprite.Group()
        self.powerups_group = pygame.sprite.Group()
        self.road_strips: List[RoadStrip] = []

        self.base_road_speed = self.diff_cfg["base_speed"]
        self.enemy_speed_bonus = 0.0
        self.boosts_applied = 0
        self.road_offset = 0.0

        self.coins = 0
        self.passed_cars = 0
        self.distance = 0.0
        self.bonus_score = 0
        self.repair_charges = 0
        self.finished = False
        self.game_over = False

        # Активный пауэр-ап (одновременно активен только один):
        # active_powerup: None | 'nitro' | 'shield'
        self.active_powerup: Optional[str] = None
        self.powerup_timer = 0.0
        self.invuln_timer = 0.0

        # Таймеры спавна
        self._traffic_timer = 0.4
        self._hazard_timer = 0.8
        self._coin_timer = 0.7
        self._powerup_timer = 4.5
        self._strip_timer = 3.2

        # Стартовый безопасный трафик
        self._spawn_traffic(initial=True)

    @property
    def progress_ratio(self) -> float:
        return min(1.0, self.distance / FINISH_DISTANCE)

    @property
    def remaining_distance(self) -> int:
        return max(0, int(FINISH_DISTANCE - self.distance))

    def current_road_speed(self) -> float:
        # Плавный рост сложности по мере прохождения дистанции
        progression_boost = self.progress_ratio * 2.4
        speed = self.base_road_speed + progression_boost + self.enemy_speed_bonus * 0.35
        if self.active_powerup == "nitro":
            speed *= 1.42
        if self.player.slow_timer > 0:
            speed *= 0.68
        return speed

    def current_enemy_speed(self) -> float:
        progression_boost = self.progress_ratio * 2.6
        speed = self.base_road_speed + progression_boost + self.enemy_speed_bonus
        if self.active_powerup == "nitro":
            speed *= 1.15
        return speed

    def total_score(self) -> int:
        mult = self.diff_cfg["score_mult"]
        raw = int(self.distance * 0.5) + self.coins * 15 + self.passed_cars * 10 + self.bonus_score
        if self.finished:
            raw += 250
        return int(raw * mult)

    def _safe_lanes(self, min_y_gap: int = 125) -> List[int]:
        """Возвращает полосы, на которых нет объектов слишком близко к верху экрана."""
        safe = []
        for idx, cx in enumerate(LANE_CENTERS):
            blocked = False
            for spr in list(self.traffic_group) + list(self.hazards_group):
                if abs(spr.rect.centerx - cx) < LANE_WIDTH * 0.6 and spr.rect.top < min_y_gap:
                    blocked = True
                    break
            # Не спавним прямо перед носом игрока, если игрок уже близко
            if abs(self.player.rect.centerx - cx) < LANE_WIDTH * 0.6 and self.player.rect.top < 170:
                blocked = True
            if not blocked:
                safe.append(idx)
        return safe

    def _spawn_traffic(self, initial: bool = False) -> None:
        if initial:
            lanes = [0, 1, 2]
            random.shuffle(lanes)
            car = TrafficCar(lanes[0], y_pos=-90, extra_speed=self.current_enemy_speed() * 0.25)
            self.traffic_group.add(car)
            return

        safe = self._safe_lanes(min_y_gap=130)
        if not safe:
            return
        lane = random.choice(safe)
        extra = random.uniform(0.3, 1.4) + self.progress_ratio * 1.2
        car = TrafficCar(lane, y_pos=-75, extra_speed=extra)
        # Дополнительная проверка безопасной дистанции от игрока
        if abs(car.rect.centerx - self.player.rect.centerx) < 42 and abs(car.rect.centery - self.player.rect.centery) < 150:
            return
        self.traffic_group.add(car)

    def _spawn_hazard_and_safe_path(self) -> None:
        """Создаёт опасность в 1–2 полосах, оставляя хотя бы одну полосу безопасной."""
        safe_lanes = self._safe_lanes(min_y_gap=120)
        if len(safe_lanes) < 2:
            return

        if random.random() < 0.22 + self.progress_ratio * 0.15:
            # Динамический движущийся барьер
            mb = Hazard("moving_barrier", lane_idx=1, y_pos=-40)
            if abs(mb.rect.centery - self.player.rect.centery) > 150:
                self.hazards_group.add(mb)
            return

        max_hazards = 2 if self.progress_ratio > 0.35 else 1
        random.shuffle(safe_lanes)
        chosen_lanes = safe_lanes[:max_hazards]

        for lane in chosen_lanes:
            kind = random.choice(["oil", "pothole", "barrier"])
            hz = Hazard(kind, lane_idx=lane, y_pos=-40)
            if abs(hz.rect.centery - self.player.rect.centery) > 145:
                self.hazards_group.add(hz)

    def _spawn_road_strip(self) -> None:
        safe = self._safe_lanes(min_y_gap=110)
        if not safe:
            return
        lane = random.choice(safe)
        kind = random.choice(["nitro_strip", "speed_bump"])
        self.road_strips.append(RoadStrip(kind, lane, y_pos=-40))

    def _spawn_coin(self) -> None:
        safe = self._safe_lanes(min_y_gap=95)
        if not safe:
            return
        lane = random.choice(safe)
        self.coins_group.add(Coin(lane, self.fonts["coin"]))

    def _spawn_powerup(self) -> None:
        if len(self.powerups_group) > 0:
            return
        safe = self._safe_lanes(min_y_gap=110)
        if not safe:
            return
        lane = random.choice(safe)
        kind = random.choice(["nitro", "shield", "repair"])
        self.powerups_group.add(PowerUpItem(kind, lane, self.fonts["badge"], lifetime=7.0))

    def _activate_powerup(self, kind: str) -> None:
        self.sound.play("powerup")
        self.bonus_score += 50

        if kind == "repair":
            # Мгновенный эффект: очищает опасные препятствия на экране и даёт 1 заряд ремонта
            for hz in list(self.hazards_group):
                if hz.kind in ("barrier", "moving_barrier", "pothole"):
                    hz.kill()
            self.repair_charges += 1
            return

        # Только один активный пауэр-ап с таймером одновременно
        self.active_powerup = kind
        if kind == "nitro":
            self.powerup_timer = 4.0
        elif kind == "shield":
            self.powerup_timer = 8.0

    def _handle_impact(self, source_sprite: Optional[pygame.sprite.Sprite] = None) -> None:
        if self.invuln_timer > 0:
            return

        if self.active_powerup == "shield":
            self.sound.play("shield")
            self.active_powerup = None
            self.powerup_timer = 0.0
            self.invuln_timer = 1.0
            self.bonus_score += 35
            if source_sprite is not None:
                source_sprite.kill()
            return

        if self.repair_charges > 0:
            self.sound.play("shield")
            self.repair_charges -= 1
            self.invuln_timer = 1.1
            self.bonus_score += 25
            if source_sprite is not None:
                source_sprite.kill()
            return

        self.sound.play("crash")
        self.game_over = True

    def update(self, dt: float) -> None:
        if self.game_over or self.finished:
            return

        if self.invuln_timer > 0:
            self.invuln_timer = max(0.0, self.invuln_timer - dt)

        if self.active_powerup is not None:
            self.powerup_timer -= dt
            if self.powerup_timer <= 0:
                self.active_powerup = None
                self.powerup_timer = 0.0

        road_speed = self.current_road_speed()
        enemy_speed = self.current_enemy_speed()

        # Дистанция (примерно 12 метров за секунду при базовой скорости)
        self.distance += road_speed * dt * 2.4
        if self.distance >= FINISH_DISTANCE:
            self.distance = float(FINISH_DISTANCE)
            self.finished = True
            self.sound.play("powerup")
            return

        # Сложность: интервалы спавна уменьшаются с прогрессом
        scale = 1.0 - self.progress_ratio * 0.42
        traffic_interval = max(0.38, (self.diff_cfg["traffic_spawn_ms"] / 1000.0) * scale)
        hazard_interval = max(0.52, (self.diff_cfg["hazard_spawn_ms"] / 1000.0) * scale)

        self._traffic_timer += dt
        if self._traffic_timer >= traffic_interval:
            self._traffic_timer = 0.0
            self._spawn_traffic()

        self._hazard_timer += dt
        if self._hazard_timer >= hazard_interval:
            self._hazard_timer = 0.0
            self._spawn_hazard_and_safe_path()

        self._coin_timer += dt
        if self._coin_timer >= 0.85:
            self._coin_timer = 0.0
            if random.random() < 0.75:
                self._spawn_coin()

        self._powerup_timer += dt
        if self._powerup_timer >= 5.5:
            self._powerup_timer = 0.0
            if random.random() < 0.7:
                self._spawn_powerup()

        self._strip_timer += dt
        if self._strip_timer >= 3.6:
            self._strip_timer = 0.0
            if random.random() < 0.65:
                self._spawn_road_strip()

        # Движение дороги и сущностей
        self.road_offset = (self.road_offset + road_speed) % 60
        speed_mult = 1.25 if self.active_powerup == "nitro" else 1.0
        self.player.update(dt, speed_mult=speed_mult)

        for car in list(self.traffic_group):
            if car.update(enemy_speed):
                self.passed_cars += 1

        self.hazards_group.update(road_speed)
        self.coins_group.update(road_speed)
        self.powerups_group.update(dt, road_speed)

        remaining_strips = []
        for strip in self.road_strips:
            if not strip.update(road_speed):
                if not strip.triggered and self.player.rect.colliderect(strip.rect):
                    strip.triggered = True
                    if strip.kind == "nitro_strip":
                        self._activate_powerup("nitro")
                    elif strip.kind == "speed_bump":
                        self.player.slow_timer = max(self.player.slow_timer, 1.0)
                        self.bonus_score -= 10
                remaining_strips.append(strip)
        self.road_strips = remaining_strips

        # Сбор монет (сохраняем буст скорости врагов каждые N_COINS_FOR_BOOST монет)
        for coin in pygame.sprite.spritecollide(self.player, self.coins_group, True):
            self.coins += coin.value
            self.sound.play("coin")

        while self.coins // N_COINS_FOR_BOOST > self.boosts_applied:
            self.boosts_applied += 1
            self.enemy_speed_bonus += ENEMY_BOOST

        # Подбор пауэр-апов
        for pu in pygame.sprite.spritecollide(self.player, self.powerups_group, True):
            self._activate_powerup(pu.kind)

        # Столкновения с опасностями
        for hz in pygame.sprite.spritecollide(self.player, self.hazards_group, False):
            if hz.kind == "oil":
                self.player.slow_timer = max(self.player.slow_timer, 1.4)
            else:
                self._handle_impact(hz)
                if self.game_over:
                    return

        # Столкновения с трафиком
        for car in pygame.sprite.spritecollide(self.player, self.traffic_group, False):
            self._handle_impact(car)
            if self.game_over:
                return

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(GREEN)
        pygame.draw.rect(surface, GRAY, (ROAD_LEFT, 0, ROAD_WIDTH, HEIGHT))
        pygame.draw.rect(surface, WHITE, (ROAD_LEFT, 0, 4, HEIGHT))
        pygame.draw.rect(surface, WHITE, (ROAD_RIGHT - 4, 0, 4, HEIGHT))

        # Разметка 3 полос
        for lane_border in [ROAD_LEFT + LANE_WIDTH, ROAD_LEFT + LANE_WIDTH * 2]:
            for y in range(-60, HEIGHT, 60):
                pygame.draw.rect(surface, (215, 215, 215), (lane_border - 2, y + int(self.road_offset), 4, 28))

        for strip in self.road_strips:
            strip.draw(surface)

        self.hazards_group.draw(surface)
        self.coins_group.draw(surface)
        self.powerups_group.draw(surface)
        self.traffic_group.draw(surface)

        # Отрисовка игрока + визуальный щит/мигание
        if not (self.invuln_timer > 0 and int(self.invuln_timer * 14) % 2 == 0):
            surface.blit(self.player.image, self.player.rect)

        if self.active_powerup == "shield":
            pygame.draw.ellipse(surface, LIME, self.player.rect.inflate(14, 12), 3)
        elif self.active_powerup == "nitro":
            flame = pygame.Rect(self.player.rect.centerx - 8, self.player.rect.bottom, 16, 12)
            pygame.draw.polygon(surface, CYAN, [
                (flame.left, flame.top),
                (flame.right, flame.top),
                (flame.centerx, flame.bottom + 4),
            ])

        # Верхний HUD
        hud_bg = pygame.Surface((WIDTH, 74), pygame.SRCALPHA)
        hud_bg.fill((15, 18, 24, 185))
        surface.blit(hud_bg, (0, 0))

        f_hud = self.fonts["hud"]
        surface.blit(f_hud.render(f"Score: {self.total_score()}", True, YELLOW), (10, 8))
        surface.blit(f_hud.render(f"Dist: {int(self.distance)}m / Left: {self.remaining_distance}m", True, WHITE), (10, 30))
        surface.blit(f_hud.render(f"Spd: {self.current_enemy_speed():.1f}", True, (200, 210, 225)), (10, 52))

        coin_txt = f_hud.render(f"Coins: {self.coins}", True, (255, 200, 0))
        surface.blit(coin_txt, (WIDTH - coin_txt.get_width() - 10, 8))

        rep_txt = f_hud.render(f"Repairs: {self.repair_charges}", True, ORANGE)
        surface.blit(rep_txt, (WIDTH - rep_txt.get_width() - 10, 30))

        if self.active_powerup:
            pu_color = CYAN if self.active_powerup == "nitro" else LIME
            pu_txt = f_hud.render(f"{self.active_powerup.upper()}: {self.powerup_timer:.1f}s", True, pu_color)
            surface.blit(pu_txt, (WIDTH - pu_txt.get_width() - 10, 52))
        elif self.player.slow_timer > 0:
            slow_txt = f_hud.render(f"SLOW: {self.player.slow_timer:.1f}s", True, RED)
            surface.blit(slow_txt, (WIDTH - slow_txt.get_width() - 10, 52))

        # Шкала прогресса дистанции справа у обочины
        bar_x, bar_y, bar_w, bar_h = WIDTH - 14, 90, 6, HEIGHT - 115
        pygame.draw.rect(surface, DARK_GRAY, (bar_x, bar_y, bar_w, bar_h), border_radius=3)
        fill_h = int(bar_h * self.progress_ratio)
        if fill_h > 0:
            pygame.draw.rect(
                surface,
                LIME,
                (bar_x, bar_y + (bar_h - fill_h), bar_w, fill_h),
                border_radius=3,
            )