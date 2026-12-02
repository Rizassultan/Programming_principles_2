"""
Paint - extended from the nerdparadise pygame tutorial (part 6).
Tools: Pen, Rectangle, Circle, Eraser; color palette; brush size.

Mouse: click toolbar buttons / color swatches, drag on the canvas to draw.
Keys:  1=Pen 2=Rect 3=Circle 4=Eraser, +/- or mouse wheel = size, C = clear.
"""
import math
import sys
import pygame

pygame.init()

WIDTH, HEIGHT = 900, 650
TOOLBAR_H = 70
BG = (255, 255, 255)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Paint")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Verdana", 14)

# The drawing lives on its own surface so the toolbar never gets painted over
canvas = pygame.Surface((WIDTH, HEIGHT - TOOLBAR_H))
canvas.fill(BG)

COLORS = [(0, 0, 0), (128, 128, 128), (255, 255, 255), (220, 20, 20),
          (255, 140, 0), (255, 220, 0), (40, 180, 40), (0, 190, 190),
          (30, 80, 220), (140, 40, 200), (255, 105, 180), (139, 90, 43)]
TOOLS = ["Pen", "Rect", "Circle", "Eraser"]

# --- toolbar layout: tool buttons on the left, color swatches on the right
tool_buttons = {t: pygame.Rect(10 + i * 80, 10, 74, 28) for i, t in enumerate(TOOLS)}
swatches = [(c, pygame.Rect(350 + (i % 6) * 36, 6 + (i // 6) * 32, 30, 28))
            for i, c in enumerate(COLORS)]

tool, color, size = "Pen", (0, 0, 0), 5
drawing = False
start = last = (0, 0)
snapshot = None            # copy of the canvas used for rectangle/circle preview


def to_canvas(pos):
    """Convert window coordinates to canvas coordinates."""
    return pos[0], pos[1] - TOOLBAR_H


def draw_shape(surface, tool_name, p1, p2):
    """Draw the rectangle or circle defined by a drag from p1 to p2."""
    if tool_name == "Rect":
        rect = pygame.Rect(min(p1[0], p2[0]), min(p1[1], p2[1]),
                           abs(p2[0] - p1[0]), abs(p2[1] - p1[1]))
        pygame.draw.rect(surface, color, rect, size)
    elif tool_name == "Circle":
        radius = int(math.hypot(p2[0] - p1[0], p2[1] - p1[1]))   # center = start
        if radius > 0:
            pygame.draw.circle(surface, color, p1, radius, min(size, radius))


def draw_line_of_dots(surface, col, p1, p2, radius):
    """Stamp circles between two points so fast mouse moves leave no gaps."""
    dist = max(1, int(math.hypot(p2[0] - p1[0], p2[1] - p1[1])))
    for i in range(dist + 1):
        t = i / dist
        pos = (int(p1[0] + (p2[0] - p1[0]) * t), int(p1[1] + (p2[1] - p1[1]) * t))
        pygame.draw.circle(surface, col, pos, radius)


def draw_toolbar():
    """Render buttons, color swatches, current color and brush size."""
    pygame.draw.rect(screen, (225, 225, 225), (0, 0, WIDTH, TOOLBAR_H))
    for name, rect in tool_buttons.items():
        pygame.draw.rect(screen, (150, 200, 255) if name == tool else (245, 245, 245),
                         rect, border_radius=5)
        pygame.draw.rect(screen, (80, 80, 80), rect, 1, border_radius=5)
        label = font.render(name, True, (0, 0, 0))
        screen.blit(label, label.get_rect(center=rect.center))
    for c, rect in swatches:
        pygame.draw.rect(screen, c, rect)
        pygame.draw.rect(screen, (0, 0, 0) if c != color else (255, 0, 0), rect,
                         1 if c != color else 3)
    # current color preview + size info
    pygame.draw.rect(screen, color, (590 + 40, 10, 40, 40))
    pygame.draw.rect(screen, (0, 0, 0), (630, 10, 40, 40), 1)
    screen.blit(font.render(f"Size: {size}", True, (0, 0, 0)), (690, 10))
    screen.blit(font.render("C: clear", True, (0, 0, 0)), (690, 32))
    screen.blit(font.render("1-4 tools, +/- size", True, (60, 60, 60)), (10, 46))


while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        # ---- keyboard shortcuts
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                tool = TOOLS[event.key - pygame.K_1]
            elif event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                size = min(60, size + 1)
            elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                size = max(1, size - 1)
            elif event.key == pygame.K_c:
                canvas.fill(BG)

        elif event.type == pygame.MOUSEWHEEL:
            size = max(1, min(60, size + event.y))

        # ---- mouse press: toolbar click or start of a stroke/shape
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if event.pos[1] < TOOLBAR_H:
                for name, rect in tool_buttons.items():
                    if rect.collidepoint(event.pos):
                        tool = name
                for c, rect in swatches:
                    if rect.collidepoint(event.pos):
                        color = c                    # color selection
            else:
                drawing = True
                start = last = to_canvas(event.pos)
                snapshot = canvas.copy()
                if tool == "Pen":
                    pygame.draw.circle(canvas, color, start, size)
                elif tool == "Eraser":
                    pygame.draw.circle(canvas, BG, start, size)

        # ---- dragging: freehand tools paint, shape tools show a preview
        elif event.type == pygame.MOUSEMOTION and drawing:
            pos = to_canvas(event.pos)
            if tool == "Pen":
                draw_line_of_dots(canvas, color, last, pos, size)
            elif tool == "Eraser":
                draw_line_of_dots(canvas, BG, last, pos, size)
            else:                                    # Rect / Circle preview
                canvas.blit(snapshot, (0, 0))        # restore before redrawing
                draw_shape(canvas, tool, start, pos)
            last = pos

        # ---- release: shapes are committed by the last preview
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            drawing = False

    screen.blit(canvas, (0, TOOLBAR_H))
    draw_toolbar()
    pygame.display.update()
    clock.tick(120)