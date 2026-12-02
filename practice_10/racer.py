import random
import sys
import pygame

pygame.init()


WIDTH, HEIGHT = 400, 600
FPS = 60
ROAD_LEFT, ROAD_RIGHT = 40, 360          # the road occupies x in [40, 360]

WHITE, BLACK = (255, 255, 255), (0, 0, 0)
GRAY, GREEN = (60, 60, 60), (34, 139, 34)
RED, BLUE = (200, 30, 30), (30, 90, 220)
GOLD, YELLOW = (255, 200, 0), (255, 240, 120)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Racer")
clock = pygame.time.Clock()
font_small = pygame.font.SysFont("Verdana", 20)
font_big = pygame.font.SysFont("Verdana", 50)



class Player(pygame.sprite.Sprite):
    """The blue car controlled by the keyboard."""

    def __init__(self):
        super().__init__()
        self.image = pygame.Surface((40, 70), pygame.SRCALPHA)
        pygame.draw.rect(self.image, BLUE, (0, 0, 40, 70), border_radius=8)
        pygame.draw.rect(self.image, YELLOW, (6, 10, 28, 14))   # windshield
        self.rect = self.image.get_rect(center=(WIDTH // 2, HEIGHT - 60))
        self.speed = 6

    def update(self):
        keys = pygame.key.get_pressed()
        if (keys[pygame.K_LEFT] or keys[pygame.K_a]) and self.rect.left > ROAD_LEFT:
            self.rect.x -= self.speed
        if (keys[pygame.K_RIGHT] or keys[pygame.K_d]) and self.rect.right < ROAD_RIGHT:
            self.rect.x += self.speed


class Enemy(pygame.sprite.Sprite):
    """A red car that drives down the screen. Respawns on top when passed."""

    def __init__(self):
        super().__init__()
        self.image = pygame.Surface((40, 70), pygame.SRCALPHA)
        pygame.draw.rect(self.image, RED, (0, 0, 40, 70), border_radius=8)
        pygame.draw.rect(self.image, YELLOW, (6, 46, 28, 14))
        self.rect = self.image.get_rect()
        self.reset()

    def reset(self):
        """Put the enemy at a random lane position above the screen."""
        self.rect.centerx = random.randint(ROAD_LEFT + 20, ROAD_RIGHT - 20)
        self.rect.bottom = random.randint(-200, 0)

    def update(self, speed):
        """Move down; return True if the enemy left the screen (player scores)."""
        self.rect.y += speed
        if self.rect.top > HEIGHT:
            self.reset()
            return True
        return False


class Coin(pygame.sprite.Sprite):
    """A coin that appears at a random place on the road and scrolls down."""

    def __init__(self):
        super().__init__()
        self.image = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.circle(self.image, GOLD, (12, 12), 12)
        pygame.draw.circle(self.image, YELLOW, (12, 12), 7, 2)
        self.rect = self.image.get_rect(
            center=(random.randint(ROAD_LEFT + 15, ROAD_RIGHT - 15), -20))

    def update(self, speed):
        self.rect.y += speed
        if self.rect.top > HEIGHT:      # missed coin: remove it
            self.kill()


# -------------------------------------------------------------- helper code
def draw_road(offset):
    """Draw grass, asphalt and scrolling dashed center line."""
    screen.fill(GREEN)
    pygame.draw.rect(screen, GRAY, (ROAD_LEFT, 0, ROAD_RIGHT - ROAD_LEFT, HEIGHT))
    pygame.draw.rect(screen, WHITE, (ROAD_LEFT, 0, 4, HEIGHT))          # edges
    pygame.draw.rect(screen, WHITE, (ROAD_RIGHT - 4, 0, 4, HEIGHT))
    for y in range(-60, HEIGHT, 60):                                    # dashes
        pygame.draw.rect(screen, WHITE, (WIDTH // 2 - 3, y + offset, 6, 30))


def game_over(score, coins):
    """Show the Game Over screen, then quit."""
    screen.fill(RED)
    screen.blit(font_big.render("Game Over", True, BLACK), (45, 220))
    screen.blit(font_small.render(f"Score: {score}   Coins: {coins}", True, WHITE), (95, 300))
    pygame.display.update()
    pygame.time.wait(2500)
    pygame.quit()
    sys.exit()


# ---------------------------------------------------------------- main loop
def main():
    player = Player()
    enemy = Enemy()
    coins_group = pygame.sprite.Group()

    SPAWN_COIN = pygame.USEREVENT + 1            # custom timer event for coins
    pygame.time.set_timer(SPAWN_COIN, 1200)      # try to spawn a coin ~every 1.2 s

    speed, score, coins, road_offset = 5, 0, 0, 0

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                    event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                pygame.quit()
                sys.exit()
            if event.type == SPAWN_COIN and random.random() < 0.7:
                coins_group.add(Coin())          # appear randomly (70% chance)

        # --- update world
        road_offset = (road_offset + speed) % 60
        player.update()
        if enemy.update(speed):
            score += 1
            speed += 0.3                         # game gets harder over time
        coins_group.update(speed)

        # --- collisions
        if pygame.sprite.collide_rect(player, enemy):
            game_over(score, coins)
        coins += len(pygame.sprite.spritecollide(player, coins_group, True))

        # --- drawing
        draw_road(road_offset)
        coins_group.draw(screen)
        screen.blit(enemy.image, enemy.rect)
        screen.blit(player.image, player.rect)
        screen.blit(font_small.render(f"Score: {score}", True, WHITE), (10, 10))
        coin_txt = font_small.render(f"Coins: {coins}", True, GOLD)
        screen.blit(coin_txt, (WIDTH - coin_txt.get_width() - 10, 10))   # top right

        pygame.display.update()
        clock.tick(FPS)


if __name__ == "__main__":
    main()