import math
import sys
import pygame

pygame.init()

WIDTH, HEIGHT, TOOLBAR_H = 900, 650, 70
BG = (255, 255, 255)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Paint - Practice 11")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Verdana", 12)

canvas = pygame.Surface((WIDTH, HEIGHT - TOOLBAR_H))
canvas.fill(BG)

COLORS = [(0, 0, 0), (128, 128, 128), (255, 255, 255), (220, 20, 20),
          (255, 140, 0), (255, 220, 0), (40, 180, 40), (0, 190, 190),
          (30, 80, 220), (140, 40, 200), (255, 105, 180), (139, 90, 43)]
TOOLS = ["Pen", "Rect", "Circle", "Eraser", "Square", "R.Triangle", "Eq.Triangle", "Rhombus"]

tool_buttons = {t: pygame.Rect(10 + (i % 4) * 82, 6 + (i // 4) * 32, 78, 28)
                for i, t in enumerate(TOOLS)}
swatches = [(c, pygame.Rect(350 + (i % 6) * 36, 6 + (i // 6) * 32, 30, 28))
            for i, c in enumerate(COLORS)]

tool, color, size = "Pen", (0, 0, 0), 4
drawing = False
start = last = (0, 0)
snapshot = None


def to_canvas(pos):
    return pos[0], pos[1] - TOOLBAR_H


def sign(v):
    return -1 if v < 0 else 1


def draw_shape(surface, name, p1, p2):
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    if name == "Rect":
        rect = pygame.Rect(min(x1, x2), min(y1, y2), abs(dx), abs(dy))
        pygame.draw.rect(surface, color, rect, size)

    elif name == "Circle":
        r = int(math.hypot(dx, dy))
        if r > 0:
            pygame.draw.circle(surface, color, p1, r, min(size, r))

    elif name == "Square":
        side = max(abs(dx), abs(dy))
        rect = pygame.Rect(0, 0, side, side)
        rect.x = x1 if dx >= 0 else x1 - side
        rect.y = y1 if dy >= 0 else y1 - side
        pygame.draw.rect(surface, color, rect, size)

    elif name == "R.Triangle":
        points = [(x1, y1), (x1, y2), (x2, y2)]
        pygame.draw.polygon(surface, color, points, size)

    elif name == "Eq.Triangle":
        base = abs(dx)
        h = base * math.sqrt(3) / 2
        apex = ((x1 + x2) / 2, y1 + (h if dy > 0 else -h))
        pygame.draw.polygon(surface, color, [(x1, y1), (x2, y1), apex], size)

    elif name == "Rhombus":
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        points = [(cx, y1), (x2, cy), (cx, y2), (x1, cy)]
        pygame.draw.polygon(surface, color, points, size)


def stamp_line(surface, col, p1, p2, radius):
    dist = max(1, int(math.hypot(p2[0] - p1[0], p2[1] - p1[1])))
    for i in range(dist + 1):
        t = i / dist
        pos = (int(p1[0] + (p2[0] - p1[0]) * t), int(p1[1] + (p2[1] - p1[1]) * t))
        pygame.draw.circle(surface, col, pos, radius)


def draw_toolbar():
    pygame.draw.rect(screen, (225, 225, 225), (0, 0, WIDTH, TOOLBAR_H))
    for name, rect in tool_buttons.items():
        pygame.draw.rect(screen, (150, 200, 255) if name == tool else (245, 245, 245),
                         rect, border_radius=5)
        pygame.draw.rect(screen, (80, 80, 80), rect, 1, border_radius=5)
        label = font.render(name, True, (0, 0, 0))
        screen.blit(label, label.get_rect(center=rect.center))
    for c, rect in swatches:
        pygame.draw.rect(screen, c, rect)
        selected = (c == color)
        pygame.draw.rect(screen, (255, 0, 0) if selected else (0, 0, 0), rect,
                         3 if selected else 1)
    pygame.draw.rect(screen, color, (590, 8, 40, 40))
    pygame.draw.rect(screen, (0, 0, 0), (590, 8, 40, 40), 1)
    screen.blit(font.render(f"Size: {size}", True, (0, 0, 0)), (650, 10))
    screen.blit(font.render("C: clear", True, (0, 0, 0)), (650, 28))
    screen.blit(font.render("Keys 1-8: tools   +/-: size", True, (60, 60, 60)), (10, 52))


while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        elif event.type == pygame.KEYDOWN:
            if pygame.K_1 <= event.key <= pygame.K_8:
                tool = TOOLS[event.key - pygame.K_1]
            elif event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                size = min(60, size + 1)
            elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                size = max(1, size - 1)
            elif event.key == pygame.K_c:
                canvas.fill(BG)

        elif event.type == pygame.MOUSEWHEEL:
            size = max(1, min(60, size + event.y))

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if event.pos[1] < TOOLBAR_H:
                for name, rect in tool_buttons.items():
                    if rect.collidepoint(event.pos):
                        tool = name
                for c, rect in swatches:
                    if rect.collidepoint(event.pos):
                        color = c
            else:
                drawing = True
                start = last = to_canvas(event.pos)
                snapshot = canvas.copy()
                if tool == "Pen":
                    pygame.draw.circle(canvas, color, start, size)
                elif tool == "Eraser":
                    pygame.draw.circle(canvas, BG, start, size)

        elif event.type == pygame.MOUSEMOTION and drawing:
            pos = to_canvas(event.pos)
            if tool == "Pen":
                stamp_line(canvas, color, last, pos, size)
            elif tool == "Eraser":
                stamp_line(canvas, BG, last, pos, size)
            else:
                canvas.blit(snapshot, (0, 0))
                draw_shape(canvas, tool, start, pos)
            last = pos

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            drawing = False

    screen.blit(canvas, (0, TOOLBAR_H))
    draw_toolbar()
    pygame.display.update()
    clock.tick(120)