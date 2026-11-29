import pygame
from barriers import Barrier, create_barriers, handle_barrier_collisions, BARRIER_COUNT


def test_creates_four_barriers_evenly_spaced():
    barriers = create_barriers(800, 500)
    assert len(barriers) == BARRIER_COUNT
    lefts = [min(b.blocks, key=lambda r: r.x).x for b in barriers]
    gaps = [lefts[i + 1] - lefts[i] for i in range(len(lefts) - 1)]
    assert len(set(gaps)) == 1


def test_bullet_from_below_removes_block_and_bullet():
    barrier = Barrier(100, 100)
    before = len(barrier.blocks)
    bullets = [pygame.Rect(104, 135, 3, 10)]  # player bullet, rising into bottom row
    barriers = [barrier]
    handle_barrier_collisions(barriers, bullets)
    assert len(barrier.blocks) == before - 1
    assert bullets == []


def test_bullet_from_above_removes_block_and_bullet():
    barrier = Barrier(100, 100)
    before = len(barrier.blocks)
    bullets = [pygame.Rect(104, 95, 3, 10)]  # invader bullet, falling
    handle_barrier_collisions([barrier], bullets)
    assert len(barrier.blocks) == before - 1
    assert bullets == []


def test_bullet_missing_barrier_is_untouched():
    barrier = Barrier(100, 100)
    before = len(barrier.blocks)
    bullets = [pygame.Rect(500, 500, 3, 10)]
    handle_barrier_collisions([barrier], bullets)
    assert len(barrier.blocks) == before
    assert len(bullets) == 1


def test_fully_destroyed_barrier_is_removed():
    barrier = Barrier(100, 100, cols=1, rows=1)
    barriers = [barrier]
    handle_barrier_collisions(barriers, [pygame.Rect(100, 100, 3, 10)])
    assert barriers == []


def test_empty_bullet_list_is_safe():
    barriers = create_barriers(800, 500)
    handle_barrier_collisions(barriers, [])
    assert len(barriers) == BARRIER_COUNT


def test_xy_list_bullet_from_below():
    """Team format: bullet is an [x, y] centre point (player bullet, rising)."""
    barrier = Barrier(100, 100)
    before = len(barrier.blocks)
    bullets = [[104, 138]]
    handle_barrier_collisions([barrier], bullets, radius=4)
    assert len(barrier.blocks) == before - 1
    assert bullets == []


def test_xy_list_bullet_from_above():
    """Team format: invader bullet falling onto the top row."""
    barrier = Barrier(100, 100)
    before = len(barrier.blocks)
    bullets = [[104, 98]]
    handle_barrier_collisions([barrier], bullets, radius=4)
    assert len(barrier.blocks) == before - 1
    assert bullets == []


def test_xy_list_bullet_miss_is_untouched():
    barrier = Barrier(100, 100)
    bullets = [[500, 500]]
    handle_barrier_collisions([barrier], bullets, radius=4)
    assert len(bullets) == 1


def test_in_place_mutation_keeps_other_references_valid():
    barriers = create_barriers(800, 440)
    bullets = [[barriers[0].blocks[0].x + 1, barriers[0].blocks[0].y + 1]]
    alias = bullets
    handle_barrier_collisions(barriers, bullets)
    assert alias == []
