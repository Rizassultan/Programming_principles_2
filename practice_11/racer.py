import random
import sys
import pygame

pygame.init()

WIDTH, HEIGHT, FPS = 400, 600, 60
ROAD_LEFT, ROAD_RIGHT = 40, 360
N_COINS_FOR_BOOST = 10
ENEMY_BOOST = 1.5

WHITE, BLACK = (255, 255, 255), (0, 0, 0)
GRAY, GREEN = (60, 60, 60), (34, 139, 34)
RED, BLUE, YELLOW = (200, 30, 30), (30, 90, 220), (255, 240, 120)

COIN_TYPES = [
    (1, (205, 127, 50), 0.60),
    (2, (192, 192, 192), 0.30),
    (5, (255, 200, 0), 0.10),
]

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Racer - Practice 11")
clock = pygame.time.Clock()
font_small = pygame.font.SysFont("Verdana", 18)
font_big = pygame.font.SysFont("Verdana", 50)
coin_font = pygame.font.SysFont("Verdana", 12, bold=True)


class Player(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.image = pygame.Surface((40, 70), pygame.SRCALPHA)
        pygame.draw.rect(self.image, BLUE, (0, 0, 40, 70), border_radius=8)
        pygame.draw.rect(self.image, YELLOW, (6, 10, 28, 14))
        self.rect = self.image.get_rect(center=(WIDTH // 2, HEIGHT - 60))

    def update(self):
        keys = pygame.key.get_pressed()
        if (keys[pygame.K_LEFT] or keys[pygame.K_a]) and self.rect.left > ROAD_LEFT:
            self.rect.x -= 6
        if (keys[pygame.K_RIGHT] or keys[pygame.K_d]) and self.rect.right < ROAD_RIGHT:
            self.rect.x += 6


class Enemy(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.image = pygame.Surface((40, 70), pygame.SRCALPHA)
        pygame.draw.rect(self.image, RED, (0, 0, 40, 70), border_radius=8)
        pygame.draw.rect(self.image, YELLOW, (6, 46, 28, 14))
        self.rect = self.image.get_rect()
        self.reset()

    def reset(self):
        self.rect.centerx = random.randint(ROAD_LEFT + 20, ROAD_RIGHT - 20)
        self.rect.bottom = random.randint(-200, 0)

    def update(self, speed):
        self.rect.y += speed
        if self.rect.top > HEIGHT:
            self.reset()
            return True
        return False


class Coin(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.value, color, _ = random.choices(
            COIN_TYPES, weights=[t[2] for t in COIN_TYPES])[0]
        size = 20 + self.value * 2
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(self.image, color, (size // 2, size // 2), size // 2)
        pygame.draw.circle(self.image, BLACK, (size // 2, size // 2), size // 2, 2)
        label = coin_font.render(str(self.value), True, BLACK)
        self.image.blit(label, label.get_rect(center=(size // 2, size // 2)))
        self.rect = self.image.get_rect(
            center=(random.randint(ROAD_LEFT + 20, ROAD_RIGHT - 20), -30))

    def update(self, speed):
        self.rect.y += speed
        if self.rect.top > HEIGHT:
            self.kill()


def draw_road(offset):
    screen.fill(GREEN)
    pygame.draw.rect(screen, GRAY, (ROAD_LEFT, 0, ROAD_RIGHT - ROAD_LEFT, HEIGHT))
    pygame.draw.rect(screen, WHITE, (ROAD_LEFT, 0, 4, HEIGHT))
    pygame.draw.rect(screen, WHITE, (ROAD_RIGHT - 4, 0, 4, HEIGHT))
    for y in range(-60, HEIGHT, 60):
        pygame.draw.rect(screen, WHITE, (WIDTH // 2 - 3, y + offset, 6, 30))


def game_over(score, coins):
    screen.fill(RED)
    screen.blit(font_big.render("Game Over", True, BLACK), (45, 220))
    screen.blit(font_small.render(f"Score: {score}   Coins: {coins}", True, WHITE), (95, 300))
    pygame.display.update()
    pygame.time.wait(2500)
    pygame.quit()
    sys.exit()


def main():
    player, enemy = Player(), Enemy()
    coins_group = pygame.sprite.Group()
    SPAWN_COIN = pygame.USEREVENT + 1
    pygame.time.set_timer(SPAWN_COIN, 1000)

    road_speed = 5
    enemy_speed = 5
    score, coins, boosts, road_offset = 0, 0, 0, 0

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                    event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                pygame.quit()
                sys.exit()
            if event.type == SPAWN_COIN and random.random() < 0.7:
                coins_group.add(Coin())

        road_offset = (road_offset + road_speed) % 60
        player.update()
        if enemy.update(enemy_speed):
            score += 1
        coins_group.update(road_speed)

        if pygame.sprite.collide_rect(player, enemy):
            game_over(score, coins)
        for coin in pygame.sprite.spritecollide(player, coins_group, True):
            coins += coin.value

        while coins // N_COINS_FOR_BOOST > boosts:
            boosts += 1
            enemy_speed += ENEMY_BOOST

        draw_road(road_offset)
        coins_group.draw(screen)
        screen.blit(enemy.image, enemy.rect)
        screen.blit(player.image, player.rect)
        screen.blit(font_small.render(f"Score: {score}", True, WHITE), (10, 10))
        screen.blit(font_small.render(f"Enemy speed: {enemy_speed:.1f}", True, WHITE), (10, 35))
        txt = font_small.render(f"Coins: {coins}", True, (255, 200, 0))
        screen.blit(txt, (WIDTH - txt.get_width() - 10, 10))
        pygame.display.update()
        clock.tick(FPS)


if __name__ == "__main__":
    main()