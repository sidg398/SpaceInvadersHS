import pygame
import random
import math
from barriers import create_barriers, handle_barrier_collisions
# Space Invaders Test Environment Sid Ghosh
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
enemy_width = 40
enemy_height = 25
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


# --- NEW
def reset_game():
    """Start a fresh game (press R on the game over screen)."""
    global lives, score, game_over, enemies, enemy_direction
    lives = START_LIVES
    score = 0
    game_over = False
    enemies = build_enemies()
    enemy_direction = 1
    bullets.clear()
    barriers[:] = create_barriers(WIDTH, 450)
    respawn_player()

# --- Game loop ---
running = True
while running:
    # Events (closing the window)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        # Restart after game over --- NEW
        if event.type == pygame.KEYDOWN and event.key == pygame.K_r and game_over:
            reset_game()
    now = pygame.time.get_ticks()

    if not game_over:  # --- NEW (everything below freezes when the game is over)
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
    
        # Move enemies sideways, drop down and reverse at the screen edge --- NEW
        for enemy in enemies:
            enemy[0] += enemy_speed * enemy_direction
        if any(e[0] <= 0 or e[0] + enemy_width >= WIDTH for e in enemies):
            enemy_direction *= -1
            for enemy in enemies:
                enemy[1] += enemy_drop
            
        # --- Invader firing (PLACEHOLDER - Catherine's random firing replaces this) --- NEW
        if enemies and now - last_enemy_shot > enemy_shoot_delay:
            shooter = random.choice(enemies)
            enemy_bullets.append([shooter[0] + enemy_width // 2, shooter[1] + enemy_height])
            last_enemy_shot = now

        # Move invader bullets down, remove ones that leave the screen --- NEW
        for eb in enemy_bullets:
            eb[1] += enemy_bullet_speed
        enemy_bullets = [eb for eb in enemy_bullets if eb[1] < HEIGHT]
        # Barriers: player bullets AND invader bullets damage them
        handle_barrier_collisions(barriers, bullets, bullet_radius)
        handle_barrier_collisions(barriers, enemy_bullets, enemy_bullet_radius)


        # Bullet / enemy collision: both disappear on a hit --- NEW
        for bullet in bullets[:]:               # [:] loops over a copy so we can remove safely
            for enemy in enemies[:]:
                enemy_rect = pygame.Rect(enemy[0], enemy[1], enemy_width, enemy_height)
                if enemy_rect.collidepoint(bullet[0], bullet[1]):
                    bullets.remove(bullet)
                    enemies.remove(enemy)
                    score +=10
                    break                       # this bullet is used up, move to the next one
        # Invader bullet / player collision --- NEW
        # Ignored while the player is invulnerable after a respawn
        if now >= invulnerable_until:
            for eb in enemy_bullets[:]:
                distance = math.hypot(eb[0] - player_x, eb[1] - player_y)
                if distance < player_radius + enemy_bullet_radius:
                    enemy_bullets.remove(eb)
                    lives -= 1                  # reduce lives by 1
                    if lives <= 0:
                        game_over = True        # game over when lives reach 0
                    else:
                        respawn_player()        # back to start + brief invulnerability
                    break
    # Draw
    screen.fill((0, 0, 0))

    # Player blinks while invulnerable --- NEW
    blink_on = (now // 100) % 2 == 0
    if now >= invulnerable_until or blink_on:
        if not game_over:
            pygame.draw.circle(screen, (0, 255, 0), (player_x, player_y), player_radius)  # creates the circle that shoots
    for bullet in bullets:
        pygame.draw.circle(screen, (255, 255, 255), (bullet[0], bullet[1]), bullet_radius)
    for eb in enemy_bullets:  # NEW - invader bullets are orange
        pygame.draw.circle(screen, (255, 200, 0), (eb[0], eb[1]), enemy_bullet_radius)
    for barrier in barriers:
        barrier.draw(screen)
    for enemy in enemies:  # NEW - enemy draw red rectangles
        pygame.draw.rect(screen, (255, 0, 0), (enemy[0], enemy[1], enemy_width, enemy_height))

    # HUD: lives and score --- NEW
    screen.blit(font.render(f"Score: {score}", True, (255, 255, 255)), (10, 10))
    lives_text = font.render(f"Lives: {max(lives, 0)}", True, (255, 255, 255))
    screen.blit(lives_text, (WIDTH - lives_text.get_width() - 10, 10))

    # Game over screen --- NEW
    if game_over:
        over = big_font.render("GAME OVER", True, (255, 0, 0))
        screen.blit(over, (WIDTH // 2 - over.get_width() // 2, HEIGHT // 2 - 60))
        info = font.render(f"Final score: {score}  -  press R to restart", True, (255, 255, 255))
        screen.blit(info, (WIDTH // 2 - info.get_width() // 2, HEIGHT // 2 + 10))

    pygame.display.flip()

    clock.tick(60)  # 60 FPS

pygame.quit()
