"""Barriers for Space Invaders (Hanzlah's requirement).

Each barrier is a grid of small blocks. A bullet that touches a block removes
that block (and the bullet), so the barrier visibly shrinks from whichever
side it is hit: from below by the player, from above by invaders.

Assumes bullets are either pygame.Rect objects or objects with a `.rect`
attribute. Adapt `_bullet_rect` if your team's bullets look different.
"""
import pygame

GREEN = (0, 200, 0)
BLOCK_SIZE = 8
BARRIER_COLS = 8
BARRIER_ROWS = 5
BARRIER_COUNT = 4


class Barrier:
    def __init__(self, x, y, cols=BARRIER_COLS, rows=BARRIER_ROWS, block=BLOCK_SIZE):
        self.blocks = [
            pygame.Rect(x + c * block, y + r * block, block, block)
            for r in range(rows)
            for c in range(cols)
        ]

    @property
    def destroyed(self):
        return len(self.blocks) == 0

    def hit_by(self, bullet_rect):
        """Remove the first block touching the bullet. Return True if hit."""
        index = bullet_rect.collidelist(self.blocks)
        if index == -1:
            return False
        del self.blocks[index]
        return True

    def draw(self, surface):
        for block in self.blocks:
            pygame.draw.rect(surface, GREEN, block)


def create_barriers(screen_width, y, count=BARRIER_COUNT):
    """Create `count` barriers evenly spaced across the screen width."""
    barrier_width = BARRIER_COLS * BLOCK_SIZE
    gap = (screen_width - count * barrier_width) // (count + 1)
    return [Barrier(gap + i * (barrier_width + gap), y) for i in range(count)]


def _bullet_rect(bullet, radius):
    """Turn a bullet into a Rect. Supports pygame.Rect, objects with a
    .rect attribute, and the team's [x, y] centre-point lists (the bullet
    is a circle of `radius`, so use its bounding square)."""
    if isinstance(bullet, pygame.Rect):
        return bullet
    if hasattr(bullet, "rect"):
        return bullet.rect
    x, y = bullet[0], bullet[1]
    return pygame.Rect(x - radius, y - radius, radius * 2, radius * 2)


def handle_barrier_collisions(barriers, bullets, radius=4):
    """Check every bullet (player AND invader) against every barrier.

    Removes the bullet and damages the barrier on a hit, and removes
    barriers that are fully destroyed. Mutates the lists in place so other
    code holding a reference to them still sees the changes.
    `radius` is the bullet radius for [x, y] style bullets.
    """
    for bullet in bullets[:]:  # iterate a copy so we can remove safely
        rect = _bullet_rect(bullet, radius)
        for barrier in barriers:
            if barrier.hit_by(rect):
                bullets.remove(bullet)
                break
    barriers[:] = [b for b in barriers if not b.destroyed]
