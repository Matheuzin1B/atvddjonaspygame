import pygame
import math
import random
import numpy as np

pygame.init()
pygame.mixer.init(frequency=44100, size=-16, channels=1)

def tone(freq, dur=0.1, vol=1.0):
    sr = 44100
    t = np.linspace(0, dur, int(sr * dur), False)
    wave = np.sin(2 * np.pi * freq * t)
    audio = (wave * 32767 * vol).astype(np.int16)
    return pygame.mixer.Sound(audio.tobytes())

def pacman_waka():
    s1 = tone(420, 0.05, 0.8)
    s2 = tone(300, 0.05, 0.8)
    arr = np.concatenate([
        np.frombuffer(s1.get_raw(), dtype=np.int16),
        np.frombuffer(s2.get_raw(), dtype=np.int16)
    ])
    return pygame.mixer.Sound(arr.astype(np.int16).tobytes())

def power_pellet():
    arr = np.array([], dtype=np.int16)
    for f in [800, 900, 1000, 1100]:
        t = tone(f, 0.05, 0.7)
        arr = np.concatenate((arr, np.frombuffer(t.get_raw(), dtype=np.int16)))
    return pygame.mixer.Sound(arr.astype(np.int16).tobytes())

def ghost_eaten():
    return tone(150, 0.2, 1.0)

def pacman_music():
    notes = [440, 550, 660, 880, 660, 550]
    full = np.array([], dtype=np.int16)
    for n in notes:
        t = np.linspace(0, 0.15, int(44100 * 0.15), False)
        wave = (np.sin(2*np.pi*n*t) * 9000)
        full = np.concatenate((full, wave.astype(np.int16)))
    return pygame.mixer.Sound(full.tobytes())


# Sons usados no jogo
coin_sound = pacman_waka()
fruit_sound = power_pellet()
ghost_sound = ghost_eaten()
background_music = pacman_music()

# Música de fundo em loop
background_music.play(loops=-1)


TILE = 24
FPS = 10
POWER_TIME = 200
FONT = pygame.font.SysFont("arial", 26)

screen = pygame.display.set_mode((24 * 21, 24 * 19))
pygame.display.set_caption("PAC-MAN PYTHON DELUXE")
clock = pygame.time.Clock()

maze = [
    "111111111111111111111",
    "100000000010000000001",
    "101110111010111011101",
    "100010000000000010001",
    "111010111010111010111",
    "100000100000001000001",
    "101110101111101011101",
    "100000100010001000001",
    "111111101010101111111",
    "000000001000100000000",
    "111111101000101111111",
    "100000100010001000001",
    "101110101111101011101",
    "100000100000001000001",
    "111010111010111010111",
    "100010000000000010001",
    "101110111010111011101",
    "100000000010000000001",
    "111111111111111111111"
]

ROWS = len(maze)
COLS = len(maze[0])


pacman_x, pacman_y = 1, 1
direction = (0, 0)
mouth_angle = 0
mouth_opening = True

ghost_colors = [(255,0,0),(255,128,255),(0,255,255),(255,165,0)]
ghosts = [
    [COLS - 2, ROWS - 2],
    [COLS - 2, 1],
    [1, ROWS - 2],
    [COLS // 2, ROWS // 2]
]

points = {(x, y) for y in range(ROWS) for x in range(COLS) if maze[y][x] == "0"}

fruit_positions = [(5,5),(15,5),(5,13),(15,13)]
active_fruits = fruit_positions.copy()

score = 0
power_mode = False
power_timer = 0

def draw_text(text, y):
    render = FONT.render(text, True, (255,255,255))
    screen.blit(render, (screen.get_width()//2 - render.get_width()//2, y))

def start_screen():
    while True:
        screen.fill((0,0,0))
        draw_text("PAC-MAN PYTHON DELUXE", 150)
        draw_text("Pressione ESPACO para jogar", 250)
        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                return True

def draw_maze():
    for y in range(ROWS):
        for x in range(COLS):
            if maze[y][x] == "1":
                pygame.draw.rect(screen, (0,0,130), (x*TILE, y*TILE, TILE, TILE))
            else:
                pygame.draw.rect(screen, (0,0,0), (x*TILE, y*TILE, TILE, TILE))

            if (x,y) in points:
                pygame.draw.circle(screen, (255,255,0), (x*TILE+TILE//2, y*TILE+TILE//2), 4)

            if (x,y) in active_fruits:
                pygame.draw.circle(screen, (255,0,255), (x*TILE+TILE//2, y*TILE+TILE//2), 8)

def can_move(x, y):
    return maze[y][x] != "1"

def move_pacman(x, y, direction):
    dx, dy = direction
    nx, ny = x + dx, y + dy
    if can_move(nx, ny):
        return nx, ny
    return x, y

def ghost_ai(px, py, gx, gy):
    moves = [(1,0),(-1,0),(0,1),(0,-1)]
    random.shuffle(moves)

    best = (gx,gy)
    best_d = 9999

    for dx,dy in moves:
        nx,ny = gx+dx, gy+dy
        if can_move(nx, ny):
            d = abs(px - nx) + abs(py - ny)
            if d < best_d:
                best = (nx,ny)
                best_d = d

    return best

def draw_pacman(x, y, angle):
    cx = x*TILE + TILE//2
    cy = y*TILE + TILE//2
    color = (255,255,0) if not power_mode else (255,150,255)

    pygame.draw.circle(screen, color, (cx,cy), TILE//2 - 2)

    pygame.draw.polygon(screen, (0,0,0), [
        (cx,cy),
        (cx + math.cos(math.radians(angle)) * 12,
         cy + math.sin(math.radians(angle)) * 12),
        (cx + math.cos(math.radians(-angle)) * 12,
         cy + math.sin(math.radians(-angle)) * 12)
    ])

def game_over():
    while True:
        screen.fill((0,0,0))
        draw_text("GAME OVER", 150)
        draw_text(f"Pontuação: {score}", 210)
        draw_text("Pressione ESPACO para reiniciar", 280)
        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                return True


if not start_screen():
    pygame.quit()
    exit()


running = True
while running:

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_LEFT:  direction = (-1,0)
            if event.key == pygame.K_RIGHT: direction = (1,0)
            if event.key == pygame.K_UP:    direction = (0,-1)
            if event.key == pygame.K_DOWN:  direction = (0,1)

    
    pacman_x, pacman_y = move_pacman(pacman_x, pacman_y, direction)

   
    if mouth_opening:
        mouth_angle += 10
        if mouth_angle >= 45: mouth_opening = False
    else:
        mouth_angle -= 10
        if mouth_angle <= 0: mouth_opening = True

   
    if (pacman_x,pacman_y) in points:
        points.remove((pacman_x,pacman_y))
        score += 10
        coin_sound.play()

   
    if (pacman_x,pacman_y) in active_fruits:
        active_fruits.remove((pacman_x,pacman_y))
        score += 50
        power_mode = True
        power_timer = POWER_TIME
        fruit_sound.play()

   
    if power_mode:
        power_timer -= 1
        if power_timer <= 0:
            power_mode = False

  
    for i, (gx,gy) in enumerate(ghosts):
        if power_mode:
            moves = [(1,0),(-1,0),(0,1),(0,-1)]
            random.shuffle(moves)
            for dx,dy in moves:
                nx,ny = gx+dx, gy+dy
                if can_move(nx, ny):
                    ghosts[i] = [nx,ny]
                    break
        else:
            nx,ny = ghost_ai(pacman_x,pacman_y,gx,gy)
            ghosts[i] = [nx,ny]

    
    for i,(gx,gy) in enumerate(ghosts):
        if (gx,gy) == (pacman_x,pacman_y):
            if power_mode:
                score += 200
                ghosts[i] = [COLS//2, ROWS//2]
                ghost_sound.play()
            else:
                if game_over():
                    pacman_x,pacman_y = 1,1
                    ghosts = [
                        [COLS - 2, ROWS - 2],
                        [COLS - 2, 1],
                        [1, ROWS - 2],
                        [COLS // 2, ROWS // 2]
                    ]
                    points = {(x, y) for y in range(ROWS) for x in range(COLS) if maze[y][x] == "0"}
                    active_fruits = fruit_positions.copy()
                    score = 0
                    power_mode = False
                else:
                    running = False

    
    screen.fill((0,0,0))
    draw_maze()
    draw_pacman(pacman_x,pacman_y,mouth_angle)

    for (gx,gy),color in zip(ghosts,ghost_colors):
        pygame.draw.circle(screen, color, (gx*TILE+TILE//2, gy*TILE+TILE//2), TILE//2 - 2)

    text = FONT.render(f"Score: {score}", True, (255,255,255))
    screen.blit(text, (5,5))

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
