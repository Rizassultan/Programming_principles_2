import random
import sys
import pygame

pygame.init()

CELL, COLS, ROWS, HUD_H = 20, 30, 24, 40
WIDTH, HEIGHT = COLS * CELL, ROWS * CELL + HUD_H
FOODS_PER_LEVEL, BASE_FPS, FPS_STEP = 4, 6, 2

BLACK, WHITE = (0, 0, 0), (255, 255, 255)
GREEN, DARK_GREEN = (50, 205, 50), (0, 130, 0)
GRAY, BROWN, RED = (40, 40, 40), (120, 80, 40), (220, 30, 30)

FOOD_TYPES = {
    1: ((220, 30, 30), 9000, 0.55),
    2: ((255, 165, 0), 6000, 0.30),
    3: ((170, 60, 230), 4000, 0.15),
}

LEVEL_WALLS = {
    2: [(10, y) for y in range(4, 10)],
    3: [(x, 16) for x in range(15, 24)],
    4: [(22, y) for y in range(3, 9)],
}

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Snake - Practice 11")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Verdana", 20)
small_font = pygame.font.SysFont("Verdana", 12, bold=True)
big_font = pygame.font.SysFont("Verdana", 44)


class Food:
    def __init__(self, walls, snake):
        self.weight = random.choices(list(FOOD_TYPES),
                                     weights=[v[2] for v in FOOD_TYPES.values()])[0]
        self.color, self.lifetime, _ = FOOD_TYPES[self.weight]
        self.born = pygame.time.get_ticks()
        free = [(x, y) for x in range(COLS) for y in range(ROWS)
                if (x, y) not in walls and (x, y) not in snake]
        self.pos = random.choice(free)

    def time_left(self):
        return self.lifetime - (pygame.time.get_ticks() - self.born)

    def expired(self):
        return self.time_left() <= 0

    def draw(self):
        x, y = self.pos
        rect = pygame.Rect(x * CELL, y * CELL + HUD_H, CELL, CELL)
        pygame.draw.rect(screen, self.color, rect, border_radius=6)
        label = small_font.render(str(self.weight), True, WHITE)
        screen.blit(label, label.get_rect(center=rect.center))
        frac = max(0, self.time_left() / self.lifetime)
        pygame.draw.rect(screen, WHITE, (rect.x, rect.bottom - 3, int(CELL * frac), 3))


def border_walls():
    walls = set()
    for x in range(COLS):
        walls |= {(x, 0), (x, ROWS - 1)}
    for y in range(ROWS):
        walls |= {(0, y), (COLS - 1, y)}
    return walls


def draw_cell(pos, color):
    pygame.draw.rect(screen, color, (pos[0] * CELL, pos[1] * CELL + HUD_H, CELL, CELL))


def game_over(score, level):
    screen.fill(BLACK)
    screen.blit(big_font.render("Game Over", True, RED), (WIDTH // 2 - 120, HEIGHT // 2 - 50))
    msg = font.render(f"Score: {score}   Level: {level}", True, WHITE)
    screen.blit(msg, (WIDTH // 2 - msg.get_width() // 2, HEIGHT // 2 + 10))
    pygame.display.update()
    pygame.time.wait(2500)
    pygame.quit()
    sys.exit()


def main():
    walls = border_walls()
    snake = [(5, ROWS // 2), (4, ROWS // 2), (3, ROWS // 2)]
    direction = next_dir = (1, 0)
    food = Food(walls, snake)
    score, level, foods_eaten, grow = 0, 1, 0, 0

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                    event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                keys = {pygame.K_UP: (0, -1), pygame.K_w: (0, -1),
                        pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1),
                        pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0),
                        pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0)}
                if event.key in keys:
                    d = keys[event.key]
                    if (d[0] + direction[0], d[1] + direction[1]) != (0, 0):
                        next_dir = d

        direction = next_dir
        head = (snake[0][0] + direction[0], snake[0][1] + direction[1])
        if head in walls or head in snake:
            game_over(score, level)
        snake.insert(0, head)

        if head == food.pos:
            score += 10 * food.weight
            grow += food.weight
            foods_eaten += 1
            if foods_eaten % FOODS_PER_LEVEL == 0:
                level += 1
                for cell in LEVEL_WALLS.get(level, []):
                    if cell not in snake:
                        walls.add(cell)
            food = Food(walls, snake)

        if grow > 0:
            grow -= 1
        else:
            snake.pop()

        if food.expired() or food.pos in walls:
            food = Food(walls, snake)

        screen.fill(GRAY)
        for w in walls:
            draw_cell(w, BROWN)
        food.draw()
        for i, seg in enumerate(snake):
            draw_cell(seg, DARK_GREEN if i == 0 else GREEN)
        pygame.draw.rect(screen, BLACK, (0, 0, WIDTH, HUD_H))
        screen.blit(font.render(f"Score: {score}", True, WHITE), (15, 8))
        lvl = font.render(f"Level: {level}", True, WHITE)
        screen.blit(lvl, (WIDTH - lvl.get_width() - 15, 8))
        pygame.display.update()
        clock.tick(BASE_FPS + (level - 1) * FPS_STEP)


if __name__ == "__main__":
    main()