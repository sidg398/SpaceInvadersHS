import pygame
import random
import math
from barriers import create_barriers, handle_barrier_collisions
# Space Invaders Project  
# Features to include : Levels, Powerups, Music(?), Colour changes, Harder bosses/ Faster gameplay, Highscore tracker, Combo meter, and also fix issues with going out of frame
pygame.init()

# --- Setup ---
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Space Invaders - test environment SG")
clock = pygame.time.Clock() #clock object keeping track of time
font = pygame.font.SysFont(None, 32)
big_font = pygame.font.SysFont(None, 72)
menu_font = pygame.font.SysFont(None, 56)       # menu options
title_font = pygame.font.SysFont(None, 100)     # menu title
# --- Player (just a dot for now) ---
PLAYER_START_X = WIDTH // 2
PLAYER_START_Y = HEIGHT - 50
player_x = WIDTH // 2
player_y = HEIGHT - 50
player_radius = 10
player_speed = 6

# --- Lives, score and respawn
START_LIVES = 3
game_over = False
lives = START_LIVES
score = 0
invulnerable_until = 0          # time (ms) until which the player can't be hit
INVULNERABLE_TIME = 2000        # ms of invulnerability after respawn

# --- Game state, main menu and levels
state = "menu"                  # --- NEW: "menu", "level_select", "playing", "level_complete", "game_over" or "victory"
mode = "levels"                 # "levels" or "endless"
level = 1                       # current level (or wave number in endless mode)
menu_choice = 0                 # 0 = Levels, 1 = Endless Mode
MENU_OPTIONS = ["Levels", "Endless Mode"]
BANNER_TIME = 1500              # ms the "LEVEL n" banner shows (game is frozen meanwhile)
banner_until = 0

# --- NEW: level select screen (levels unlock as you complete them)
NUM_LEVELS = 6                  # levels 1-5 are normal, level 6 is the boss
BOSS_LEVEL = 6
levels_unlocked = 1             # highest level the player can pick (starts again at 1 each time the game is run)
completed_levels = set()        # the levels that have been beaten
select_index = 0                # box highlighted on the level select screen (0 = level 1)
just_unlocked = False           # True when finishing a level has just unlocked the next one

# Settings for levels 1-5: enemy grid size, sideways speed, ms between invader shots
LEVELS = [
    {"rows": 3, "cols": 6, "speed": 1.5, "shot_delay": 1000},
    {"rows": 4, "cols": 7, "speed": 2,   "shot_delay": 850},
    {"rows": 4, "cols": 8, "speed": 2.5, "shot_delay": 700},
    {"rows": 5, "cols": 8, "speed": 3,   "shot_delay": 550},
    {"rows": 5, "cols": 8, "speed": 3.5, "shot_delay": 450},
]
# Endless mode: past level 5 each wave is a bit faster, up to these limits
MAX_ENEMY_SPEED = 4.5
MIN_SHOT_DELAY = 250

# --- NEW: boss (level 6 in Levels mode)
BOSS_WIDTH = 160
BOSS_HEIGHT = 60
BOSS_Y = 75
BOSS_MAX_HP = 30                # number of player hits needed to kill it
BOSS_SPEED = 3                  # sideways speed
BOSS_ANGRY_SPEED = 5            # sideways speed once it is down to half health
BOSS_SHOT_DELAY = 900           # ms between volleys
BOSS_ANGRY_SHOT_DELAY = 600     # ms between volleys once it is down to half health
boss = None                     # None when there is no boss, otherwise {"x": ..., "hp": ..., "dir": ...}

# --- Bullets ---
bullets = []            # each bullet is a [x, y] pair
bullet_speed = 10   # speed of each bullet
bullet_radius = 4 # radius of each bullet
shoot_cooldown = 250   # milliseconds between shots
last_shot = 0

# --- Invader bullets (I needed to complete this so I can test invader bullet vs player and lives) --- NEW
enemy_bullets = []      # each is a [x, y] pair, travels DOWN
enemy_bullet_speed = 5
enemy_bullet_radius = 4
enemy_shoot_delay = 800     # ms between invader shots
last_enemy_shot = 0

# --- Mobs --- NEW
# rectangular shape for now3
enemies = []            # each enemy is an [x, y] pair (top-left corner)
# Invader sprites: two animation frames of the classic "crab" invader (X = filled pixel)
INVADER_PIXEL = 4                   # size of one sprite pixel on screen
INVADER_COLOUR = (255, 0, 0)
INVADER_FRAME_MS = 1000             # ms between animation frames (lower = faster legs)
INVADER_FRAMES = [
    [   # frame 1: legs in
        "..X.....X..",
        "...X...X...",
        "..XXXXXXX..",
        ".XX.XXX.XX.",
        "XXXXXXXXXXX",
        "X.XXXXXXX.X",
        "X.X.....X.X",
        "...XX.XX...",
    ],
    [   # frame 2: legs out
        "..X.....X..",
        "X..X...X..X",
        "X.XXXXXXX.X",
        "XXX.XXX.XXX",
        "XXXXXXXXXXX",
        ".XXXXXXXXX.",
        "..X.....X..",
        ".X.......X.",
    ],
]
enemy_width = len(INVADER_FRAMES[0][0]) * INVADER_PIXEL     # 11 x 4 = 44
enemy_height = len(INVADER_FRAMES[0]) * INVADER_PIXEL       # 8 x 4 = 32


def make_invader_surface(sprite):
    """Turn a sprite (list of strings) into a small image, built once at startup."""
    surface = pygame.Surface((enemy_width, enemy_height), pygame.SRCALPHA)
    for row_index, row in enumerate(sprite):
        for col_index, cell in enumerate(row):
            if cell == "X":
                pygame.draw.rect(surface, INVADER_COLOUR,
                                 (col_index * INVADER_PIXEL, row_index * INVADER_PIXEL, INVADER_PIXEL, INVADER_PIXEL))
    return surface


INVADER_SURFACES = [make_invader_surface(frame) for frame in INVADER_FRAMES]
enemy_speed = 2         # sideways speed of the whole group
enemy_direction = 1     # 1 = moving right, -1 = moving left
enemy_drop = 20         # how far they drop when they hit the edge - fix?
ENEMY_SPACING_X = 70
ENEMY_SPACING_Y = 45

# (moved the enemy grid into a function so a restart can rebuild it)
# (takes rows and cols so each level can have its own grid, centred on screen)
def build_enemies(rows, cols):
    """Build a centred grid of enemies: `rows` rows of `cols`"""
    grid_width = (cols - 1) * ENEMY_SPACING_X + enemy_width
    start_x = (WIDTH - grid_width) // 2
    grid = []
    for row in range(rows):
        for col in range(cols):
            grid.append([start_x + col * ENEMY_SPACING_X, 50 + row * ENEMY_SPACING_Y])
    return grid
barriers = create_barriers(WIDTH, 450)   # 4 barriers, top edge at y=450


# --- NEW
def respawn_player():
    """Put the defender back at the start position and clear incoming fire."""
    global player_x, player_y, invulnerable_until
    player_x = PLAYER_START_X
    player_y = PLAYER_START_Y
    enemy_bullets.clear()
    invulnerable_until = pygame.time.get_ticks() + INVULNERABLE_TIME


def get_level_settings(n):
    """Settings for level n. Levels 1-5 come from the LEVELS table,
    anything higher (endless mode) is worked out with a formula."""
    if n <= len(LEVELS):
        return LEVELS[n - 1]
    extra = n - len(LEVELS)
    last = LEVELS[-1]
    return {
        "rows": last["rows"],
        "cols": last["cols"],
        "speed": min(last["speed"] + 0.25 * extra, MAX_ENEMY_SPEED),
        "shot_delay": max(last["shot_delay"] - 25 * extra, MIN_SHOT_DELAY),
    }


# --- NEW
def boss_is_angry():
    """The boss gets faster and fires more bullets once it is down to half health."""
    return boss is not None and boss["hp"] <= BOSS_MAX_HP // 2


def start_level(n):
    """Set up level n: new enemies (or the boss), new speed, fresh barriers, banner."""
    global enemies, enemy_speed, enemy_shoot_delay, enemy_direction
    global last_enemy_shot, banner_until, boss
    if mode == "levels" and n == BOSS_LEVEL:                                    # --- NEW (boss level)
        enemies = []
        boss = {"x": (WIDTH - BOSS_WIDTH) // 2, "hp": BOSS_MAX_HP, "dir": 1}
    else:
        boss = None                                                             # --- NEW
        settings = get_level_settings(n)
        enemies = build_enemies(settings["rows"], settings["cols"])
        enemy_speed = settings["speed"]
        enemy_shoot_delay = settings["shot_delay"]
    enemy_direction = 1
    bullets.clear()
    barriers[:] = create_barriers(WIDTH, 450)
    respawn_player()
    banner_until = pygame.time.get_ticks() + BANNER_TIME
    last_enemy_shot = banner_until      # invaders wait until the banner is gone


def start_game(new_mode, first_level=1):                                        # --- NEW (first_level so the level select can start any unlocked level)
    """Start a fresh run (from the menus, or R on the game over screen)."""
    global mode, level, lives, score, state
    mode = new_mode
    level = first_level
    lives = START_LIVES
    score = 0
    state = "playing"
    start_level(level)


# --- NEW
def next_level():
    """Level complete screen -> carry on to the next level, keeping score and lives."""
    global level, state
    level += 1
    state = "playing"
    start_level(level)


# --- NEW
def open_level_select(index):
    global state, select_index
    state = "level_select"
    select_index = index


def continue_endless():
    """After beating the boss: carry on into endless mode, keeping score and lives."""
    global mode, level, state
    mode = "endless"
    level += 1
    state = "playing"
    start_level(level)


def draw_player(x, y):
    """Draw the defender as a triangle pointing up. (x, y) is its centre."""
    r = player_radius
    pygame.draw.polygon(screen, (0, 255, 0), [(x, y - r), (x - r, y + r), (x + r, y + r)])


def invader_frame_index():
    """0 or 1: switches every INVADER_FRAME_MS, so all invaders animate together."""
    return (pygame.time.get_ticks() // INVADER_FRAME_MS) % 2
    
def draw_centered(text_surface, y):
    screen.blit(text_surface, (WIDTH // 2 - text_surface.get_width() // 2, y))


def draw_menu():
    draw_centered(title_font.render("SPACE INVADERS", True, (0, 255, 0)), 100)
    # a row of invaders under the title for decoration
    for i in range(8):
        screen.blit(INVADER_SURFACES[invader_frame_index()], (135 + i * ENEMY_SPACING_X, 210))
    for i, label in enumerate(MENU_OPTIONS):
        selected = (i == menu_choice)
        colour = (255, 255, 0) if selected else (255, 255, 255)
        text = f"> {label} <" if selected else label
        draw_centered(menu_font.render(text, True, colour), 320 + i * 70)
    draw_centered(font.render("UP / DOWN to choose  -  ENTER to start", True, (150, 150, 150)), HEIGHT - 60)


# --- NEW
def draw_level_select():
    """3 x 2 grid of boxes. Locked levels are greyed out, beaten ones say COMPLETE."""
    draw_centered(big_font.render("SELECT LEVEL", True, (0, 255, 0)), 60)
    box_w, box_h, gap = 160, 120, 40
    start_x = (WIDTH - (3 * box_w + 2 * gap)) // 2
    start_y = 170
    for i in range(NUM_LEVELS):
        n = i + 1
        box = pygame.Rect(start_x + (i % 3) * (box_w + gap), start_y + (i // 3) * (box_h + gap), box_w, box_h)
        unlocked = n <= levels_unlocked
        is_boss = (n == BOSS_LEVEL)
        pygame.draw.rect(screen, (35, 35, 35) if unlocked else (15, 15, 15), box)
        if i == select_index:
            pygame.draw.rect(screen, (255, 255, 0), box, 4)       # yellow border = highlighted
        elif unlocked:
            pygame.draw.rect(screen, (255, 0, 0) if is_boss else (255, 255, 255), box, 2)
        else:
            pygame.draw.rect(screen, (70, 70, 70), box, 2)
        if unlocked:
            number = menu_font.render(str(n), True, (255, 0, 0) if is_boss else (255, 255, 255))
            screen.blit(number, (box.centerx - number.get_width() // 2, box.y + 22))
            if n in completed_levels:
                status = font.render("COMPLETE", True, (0, 255, 0))
            elif is_boss:
                status = font.render("BOSS", True, (255, 0, 0))
            else:
                status = None
            if status:
                screen.blit(status, (box.centerx - status.get_width() // 2, box.y + 80))
        else:
            locked = font.render("LOCKED", True, (110, 110, 110))
            screen.blit(locked, (box.centerx - locked.get_width() // 2, box.centery - locked.get_height() // 2))
    draw_centered(font.render("ARROWS to choose  -  ENTER to play  -  ESC to go back", True, (150, 150, 150)), HEIGHT - 60)

# --- Game loop ---
running = True
while running:
    # Events (closing the window)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            # Main menu: choose Levels or Endless Mode
            if state == "menu":
                if event.key in (pygame.K_UP, pygame.K_w):
                    menu_choice = (menu_choice - 1) % len(MENU_OPTIONS)
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    menu_choice = (menu_choice + 1) % len(MENU_OPTIONS)
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    if menu_choice == 0:
                        open_level_select(levels_unlocked - 1)      # --- NEW (Levels now opens the level select)
                    else:
                        start_game("endless")
                elif event.key == pygame.K_1:
                    open_level_select(levels_unlocked - 1)          # --- NEW
                elif event.key == pygame.K_2:
                    start_game("endless")
            # --- NEW: level select, pick an unlocked level
            elif state == "level_select":
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    select_index = max(0, select_index - 1)
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    select_index = min(NUM_LEVELS - 1, select_index + 1)
                elif event.key in (pygame.K_UP, pygame.K_w):
                    if select_index - 3 >= 0:
                        select_index -= 3
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    if select_index + 3 < NUM_LEVELS:
                        select_index += 3
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    if select_index + 1 <= levels_unlocked:         # locked levels can't be started
                        start_game("levels", select_index + 1)
                elif event.key == pygame.K_ESCAPE:
                    state = "menu"
            # Escape during a game goes back (--- NEW: to the level select when playing Levels mode)
            elif state == "playing":
                if event.key == pygame.K_ESCAPE:
                    if mode == "levels":
                        open_level_select(level - 1)
                    else:
                        state = "menu"
            # --- NEW: level complete screen, ENTER for the next level (ENTER only, so a stray tap of SPACE can't skip it)
            elif state == "level_complete":
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    next_level()
                elif event.key == pygame.K_ESCAPE:
                    open_level_select(level - 1)
            # Game over: R restarts (--- NEW: retries the same level in Levels mode), M goes to the menu
            elif state == "game_over":
                if event.key == pygame.K_r:
                    start_game(mode, level if mode == "levels" else 1)
                elif event.key == pygame.K_m:
                    state = "menu"
            # Beat the boss: E carries on in endless mode, M goes to the menu
            elif state == "victory":
                if event.key == pygame.K_e:
                    continue_endless()
                elif event.key == pygame.K_m:
                    state = "menu"
    now = pygame.time.get_ticks()

    # Everything below freezes on the menus, the end screens and while the level banner shows
    if state == "playing" and now >= banner_until:
        # Input (hold left/right arrows or A/D)
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            player_x -= player_speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            player_x += player_speed

        # Shoot with spacebar or W key
        if (keys[pygame.K_SPACE] or keys[pygame.K_w]) and now - last_shot > shoot_cooldown:
            bullets.append([player_x, player_y - player_radius])
            last_shot = now

        # Keep the player on screen
        player_x = max(player_radius, min(WIDTH - player_radius, player_x))

        # Move bullets up, remove ones that leave the screen
        for bullet in bullets:
            bullet[1] -= bullet_speed
        bullets = [b for b in bullets if b[1] > 0]

        # Move enemies sideways, drop down and reverse at the screen edge
        for enemy in enemies:
            enemy[0] += enemy_speed * enemy_direction
        if any(e[0] <= 0 or e[0] + enemy_width >= WIDTH for e in enemies):
            enemy_direction *= -1
            for enemy in enemies:
                enemy[1] += enemy_drop

        # --- NEW: boss moves side to side (no dropping) and fires a row of bullets
        if boss is not None:
            angry = boss_is_angry()
            boss["x"] += (BOSS_ANGRY_SPEED if angry else BOSS_SPEED) * boss["dir"]
            if boss["x"] <= 0 or boss["x"] + BOSS_WIDTH >= WIDTH:
                boss["dir"] *= -1
                boss["x"] = max(0, min(WIDTH - BOSS_WIDTH, boss["x"]))      # keep it fully on screen
            if now - last_enemy_shot > (BOSS_ANGRY_SHOT_DELAY if angry else BOSS_SHOT_DELAY):
                offsets = (-60, -20, 20, 60) if angry else (-40, 0, 40)     # bullets are 40 px apart so the player can squeeze between
                for offset in offsets:
                    enemy_bullets.append([boss["x"] + BOSS_WIDTH // 2 + offset, BOSS_Y + BOSS_HEIGHT])
                last_enemy_shot = now

        # --- Invader firing (PLACEHOLDER - Catherine's random firing replaces this)
        if enemies and now - last_enemy_shot > enemy_shoot_delay:
            shooter = random.choice(enemies)
            enemy_bullets.append([shooter[0] + enemy_width // 2, shooter[1] + enemy_height])
            last_enemy_shot = now

        # Move invader bullets down, remove ones that leave the screen
        for eb in enemy_bullets:
            eb[1] += enemy_bullet_speed
        enemy_bullets = [eb for eb in enemy_bullets if eb[1] < HEIGHT]
        # Barriers: player bullets AND invader bullets damage them
        handle_barrier_collisions(barriers, bullets, bullet_radius)
        handle_barrier_collisions(barriers, enemy_bullets, enemy_bullet_radius)

        # Bullet / enemy collision: both disappear on a hit
        for bullet in bullets[:]:               # [:] loops over a copy so we can remove safely
            for enemy in enemies[:]:
                enemy_rect = pygame.Rect(enemy[0], enemy[1], enemy_width, enemy_height)
                if enemy_rect.collidepoint(bullet[0], bullet[1]):
                    bullets.remove(bullet)
                    enemies.remove(enemy)
                    score +=10
                    break                       # this bullet is used up, move to the next one

        # --- NEW: bullet / boss collision, each hit takes 1 HP off and the bullet disappears
        if boss is not None:
            boss_rect = pygame.Rect(boss["x"], BOSS_Y, BOSS_WIDTH, BOSS_HEIGHT)
            for bullet in bullets[:]:
                if boss_rect.collidepoint(bullet[0], bullet[1]):
                    bullets.remove(bullet)
                    boss["hp"] -= 1
                    score += 10
            if boss["hp"] <= 0:
                score += 200                    # bonus for killing the boss
                boss = None

        # Invader bullet / player collision
        # Ignored while the player is invulnerable after a respawn
        if now >= invulnerable_until:
            for eb in enemy_bullets[:]:
                distance = math.hypot(eb[0] - player_x, eb[1] - player_y)
                if distance < player_radius + enemy_bullet_radius:
                    enemy_bullets.remove(eb)
                    lives -= 1                  # reduce lives by 1
                    if lives <= 0:
                        state = "game_over"     # game over when lives reach 0
                    else:
                        respawn_player()        # back to start + brief invulnerability
                    break

        # All enemies dead (and no boss left): --- NEW: Levels mode shows the level complete screen and unlocks the next level
        if state == "playing" and not enemies and boss is None:
            if mode == "endless":
                level += 1
                start_level(level)
            else:
                completed_levels.add(level)
                just_unlocked = level + 1 > levels_unlocked and level < NUM_LEVELS
                levels_unlocked = max(levels_unlocked, min(level + 1, NUM_LEVELS))
                state = "victory" if level == NUM_LEVELS else "level_complete"
    # Draw
    screen.fill((0, 0, 0))

    if state == "menu":
        draw_menu()
    elif state == "level_select":                   # --- NEW
        draw_level_select()
    else:
        # Player blinks while invulnerable
        blink_on = (now // 100) % 2 == 0
        if state != "game_over" and (now >= invulnerable_until or blink_on):
            pygame.draw.circle(screen, (0, 255, 0), (player_x, player_y), player_radius)  # creates the circle that shoots
        for bullet in bullets:
            pygame.draw.circle(screen, (255, 255, 255), (bullet[0], bullet[1]), bullet_radius)
        for eb in enemy_bullets:  # invader bullets are orange
            pygame.draw.circle(screen, (255, 200, 0), (eb[0], eb[1]), enemy_bullet_radius)
        for barrier in barriers:
            barrier.draw(screen)
        for enemy in enemies:  # enemy draw red rectangles
            pygame.draw.rect(screen, (255, 0, 0), (enemy[0], enemy[1], enemy_width, enemy_height))

        # --- NEW: boss (purple, turns orange when angry) with white eyes and a health bar
        if boss is not None:
            body_colour = (255, 100, 0) if boss_is_angry() else (160, 32, 240)
            pygame.draw.rect(screen, body_colour, (boss["x"], BOSS_Y, BOSS_WIDTH, BOSS_HEIGHT))
            pygame.draw.rect(screen, (255, 255, 255), (boss["x"] + 40, BOSS_Y + 15, 20, 15))
            pygame.draw.rect(screen, (255, 255, 255), (boss["x"] + BOSS_WIDTH - 60, BOSS_Y + 15, 20, 15))
            bar_w, bar_x, bar_y = 400, (WIDTH - 400) // 2, 45
            pygame.draw.rect(screen, (80, 0, 0), (bar_x, bar_y, bar_w, 12))
            pygame.draw.rect(screen, (255, 0, 0), (bar_x, bar_y, int(bar_w * max(boss["hp"], 0) / BOSS_MAX_HP), 12))
            pygame.draw.rect(screen, (255, 255, 255), (bar_x, bar_y, bar_w, 12), 1)

        # HUD: lives and score (plus the level in the middle)
        screen.blit(font.render(f"Score: {score}", True, (255, 255, 255)), (10, 10))
        if mode == "endless":
            level_label = f"Endless - Wave {level}"
        elif level == BOSS_LEVEL:                                                       # --- NEW
            level_label = f"Level {level} - BOSS"
        else:
            level_label = f"Level {level}"
        draw_centered(font.render(level_label, True, (255, 255, 255)), 10)
        lives_text = font.render(f"Lives: {max(lives, 0)}", True, (255, 255, 255))
        screen.blit(lives_text, (WIDTH - lives_text.get_width() - 10, 10))

        # "LEVEL n" banner at the start of each level (--- NEW: "BOSS FIGHT" in red for the boss)
        if state == "playing" and now < banner_until:
            if mode == "levels" and level == BOSS_LEVEL:
                banner, banner_colour = "BOSS FIGHT", (255, 0, 0)
            else:
                banner = f"LEVEL {level}" if mode == "levels" else f"WAVE {level}"
                banner_colour = (255, 255, 0)
            draw_centered(big_font.render(banner, True, banner_colour), HEIGHT // 2 - 40)

        # --- NEW: level complete screen
        if state == "level_complete":
            draw_centered(big_font.render("LEVEL COMPLETE!", True, (0, 255, 0)), HEIGHT // 2 - 110)
            draw_centered(font.render(f"Score: {score}   -   Lives: {lives}", True, (255, 255, 255)), HEIGHT // 2 - 40)
            if just_unlocked:
                unlock_text = "Boss level unlocked!" if level + 1 == BOSS_LEVEL else f"Level {level + 1} unlocked!"
                draw_centered(font.render(unlock_text, True, (255, 255, 0)), HEIGHT // 2 - 5)
            next_text = "ENTER - face the BOSS" if level + 1 == BOSS_LEVEL else f"ENTER - start level {level + 1}"
            draw_centered(font.render(f"{next_text}   -   ESC - level select", True, (255, 255, 255)), HEIGHT // 2 + 40)

        # Game over screen
        if state == "game_over":
            draw_centered(big_font.render("GAME OVER", True, (255, 0, 0)), HEIGHT // 2 - 60)
            draw_centered(font.render(f"Final score: {score}  -  R to retry  -  M for menu", True, (255, 255, 255)), HEIGHT // 2 + 10)     # --- NEW (R now says retry)

        # Victory screen (beat the boss in Levels mode)
        if state == "victory":
            draw_centered(big_font.render("YOU WIN!", True, (0, 255, 0)), HEIGHT // 2 - 90)
            draw_centered(font.render("You defeated the boss!", True, (255, 255, 0)), HEIGHT // 2 - 30)             # --- NEW
            draw_centered(font.render(f"Final score: {score}", True, (255, 255, 255)), HEIGHT // 2 + 5)
            draw_centered(font.render("E - keep going in Endless Mode   -   M - main menu", True, (255, 255, 255)), HEIGHT // 2 + 45)

    pygame.display.flip()

    clock.tick(60)  # 60 FPS

pygame.quit()
