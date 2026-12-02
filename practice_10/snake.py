import random
import sys
import pygame

pygame.init()


CELL = 20                                  
COLS, ROWS = 30, 24                        
HUD_H = 40                                 
WIDTH, HEIGHT = COLS * CELL, ROWS * CELL + HUD_H
FOODS_PER_LEVEL = 4                        # foods needed to reach the next level
BASE_FPS = 6                               # speed at level 1
FPS_STEP = 2                               # extra speed per level

BLACK, WHITE = (0, 0, 0), (255, 255, 255)
GREEN, DARK_GREEN = (50, 205, 50), (0, 130, 0)
RED, GRAY, BROWN = (220, 30, 30), (40, 40, 40), (120, 80, 40)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Snake")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Verdana", 20)
big_font = pygame.font.SysFont("Verdana", 44)

# Extra walls that are added when a level is reached: {level: [(x, y), ...]}
LEVEL_WALLS = {
    2: [(10, y) for y in range(4, 10)],            # vertical bar
    3: [(x, 16) for x in range(15, 24)],           # horizontal bar
    4: [(22, y) for y in range(3, 9)],
}


def border_walls():
    """Return the set of cells forming the frame around the playing area."""
    walls = set()
    for x in range(COLS):
        walls.add((x, 0))
        walls.add((x, ROWS - 1))
    for y in range(ROWS):
        walls.add((0, y))
        walls.add((COLS - 1, y))
    return walls


def random_food(walls, snake):
    """Pick a random free cell: not a wall and not occupied by the snake."""
    free = [(x, y) for x in range(COLS) for y in range(ROWS)
            if (x, y) not in walls and (x, y) not in snake]
    return random.choice(free)


def draw_cell(pos, color):
    """Fill one grid cell (offset downward by the HUD bar)."""
    x, y = pos
    pygame.draw.rect(screen, color, (x * CELL, y * CELL + HUD_H, CELL, CELL))


def game_over(score, level):
    """Display the final result and exit."""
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
    snake = [(5, ROWS // 2), (4, ROWS // 2), (3, ROWS // 2)]   # head is index 0
    direction = (1, 0)
    next_dir = direction                  # buffered input, applied once per tick
    food = random_food(walls, snake)
    score, level, foods_eaten = 0, 1, 0

    while True:
        # ---- input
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
                    # forbid reversing straight into the own body
                    if (d[0] + direction[0], d[1] + direction[1]) != (0, 0):
                        next_dir = d

        # ---- move
        direction = next_dir
        head = (snake[0][0] + direction[0], snake[0][1] + direction[1])

        # ---- collisions: walls (including the border) and own body
        if head in walls or head in snake:
            game_over(score, level)

        snake.insert(0, head)
        if head == food:
            score += 10
            foods_eaten += 1
            if foods_eaten % FOODS_PER_LEVEL == 0:         # level up!
                level += 1
                # add this level's walls, but never on top of the snake
                for cell in LEVEL_WALLS.get(level, []):
                    if cell not in snake:
                        walls.add(cell)
            food = random_food(walls, snake)
        else:
            snake.pop()                                    # no food: tail follows

        # ---- draw
        screen.fill(GRAY)
        for w in walls:
            draw_cell(w, BROWN)
        draw_cell(food, RED)
        for i, seg in enumerate(snake):
            draw_cell(seg, DARK_GREEN if i == 0 else GREEN)
        pygame.draw.rect(screen, BLACK, (0, 0, WIDTH, HUD_H))
        screen.blit(font.render(f"Score: {score}", True, WHITE), (15, 8))
        lvl = font.render(f"Level: {level}", True, WHITE)
        screen.blit(lvl, (WIDTH - lvl.get_width() - 15, 8))

        pygame.display.update()
        clock.tick(BASE_FPS + (level - 1) * FPS_STEP)      # faster each level


if __name__ == "__main__":
    main()