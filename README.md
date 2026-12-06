# Space Invaders: Group Project

A Space Invaders game built with Pygame. The repository holds the playable test environment, the barrier module, a timing experiment and the barrier tests. Everything opens an 800x600 window and runs a main loop at 60 FPS.

## Files

| File | What it is |
|---|---|
| `testspaceinvaders.py` | The playable game (menu, levels, boss, endless mode) |
| `barriers.py` | Barrier module (Hanzlah): `create_barriers`, `handle_barrier_collisions` and the barrier `draw` method |
| `test_barriers.py` | Tests for the barrier module |
| `importpygame.py` | Early timing experiment for the game loop |

## Team requirements

| Requirement | Owner | Status |
|---|---|---|
| Full invaders array with three alien types, side-to-side movement, random firing, speed increasing as invaders are shot | Catherine |
| **Continuous shooting, collision detection, lives and respawn** | Sid Ghosh | 
| Four green barriers that diminish when shot by the invaders and the player | Hanzlah | 

## Requirement 2: shooting, collisions, lives and respawn (Sid)

**Continuous shooting.** Holding space or W fires white bullets upwards. Each bullet is an `[x, y]` pair stored in the `bullets` list, so any number can be on screen at once. A 250 millisecond cooldown, checked with `pygame.time.get_ticks()`, limits the rate to four shots a second. Bullets that leave the top of the screen are removed with a list comprehension.

**Collision detection.** There are three checks:
- *Player bullet against invader:* each invader is a `pygame.Rect`, and `collidepoint` tests whether the bullet is inside it. A hit removes both the bullet and the invader and adds 10 to the score. The loops run over copies (`bullets[:]`, `enemies[:]`) so items can be removed safely while looping.
- *Player bullet against boss:* each hit takes 1 HP off the boss and adds 10 to the score. Killing the boss gives a 200 point bonus.
- *Invader bullet against player:* the bullet and the player are both circles, so the distance between their centres is measured with `math.hypot`. If it is less than the two radii added together, it is a hit.

**Lives and respawn.** The player starts with 3 lives. A hit removes one life, and at zero the game moves to the `game_over` state. Otherwise `respawn_player()` puts the defender back at the start position, clears the invaders' bullets and starts 2 seconds of invulnerability, during which the player blinks and can't be hit.

## Additional features

These are built around the requirement above:
- **State machine.** A `state` variable (`menu`, `level_select`, `playing`, `level_complete`, `game_over`, `victory`) controls which screen is shown and which keys work.
- **Main menu** with Levels and Endless Mode.
- **Level select** screen. Six levels, and each is unlocked by completing the one before. Unlocked levels reset every time the game is run.
- **Levels 1 to 5.** The enemy grid size, sideways speed and invader fire rate are set per level from a table. The grid gets bigger and faster, and the invaders fire more often.
- **Level 6 boss.** A wide boss moves side to side and fires a spread of bullets. It has 30 HP and a health bar, and at half health it turns orange, moves faster and fires four bullets at a time.
- **Endless Mode.** Waves continue past level 5 with a speed increase of 0.25 per wave, capped at 4.5, and a shorter shot delay, capped at 250 ms.
- **Banners and screens** for each level start, level complete, game over and victory.

## Controls

| Screen | Keys |
|---|---|
| Playing | Left/Right or A/D to move, Space or W to shoot, Esc to go back |
| Menu | Up/Down, Enter or Space to choose, 1 for Levels, 2 for Endless |
| Level select | Arrow keys to choose, Enter to play, Esc to go back |
| Level complete | Enter for the next level, Esc for level select |
| Game over | R to retry, M for the menu |
| Victory | E to continue in Endless Mode, M for the menu |

## Notes and limitations

- The three alien types, random firing and the speed increase as invaders are shot (Catherine's requirement) are not implemented yet. For now the invaders are all identical red rectangles, and firing in `testspaceinvaders.py` is a placeholder in which a random invader fires every so often. The level table raises the sideways speed and fire rate from level to level, but not as invaders are shot within a level.
- The game moves things by a fixed number of pixels per frame (for example `player_speed = 6`), so speeds are tied to the 60 FPS cap. `importpygame.py` shows the frame-rate-independent approach using delta time (`dt`), which the game has not adopted yet.
- Bullet collisions treat the bullet as a single point, even though it is drawn as a small circle.
- In the works or to be scrapped: powerups, music, colour changes, a high score tracker and a combo meter.
