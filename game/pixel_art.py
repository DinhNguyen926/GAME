"""Procedural crisp pixel-art generator for The Last Mage.

Generates consistent pixel-art sprites, character portraits, 5 chapter arenas,
prologue, 5 tragic flashback scenes, and 2 ending cinematic scenes using
low-resolution pixel canvases upscaled with nearest-neighbor scaling.
"""

from __future__ import annotations

import math
import random
from typing import Dict, List, Tuple

import pygame

from .config import SCREEN_H, SCREEN_W


def _px_surface(w: int, h: int, alpha: bool = True) -> pygame.Surface:
    flags = pygame.SRCALPHA if alpha else 0
    surf = pygame.Surface((w, h), flags)
    if alpha:
        surf.fill((0, 0, 0, 0))
    return surf


def _upscale(surf: pygame.Surface, size: Tuple[int, int]) -> pygame.Surface:
    out = pygame.transform.scale(surf, size)
    if pygame.display.get_surface() is not None:
        if surf.get_flags() & pygame.SRCALPHA:
            return out.convert_alpha()
        return out.convert()
    return out


def _draw_gradient_sky(
    surf: pygame.Surface, top_col: Tuple[int, int, int], bot_col: Tuple[int, int, int], max_y: int
) -> None:
    w = surf.get_width()
    for y in range(max_y):
        t = y / max(1, max_y - 1)
        # Quantize slightly for authentic pixel-art sky banding
        t_q = round(t * 14) / 14.0
        r = int(top_col[0] + (bot_col[0] - top_col[0]) * t_q)
        g = int(top_col[1] + (bot_col[1] - top_col[1]) * t_q)
        b = int(top_col[2] + (bot_col[2] - top_col[2]) * t_q)
        pygame.draw.line(surf, (r, g, b), (0, y), (w - 1, y))


def _draw_stars(surf: pygame.Surface, seed: int, count: int, max_y: int, colors: List[Tuple[int, int, int]]) -> None:
    rng = random.Random(seed)
    w = surf.get_width()
    for _ in range(count):
        x = rng.randint(2, w - 3)
        y = rng.randint(2, max_y)
        col = rng.choice(colors)
        surf.set_at((x, y), col)
        if rng.random() < 0.16:
            surf.set_at((min(w - 1, x + 1), y), col)
            surf.set_at((x, min(max_y, y + 1)), col)


def _draw_pixel_grid(
    surf: pygame.Surface,
    grid: List[str],
    palette: Dict[str, Tuple[int, int, int, int]],
    ox: int = 0,
    oy: int = 0,
) -> None:
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch in palette:
                surf.set_at((ox + x, oy + y), palette[ch])


class PixelArtBank:
    """Lazy-cached repository of all pixel art assets in the game."""

    def __init__(self) -> None:
        self.portraits: Dict[str, pygame.Surface] = {}
        self.sprites: Dict[str, List[pygame.Surface]] = {}
        self.arenas: Dict[int, pygame.Surface] = {}
        self.scenes: Dict[str, pygame.Surface] = {}
        self._build_all()

    def _build_all(self) -> None:
        # Portraits (32x32 scaled to 128x128)
        for char_id in ("aether", "arthas", "sylva", "ignar", "veleria", "nox", "lyra"):
            self.portraits[char_id] = self._make_portrait(char_id)

        # Battle sprites (2 animation frames each for smooth breathing/floating)
        self.sprites["aether"] = [self._make_aether_sprite(0), self._make_aether_sprite(1)]
        self.sprites["arthas"] = [self._make_boss_sprite("arthas", 0), self._make_boss_sprite("arthas", 1)]
        self.sprites["sylva"] = [self._make_boss_sprite("sylva", 0), self._make_boss_sprite("sylva", 1)]
        self.sprites["ignar"] = [self._make_boss_sprite("ignar", 0), self._make_boss_sprite("ignar", 1)]
        self.sprites["veleria"] = [self._make_boss_sprite("veleria", 0), self._make_boss_sprite("veleria", 1)]
        self.sprites["nox"] = [self._make_boss_sprite("nox", 0), self._make_boss_sprite("nox", 1)]

        # 5 Chapter battle arenas (320x180 -> 1280x720)
        for ch in range(1, 6):
            self.arenas[ch] = self._make_arena(ch)

        # Cinematic scenes (320x180 -> 1280x720)
        self.scenes["title"] = self._make_title_scene()
        self.scenes["prologue"] = self._make_prologue_scene()
        for ch in range(1, 6):
            self.scenes[f"flashback_{ch}"] = self._make_flashback_scene(ch)
        self.scenes["ending_1"] = self._make_ending_scene(1)
        self.scenes["ending_2"] = self._make_ending_scene(2)

    # ------------------------------------------------------------------
    # PORTRAITS (32x32 -> 128x128)
    # ------------------------------------------------------------------
    def _make_portrait(self, char_id: str) -> pygame.Surface:
        s = _px_surface(32, 32, alpha=False)

        if char_id == "aether":
            _draw_gradient_sky(s, (16, 18, 42), (34, 30, 70), 32)
            # Cloak shoulders & hood
            pygame.draw.polygon(s, (26, 28, 60), [(3, 31), (7, 19), (24, 19), (28, 31)])
            pygame.draw.polygon(s, (42, 46, 94), [(6, 19), (9, 6), (16, 4), (23, 6), (26, 19)])
            # Gold hood trim
            pygame.draw.lines(s, (232, 196, 102), False, [(9, 19), (10, 9), (16, 6), (22, 9), (23, 19)], 1)
            # Shadowed face inside hood
            pygame.draw.rect(s, (14, 13, 28), (11, 10, 10, 10))
            # Silver hair wisps
            pygame.draw.line(s, (206, 214, 232), (11, 10), (13, 13), 1)
            pygame.draw.line(s, (206, 214, 232), (20, 10), (18, 13), 1)
            # Glowing cyan-arcane eyes
            pygame.draw.rect(s, (96, 236, 255), (12, 14, 3, 2))
            pygame.draw.rect(s, (96, 236, 255), (17, 14, 3, 2))
            s.set_at((13, 14), (255, 255, 255))
            s.set_at((18, 14), (255, 255, 255))
            # Cloak scarf & rune clasp
            pygame.draw.rect(s, (58, 52, 118), (9, 21, 14, 5))
            pygame.draw.rect(s, (124, 232, 255), (15, 22, 2, 3))

        elif char_id == "arthas":
            _draw_gradient_sky(s, (38, 14, 18), (74, 24, 28), 32)
            # Tattered crimson cape
            pygame.draw.polygon(s, (132, 26, 36), [(2, 31), (6, 20), (26, 20), (30, 31)])
            # Heavy iron pauldrons
            pygame.draw.rect(s, (66, 68, 82), (4, 21, 9, 10))
            pygame.draw.rect(s, (66, 68, 82), (19, 21, 9, 10))
            pygame.draw.rect(s, (112, 114, 132), (5, 22, 7, 2))
            pygame.draw.rect(s, (112, 114, 132), (20, 22, 7, 2))
            # Horned helmet
            pygame.draw.polygon(s, (94, 96, 112), [(10, 8), (6, 3), (8, 11)])
            pygame.draw.polygon(s, (94, 96, 112), [(22, 8), (26, 3), (24, 11)])
            pygame.draw.rect(s, (56, 58, 74), (10, 7, 12, 14))
            pygame.draw.rect(s, (92, 96, 114), (11, 8, 10, 3))
            # Cracked visor & glowing ember eyes
            pygame.draw.rect(s, (16, 12, 18), (11, 13, 10, 3))
            pygame.draw.rect(s, (255, 76, 52), (12, 14, 3, 1))
            pygame.draw.rect(s, (255, 76, 52), (17, 14, 3, 1))
            # Crack on helm
            pygame.draw.line(s, (255, 138, 80), (18, 8), (20, 12), 1)
            # Chestplate crest
            pygame.draw.rect(s, (48, 50, 64), (11, 21, 10, 11))
            pygame.draw.line(s, (218, 174, 86), (16, 23), (16, 29), 2)

        elif char_id == "sylva":
            _draw_gradient_sky(s, (12, 34, 28), (24, 62, 46), 32)
            # Antler crown & vines
            pygame.draw.lines(s, (88, 58, 38), False, [(11, 9), (8, 4), (5, 3)], 2)
            pygame.draw.lines(s, (88, 58, 38), False, [(21, 9), (24, 4), (27, 3)], 2)
            pygame.draw.line(s, (88, 58, 38), (9, 6), (11, 3), 1)
            pygame.draw.line(s, (88, 58, 38), (23, 6), (21, 3), 1)
            # Emerald leaves
            for lx, ly in ((6, 5), (10, 7), (22, 7), (26, 5), (16, 6)):
                pygame.draw.rect(s, (78, 206, 124), (lx, ly, 2, 2))
            # Flowing forest hair / vines
            pygame.draw.polygon(s, (28, 72, 46), [(7, 31), (8, 12), (16, 7), (24, 12), (25, 31)])
            # Pale bark-touched face
            pygame.draw.rect(s, (186, 212, 190), (12, 11, 8, 9))
            # Glowing jade eyes & dark tear lines
            pygame.draw.rect(s, (86, 255, 168), (13, 14, 2, 2))
            pygame.draw.rect(s, (86, 255, 168), (17, 14, 2, 2))
            pygame.draw.line(s, (42, 92, 66), (13, 16), (13, 18), 1)
            pygame.draw.line(s, (42, 92, 66), (18, 16), (18, 18), 1)
            # Vine collar
            pygame.draw.rect(s, (62, 42, 30), (10, 22, 12, 10))
            pygame.draw.line(s, (98, 228, 144), (10, 24), (22, 28), 1)

        elif char_id == "ignar":
            _draw_gradient_sky(s, (46, 16, 10), (96, 34, 14), 32)
            # Blazing flame mane
            pygame.draw.polygon(s, (255, 106, 28), [(6, 24), (8, 7), (16, 2), (24, 7), (26, 24)])
            pygame.draw.polygon(s, (255, 196, 54), [(9, 20), (11, 7), (16, 4), (21, 7), (23, 20)])
            # Volcanic basalt shoulders & head
            pygame.draw.rect(s, (46, 36, 40), (4, 21, 24, 11))
            pygame.draw.rect(s, (58, 44, 46), (10, 9, 12, 12))
            # Glowing magma cracks
            pygame.draw.line(s, (255, 132, 34), (6, 24), (10, 29), 1)
            pygame.draw.line(s, (255, 132, 34), (25, 23), (21, 29), 1)
            # Fiery eyes & molten beard
            pygame.draw.rect(s, (255, 240, 122), (12, 13, 3, 2))
            pygame.draw.rect(s, (255, 240, 122), (17, 13, 3, 2))
            pygame.draw.polygon(s, (255, 124, 34), [(11, 18), (16, 25), (21, 18)])
            pygame.draw.polygon(s, (255, 212, 74), [(13, 18), (16, 22), (19, 18)])

        elif char_id == "veleria":
            _draw_gradient_sky(s, (14, 28, 56), (32, 66, 106), 32)
            # Crystal crown
            pygame.draw.polygon(s, (162, 238, 255), [(11, 9), (12, 4), (14, 8), (16, 2), (18, 8), (20, 4), (21, 9)])
            # Frost hair & regal cloak
            pygame.draw.polygon(s, (186, 226, 246), [(8, 31), (9, 10), (23, 10), (24, 31)])
            pygame.draw.polygon(s, (46, 98, 152), [(4, 31), (9, 21), (23, 21), (28, 31)])
            # Pale face
            pygame.draw.rect(s, (226, 236, 248), (12, 10, 8, 10))
            # Ice-blue piercing eyes
            pygame.draw.rect(s, (88, 216, 255), (13, 14, 2, 2))
            pygame.draw.rect(s, (88, 216, 255), (17, 14, 2, 2))
            s.set_at((13, 14), (255, 255, 255))
            s.set_at((17, 14), (255, 255, 255))
            # Crystal brooch
            pygame.draw.polygon(s, (124, 236, 255), [(16, 23), (18, 26), (16, 29), (14, 26)])

        elif char_id == "nox":
            _draw_gradient_sky(s, (16, 10, 30), (42, 20, 68), 32)
            # Floating shattered golden crown
            pygame.draw.polygon(s, (242, 198, 84), [(10, 8), (11, 4), (14, 7), (16, 2), (18, 7), (21, 4), (22, 8)])
            s.set_at((16, 5), (204, 114, 255))
            # White royal hair
            pygame.draw.rect(s, (220, 218, 234), (9, 9, 14, 13))
            # Shadowed regal mantle with gold trim
            pygame.draw.polygon(s, (20, 14, 34), [(2, 31), (6, 20), (26, 20), (30, 31)])
            pygame.draw.line(s, (238, 196, 86), (6, 21), (26, 21), 2)
            # Sorrowful pale face
            pygame.draw.rect(s, (214, 206, 224), (12, 11, 8, 9))
            # Glowing violet eyes
            pygame.draw.rect(s, (198, 108, 255), (13, 14, 2, 2))
            pygame.draw.rect(s, (198, 108, 255), (17, 14, 2, 2))
            # Cracked Heart amulet on chest
            pygame.draw.polygon(s, (212, 128, 255), [(16, 23), (19, 26), (16, 30), (13, 26)])
            pygame.draw.line(s, (255, 240, 180), (16, 24), (16, 29), 1)

        elif char_id == "lyra":
            _draw_gradient_sky(s, (56, 44, 62), (112, 82, 92), 32)
            # Warm ethereal halo
            pygame.draw.circle(s, (255, 228, 152), (16, 13), 10, 1)
            # Golden hair
            pygame.draw.polygon(s, (242, 202, 106), [(8, 29), (9, 10), (16, 6), (23, 10), (24, 29)])
            # Warm pale face
            pygame.draw.rect(s, (248, 222, 204), (12, 10, 8, 10))
            pygame.draw.rect(s, (86, 122, 186), (13, 14, 2, 2))
            pygame.draw.rect(s, (86, 122, 186), (17, 14, 2, 2))
            # Ivory gown
            pygame.draw.polygon(s, (242, 238, 232), [(7, 31), (11, 21), (21, 21), (25, 31)])

        # Ornate pixel border
        pygame.draw.rect(s, (224, 188, 108), (0, 0, 32, 32), 1)
        return _upscale(s, (128, 128))

    # ------------------------------------------------------------------
    # BATTLE SPRITES
    # ------------------------------------------------------------------
    def _make_aether_sprite(self, frame: int) -> pygame.Surface:
        s = _px_surface(28, 32)
        bob = frame  # 0 or 1 pixel float
        # Soft shadow
        pygame.draw.ellipse(s, (0, 0, 0, 90), (6, 28, 14, 3))
        # Flowing cloak
        pygame.draw.polygon(
            s, (30, 32, 72), [(7, 27 - bob), (9, 13 - bob), (17, 13 - bob), (20 - frame, 27 - bob)]
        )
        pygame.draw.polygon(
            s, (46, 52, 108), [(9, 26 - bob), (10, 14 - bob), (16, 14 - bob), (18, 26 - bob)]
        )
        # Gold hem trim
        pygame.draw.line(s, (234, 198, 104), (8, 26 - bob), (19 - frame, 26 - bob), 1)
        # Hood
        pygame.draw.polygon(
            s, (40, 44, 92), [(9, 13 - bob), (10, 5 - bob), (14, 3 - bob), (18, 6 - bob), (17, 13 - bob)]
        )
        pygame.draw.rect(s, (14, 13, 28), (11, 7 - bob, 5, 5))
        # Glowing arcane eyes
        s.set_at((12, 9 - bob), (100, 240, 255))
        s.set_at((15, 9 - bob), (100, 240, 255))
        # Arcane staff on right hand
        pygame.draw.line(s, (142, 102, 66), (22, 26 - bob), (22, 8 - bob), 2)
        orb_col = (128, 232, 255) if frame == 0 else (184, 142, 255)
        pygame.draw.circle(s, orb_col, (22, 6 - bob), 3)
        s.set_at((22, 5 - bob), (255, 255, 255))
        return _upscale(s, (70, 80))

    def _make_boss_sprite(self, boss_id: str, frame: int) -> pygame.Surface:
        s = _px_surface(44, 48)
        bob = frame
        # Shadow
        pygame.draw.ellipse(s, (0, 0, 0, 100), (8, 42, 28, 5))

        if boss_id == "arthas":
            # Tattered crimson cape billowing
            pygame.draw.polygon(
                s, (142, 26, 38), [(8 - frame, 41), (13, 17 - bob), (32, 17 - bob), (37 + frame, 41)]
            )
            # Legs & armor greaves
            pygame.draw.rect(s, (56, 58, 72), (15, 31, 5, 11))
            pygame.draw.rect(s, (56, 58, 72), (24, 31, 5, 11))
            # Armored torso & wide pauldrons
            pygame.draw.rect(s, (72, 74, 92), (13, 17 - bob, 18, 15))
            pygame.draw.rect(s, (96, 100, 120), (8, 16 - bob, 8, 7))
            pygame.draw.rect(s, (96, 100, 120), (28, 16 - bob, 8, 7))
            # Horned helmet
            pygame.draw.rect(s, (62, 66, 84), (17, 8 - bob, 10, 9))
            pygame.draw.line(s, (124, 126, 142), (17, 9 - bob), (12, 4 - bob), 2)
            pygame.draw.line(s, (124, 126, 142), (26, 9 - bob), (31, 4 - bob), 2)
            pygame.draw.rect(s, (255, 76, 56), (19, 12 - bob, 2, 1))
            pygame.draw.rect(s, (255, 76, 56), (23, 12 - bob, 2, 1))
            # Huge crimson-flaming greatsword on left side (facing player)
            pygame.draw.line(s, (218, 182, 92), (6, 26 - bob), (13, 26 - bob), 2)
            pygame.draw.polygon(
                s, (186, 194, 212), [(4, 6 - bob), (8, 4 - bob), (10, 26 - bob), (6, 26 - bob)]
            )
            flame_c = (255, 92, 46) if frame == 0 else (255, 162, 62)
            pygame.draw.line(s, flame_c, (4, 8 - bob), (6, 24 - bob), 1)

        elif boss_id == "sylva":
            # Rooted floating vine dress
            pygame.draw.polygon(
                s, (26, 68, 46), [(10, 42 - bob), (15, 18 - bob), (29, 18 - bob), (34, 42 - bob)]
            )
            # Glowing vine tendrils
            pygame.draw.lines(s, (78, 218, 132), False, [(11, 38), (6, 28 + frame), (9, 20)], 2)
            pygame.draw.lines(s, (78, 218, 132), False, [(33, 38), (38, 28 - frame), (35, 20)], 2)
            # Torso & leaf shawl
            pygame.draw.rect(s, (58, 42, 32), (17, 17 - bob, 10, 12))
            pygame.draw.polygon(s, (52, 152, 86), [(12, 22 - bob), (22, 16 - bob), (32, 22 - bob)])
            # Head + antlers
            pygame.draw.rect(s, (192, 220, 198), (18, 10 - bob, 8, 7))
            pygame.draw.lines(s, (96, 64, 42), False, [(18, 10 - bob), (13, 4 - bob), (10, 3 - bob)], 2)
            pygame.draw.lines(s, (96, 64, 42), False, [(25, 10 - bob), (30, 4 - bob), (33, 3 - bob)], 2)
            pygame.draw.rect(s, (96, 255, 168), (19, 13 - bob, 2, 1))
            pygame.draw.rect(s, (96, 255, 168), (23, 13 - bob, 2, 1))
            # Bioluminescent blossoms
            for bx, by in ((11, 5), (32, 5), (8, 28), (36, 28)):
                pygame.draw.circle(s, (140, 255, 196), (bx, by - bob), 2)

        elif boss_id == "ignar":
            # Hulking volcanic fire god
            pygame.draw.polygon(s, (255, 96, 26), [(9, 24 - bob), (14, 4 - bob), (22, 1), (30, 4 - bob), (35, 24 - bob)])
            # Heavy basalt legs
            pygame.draw.rect(s, (46, 36, 40), (13, 31, 7, 11))
            pygame.draw.rect(s, (46, 36, 40), (24, 31, 7, 11))
            # Massive basalt torso + magma cracks
            pygame.draw.rect(s, (54, 42, 46), (10, 15 - bob, 24, 17))
            pygame.draw.line(s, (255, 146, 38), (14, 18 - bob), (22, 28 - bob), 2)
            pygame.draw.line(s, (255, 224, 78), (29, 18 - bob), (22, 28 - bob), 1)
            # Head & molten beard
            pygame.draw.rect(s, (62, 46, 48), (16, 7 - bob, 12, 9))
            pygame.draw.rect(s, (255, 242, 120), (18, 10 - bob, 3, 2))
            pygame.draw.rect(s, (255, 242, 120), (23, 10 - bob, 3, 2))
            # Giant cracked magma hammer
            pygame.draw.line(s, (84, 68, 66), (7, 36 - bob), (7, 12 - bob), 2)
            pygame.draw.rect(s, (64, 48, 52), (2, 7 - bob, 11, 8))
            pygame.draw.line(s, (255, 154, 42), (3, 11 - bob), (11, 11 - bob), 2)

        elif boss_id == "veleria":
            # Levitating Ice Queen with orbiting crystal shards
            pygame.draw.polygon(
                s, (44, 96, 154), [(11, 41 - bob), (16, 17 - bob), (28, 17 - bob), (33, 41 - bob)]
            )
            pygame.draw.polygon(
                s, (148, 222, 250), [(16, 40 - bob), (19, 18 - bob), (25, 18 - bob), (28, 40 - bob)]
            )
            # Floating frost crystals around shoulders
            off = 2 if frame == 0 else -2
            pygame.draw.polygon(s, (142, 238, 255), [(6, 16 + off), (9, 11 + off), (11, 16 + off), (9, 21 + off)])
            pygame.draw.polygon(s, (142, 238, 255), [(33, 16 - off), (36, 11 - off), (38, 16 - off), (36, 21 - off)])
            # Head & tall crystal tiara
            pygame.draw.rect(s, (226, 238, 250), (18, 9 - bob, 8, 8))
            pygame.draw.polygon(s, (172, 244, 255), [(17, 9 - bob), (19, 3 - bob), (22, 7 - bob), (25, 3 - bob), (27, 9 - bob)])
            pygame.draw.rect(s, (78, 214, 255), (19, 12 - bob, 2, 2))
            pygame.draw.rect(s, (78, 214, 255), (23, 12 - bob, 2, 2))
            # Levitating frozen grimoire
            pygame.draw.rect(s, (88, 164, 224), (5, 25 + off, 7, 6))
            pygame.draw.rect(s, (214, 248, 255), (6, 26 + off, 5, 4))

        elif boss_id == "nox":
            # The Eternal King - imposing cosmic silhouette with golden crown & Heart shard
            pygame.draw.polygon(
                s, (20, 12, 36), [(6, 43 - bob), (12, 16 - bob), (32, 16 - bob), (38, 43 - bob)]
            )
            # Starry void lining inside cloak
            pygame.draw.polygon(
                s, (46, 22, 82), [(12, 42 - bob), (16, 19 - bob), (28, 19 - bob), (32, 42 - bob)]
            )
            # Golden royal mantle trim
            pygame.draw.line(s, (242, 198, 86), (11, 17 - bob), (33, 17 - bob), 2)
            pygame.draw.line(s, (242, 198, 86), (22, 18 - bob), (22, 40 - bob), 1)
            # Head + white hair + floating shattered crown
            pygame.draw.rect(s, (220, 216, 236), (17, 9 - bob, 10, 8))
            pygame.draw.polygon(
                s, (248, 206, 88), [(16, 8 - bob), (18, 2 - bob), (22, 6 - bob), (26, 2 - bob), (28, 8 - bob)]
            )
            pygame.draw.rect(s, (204, 114, 255), (19, 12 - bob, 2, 2))
            pygame.draw.rect(s, (204, 114, 255), (23, 12 - bob, 2, 2))
            # Scepter with glowing Heart of Eternity shard
            pygame.draw.line(s, (232, 192, 84), (7, 40 - bob), (7, 13 - bob), 2)
            hc = (212, 128, 255) if frame == 0 else (255, 228, 148)
            pygame.draw.polygon(s, hc, [(7, 6 - bob), (11, 10 - bob), (7, 14 - bob), (3, 10 - bob)])

        return _upscale(s, (132, 144))

    # ------------------------------------------------------------------
    # 5 CHAPTER BATTLE ARENAS (320x180 -> 1280x720)
    # ------------------------------------------------------------------
    def _make_arena(self, chapter: int) -> pygame.Surface:
        w, h = 320, 180
        s = _px_surface(w, h, alpha=False)

        if chapter == 1:
            # Chapter 1: THE FALLEN KINGDOM — Rich Gothic ruins, stained glass, moonlight & embers
            _draw_gradient_sky(s, (16, 10, 30), (78, 28, 46), 118)
            _draw_stars(s, 101, 55, 76, [(255, 210, 190), (200, 180, 220)])
            # Blood moon + soft red halo
            pygame.draw.circle(s, (108, 34, 48), (255, 38), 26)
            pygame.draw.circle(s, (158, 52, 58), (255, 38), 20)
            pygame.draw.circle(s, (226, 94, 86), (255, 38), 15)
            pygame.draw.circle(s, (192, 66, 68), (250, 35), 11)
            # Far distant mountain & spire ridge
            pygame.draw.polygon(s, (22, 14, 30), [(0, 118), (40, 82), (96, 100), (168, 72), (234, 96), (320, 78), (320, 118)])
            # Ruined castle towers with glowing amber/crimson Gothic windows
            for tx, tw, th in ((14, 28, 68), (54, 20, 50), (108, 38, 76), (176, 26, 56), (220, 34, 64), (276, 30, 72)):
                pygame.draw.rect(s, (30, 20, 38), (tx, 118 - th, tw, th))
                pygame.draw.rect(s, (44, 30, 52), (tx + 1, 118 - th, 2, th))
                for bx in range(tx, tx + tw, 6):
                    pygame.draw.rect(s, (30, 20, 38), (bx, 118 - th - 5, 3, 5))
                # Lit Gothic lancet windows
                wx = tx + tw // 2 - 2
                wy = 118 - th + 16
                pygame.draw.rect(s, (214, 98, 56), (wx, wy, 4, 10))
                pygame.draw.rect(s, (255, 198, 96), (wx + 1, wy + 2, 2, 6))
            # Ruined archway silhouettes & tattered crimson banners
            for bx in (42, 148, 266):
                pygame.draw.rect(s, (138, 26, 38), (bx, 72, 9, 26))
                pygame.draw.line(s, (224, 184, 92), (bx + 4, 75), (bx + 4, 88), 1)
                pygame.draw.polygon(s, (30, 20, 38), [(bx, 98), (bx + 4, 92), (bx + 9, 98)])
            # Stone courtyard floor with cracks & warm torch bounce
            pygame.draw.rect(s, (34, 28, 44), (0, 118, w, h - 118))
            pygame.draw.line(s, (112, 64, 78), (0, 118), (w, 118), 2)
            for y in range(124, h, 10):
                pygame.draw.line(s, (48, 40, 60), (0, y), (w, y), 1)
            for x in range(0, w, 24):
                pygame.draw.line(s, (44, 36, 56), (x, 118), (x - 16, h), 1)

        elif chapter == 2:
            # Chapter 2: THE FORGOTTEN FOREST — Volumetric moonbeams, ancient trees, rune monoliths
            _draw_gradient_sky(s, (6, 18, 28), (24, 66, 56), 118)
            _draw_stars(s, 202, 58, 68, [(168, 245, 222), (226, 255, 244)])
            # Emerald moon + soft mist glow
            pygame.draw.circle(s, (34, 96, 82), (76, 34), 26)
            pygame.draw.circle(s, (118, 212, 186), (76, 34), 17)
            pygame.draw.circle(s, (214, 252, 238), (76, 34), 12)
            # Volumetric diagonal moonbeams
            for mx in (62, 140, 218):
                pygame.draw.polygon(s, (22, 62, 54), [(mx, 0), (mx + 22, 0), (mx - 12, 118), (mx - 36, 118)])
            # Layered ancient trees (far + near)
            for tx in range(-12, w + 24, 34):
                pygame.draw.rect(s, (14, 32, 28), (tx, 24, 15, 96))
                pygame.draw.rect(s, (24, 52, 44), (tx + 2, 28, 3, 90))
                pygame.draw.circle(s, (16, 48, 38), (tx + 7, 22), 25)
                pygame.draw.circle(s, (26, 74, 54), (tx + 4, 18), 14)
            # Ancient glowing rune monoliths
            for rx in (92, 236):
                pygame.draw.rect(s, (32, 48, 46), (rx, 86, 12, 32))
                pygame.draw.line(s, (108, 255, 186), (rx + 6, 92), (rx + 6, 110), 2)
                pygame.draw.line(s, (108, 255, 186), (rx + 3, 98), (rx + 9, 98), 1)
            # Hanging luminous vines
            for vx in (24, 72, 134, 198, 248, 294):
                vh = 34 + (vx % 25)
                pygame.draw.line(s, (56, 158, 102), (vx, 0), (vx + 3, vh), 1)
                pygame.draw.circle(s, (132, 255, 192), (vx + 3, vh), 2)
            # Mossy forest floor + glowing mushrooms
            pygame.draw.rect(s, (16, 38, 32), (0, 118, w, h - 118))
            pygame.draw.line(s, (62, 148, 104), (0, 118), (w, 118), 2)
            for x in range(6, w, 18):
                pygame.draw.ellipse(s, (30, 74, 54), (x, 124 + (x % 36), 14, 5))
            for mx, my in ((28, 146), (118, 132), (240, 154), (296, 136)):
                pygame.draw.rect(s, (176, 222, 196), (mx, my, 2, 4))
                pygame.draw.ellipse(s, (96, 245, 178), (mx - 3, my - 3, 8, 4))

        elif chapter == 3:
            # Chapter 3: THE ASHEN CITY — Volcanic sky, hanging chains, forge towers, molten rivers
            _draw_gradient_sky(s, (22, 8, 14), (112, 40, 18), 114)
            # Volcanic glow horizon
            pygame.draw.ellipse(s, (162, 54, 22), (40, 78, 240, 62))
            # Hanging iron forge chains from top
            for cx in (46, 166, 274):
                for cy in range(0, 66, 6):
                    pygame.draw.rect(s, (42, 30, 34), (cx, cy, 3, 4), 1)
            # Charred volcanic city towers + glowing furnace slits
            for tx, tw, th in ((10, 32, 72), (62, 24, 56), (122, 42, 80), (190, 28, 60), (242, 38, 74)):
                pygame.draw.rect(s, (32, 20, 24), (tx, 114 - th, tw, th))
                pygame.draw.rect(s, (56, 32, 28), (tx + 1, 114 - th, 2, th))
                pygame.draw.rect(s, (255, 118, 32), (tx + tw // 2 - 3, 114 - th + 14, 6, 10))
                pygame.draw.rect(s, (255, 224, 96), (tx + tw // 2 - 1, 114 - th + 16, 2, 6))
            # Molten lava river behind basalt bridge
            pygame.draw.rect(s, (228, 76, 22), (0, 110, w, 14))
            for lx in range(0, w, 20):
                pygame.draw.line(s, (255, 208, 72), (lx, 115), (lx + 11, 115), 2)
                pygame.draw.line(s, (255, 138, 36), (lx + 6, 119), (lx + 16, 119), 1)
            # Basalt forge bridge with magma veins
            pygame.draw.rect(s, (38, 28, 30), (0, 122, w, h - 122))
            pygame.draw.line(s, (255, 136, 42), (0, 122), (w, 122), 2)
            for x in range(10, w, 32):
                pygame.draw.line(s, (255, 108, 34), (x, 126), (x + 12, 146), 1)
                pygame.draw.line(s, (62, 44, 46), (x, 122), (x, h), 1)

        elif chapter == 4:
            # Chapter 4: THE FROZEN ARCHIVE — Glacial light rays, crystal chandeliers, frozen tomes
            _draw_gradient_sky(s, (8, 18, 42), (28, 66, 112), 120)
            # Faint arcane frost circle in background wall
            pygame.draw.circle(s, (54, 118, 174), (160, 62), 42, 1)
            pygame.draw.circle(s, (86, 174, 224), (160, 62), 28, 1)
            # Towering frozen bookshelves
            for bx in range(12, w - 12, 46):
                pygame.draw.rect(s, (18, 38, 70), (bx, 10, 32, 110))
                for sy in range(22, 112, 14):
                    pygame.draw.line(s, (92, 178, 228), (bx + 2, sy), (bx + 30, sy), 1)
                    for book_x in range(bx + 3, bx + 28, 4):
                        bcol = (64, 122, 178) if (book_x + sy) % 8 == 0 else (134, 212, 246)
                        pygame.draw.rect(s, bcol, (book_x, sy - 9, 3, 9))
            # Ceiling icicle stalactites
            for ix in range(8, w, 18):
                ih = 8 + (ix * 7) % 14
                pygame.draw.polygon(s, (162, 232, 255), [(ix, 0), (ix + 6, 0), (ix + 3, ih)])
            # Translucent ice pillars with specular highlights
            for px in (4, 152, 300):
                pygame.draw.rect(s, (96, 186, 234), (px, 0, 14, 122))
                pygame.draw.line(s, (224, 250, 255), (px + 3, 0), (px + 3, 122), 2)
            # Reflective glacier floor
            pygame.draw.rect(s, (30, 68, 108), (0, 120, w, h - 120))
            pygame.draw.line(s, (168, 236, 255), (0, 120), (w, 120), 2)
            for y in range(125, h, 11):
                pygame.draw.line(s, (66, 134, 188), (0, y), (w, y), 1)
            for rx in range(20, w, 50):
                pygame.draw.polygon(s, (132, 218, 252), [(rx, 134), (rx + 18, 128), (rx + 28, 138), (rx + 10, 142)])

        else:
            # Chapter 5: THE THRONE OF NOTHINGNESS — Cosmic rift, floating shards, shattered Heart
            _draw_gradient_sky(s, (6, 4, 16), (38, 14, 66), 122)
            _draw_stars(s, 505, 110, 118, [(255, 236, 178), (196, 142, 255), (146, 224, 255)])
            # Vertical Heart light pillar
            pygame.draw.rect(s, (46, 22, 82), (144, 0, 32, 120))
            pygame.draw.rect(s, (72, 34, 118), (152, 0, 16, 120))
            # Cosmic nebula rings
            pygame.draw.ellipse(s, (62, 24, 98), (36, 14, 248, 52), 2)
            pygame.draw.ellipse(s, (108, 50, 158), (70, 24, 180, 34), 1)
            # Floating obsidian shard islands
            for ix, iy, iw in ((42, 74, 26), (254, 66, 28), (88, 92, 18), (222, 88, 20)):
                pygame.draw.polygon(s, (24, 16, 40), [(ix, iy), (ix + iw, iy), (ix + iw // 2, iy + 14)])
                pygame.draw.line(s, (166, 108, 232), (ix, iy), (ix + iw, iy), 1)
            # Shattered giant Heart of Eternity floating in center sky
            cx, cy = 160, 56
            pygame.draw.circle(s, (86, 40, 138), (cx, cy), 28)
            pygame.draw.polygon(s, (192, 114, 255), [(cx, cy - 22), (cx + 16, cy), (cx, cy + 22), (cx - 16, cy)])
            pygame.draw.polygon(s, (255, 228, 152), [(cx, cy - 14), (cx + 9, cy), (cx, cy + 14), (cx - 9, cy)])
            pygame.draw.line(s, (14, 6, 26), (cx - 6, cy - 10), (cx + 7, cy + 12), 2)
            # Floating obsidian dais & throne silhouette
            pygame.draw.rect(s, (20, 14, 34), (146, 84, 28, 36))
            pygame.draw.rect(s, (224, 184, 92), (146, 84, 28, 36), 1)
            pygame.draw.polygon(s, (22, 16, 40), [(0, 120), (w, 120), (w, h), (0, h)])
            for x in range(0, w, 28):
                pygame.draw.line(s, (84, 52, 132), (x, 120), (x + (x - 160) // 4, h), 1)
            pygame.draw.line(s, (236, 194, 98), (0, 120), (w, 120), 2)

        return _upscale(s, (SCREEN_W, SCREEN_H))

    # ------------------------------------------------------------------
    # CINEMATIC SCENES: TITLE, PROLOGUE, 5 FLASHBACKS, 2 ENDINGS
    # ------------------------------------------------------------------
    def _make_title_scene(self) -> pygame.Surface:
        w, h = 320, 180
        s = _px_surface(w, h, alpha=False)
        _draw_gradient_sky(s, (10, 8, 24), (42, 22, 68), 130)
        _draw_stars(s, 777, 110, 122, [(255, 240, 196), (170, 224, 255), (212, 152, 255)])
        # Distant silhouette of the shattered ancient capital & 5 guardian spires
        for idx, (tx, th) in enumerate([(30, 52), (82, 68), (154, 88), (226, 68), (278, 52)]):
            pygame.draw.polygon(s, (18, 14, 34), [(tx, 130), (tx + 8, 130 - th), (tx + 16, 130)])
        # Radiant Heart of Eternity above central spire
        cx, cy = 162, 54
        for r, col in ((26, (76, 44, 122)), (18, (132, 82, 206)), (11, (224, 168, 255))):
            pygame.draw.circle(s, col, (cx, cy), r)
        pygame.draw.polygon(s, (255, 236, 164), [(cx, cy - 14), (cx + 10, cy), (cx, cy + 14), (cx - 10, cy)])
        # Foreground cliff with Aether silhouette
        pygame.draw.polygon(s, (12, 10, 22), [(0, 180), (0, 134), (96, 126), (168, 142), (320, 132), (320, 180)])
        # Aether standing on cliff gazing at the Heart
        pygame.draw.polygon(s, (26, 28, 62), [(56, 128), (61, 104), (67, 104), (72, 128)])
        pygame.draw.circle(s, (36, 40, 84), (64, 101), 4)
        pygame.draw.line(s, (150, 110, 70), (74, 128), (76, 98), 1)
        pygame.draw.circle(s, (118, 240, 255), (76, 96), 2)
        return _upscale(s, (SCREEN_W, SCREEN_H))

    def _make_prologue_scene(self) -> pygame.Surface:
        w, h = 320, 180
        s = _px_surface(w, h, alpha=False)
        _draw_gradient_sky(s, (18, 14, 38), (74, 46, 96), 130)
        _draw_stars(s, 999, 80, 110, [(255, 238, 184), (192, 228, 255)])
        # Radiant Heart shattering into 5 beams
        cx, cy = 160, 68
        beam_cols = [(255, 92, 72), (92, 234, 148), (255, 164, 52), (112, 228, 255), (206, 122, 255)]
        angles = [-2.5, -1.9, -1.25, -0.65, -0.15]
        for ang, col in zip(angles, beam_cols):
            ex = int(cx + math.cos(ang) * 140)
            ey = int(cy + math.sin(ang) * 100)
            pygame.draw.line(s, col, (cx, cy), (ex, ey), 3)
            pygame.draw.circle(s, (255, 255, 255), (int(cx + math.cos(ang) * 48), int(cy + math.sin(ang) * 36)), 3)
        pygame.draw.polygon(s, (255, 242, 184), [(cx, cy - 16), (cx + 12, cy), (cx, cy + 16), (cx - 12, cy)])
        # Ruined horizon
        pygame.draw.rect(s, (16, 12, 26), (0, 130, w, 50))
        return _upscale(s, (SCREEN_W, SCREEN_H))

    def _make_flashback_scene(self, chapter: int) -> pygame.Surface:
        """Draw a bespoke emotional pixel-art memory scene for each defeated boss."""
        w, h = 320, 180
        s = _px_surface(w, h, alpha=False)

        if chapter == 1:
            # ARTHAS MEMORY: Kneeling before his family's gravestones beneath burning walls
            _draw_gradient_sky(s, (34, 16, 22), (112, 44, 34), 116)
            # Burning kingdom silhouette on left
            pygame.draw.rect(s, (26, 16, 24), (16, 54, 48, 64))
            pygame.draw.polygon(s, (255, 118, 42), [(22, 54), (34, 30), (46, 54)])
            pygame.draw.polygon(s, (255, 198, 76), [(28, 54), (36, 38), (44, 54)])
            # Hill & two small family gravestones
            pygame.draw.polygon(s, (30, 22, 28), [(0, 180), (0, 118), (160, 108), (320, 124), (320, 180)])
            for gx, gh in ((204, 24), (226, 18)):
                pygame.draw.rect(s, (132, 124, 134), (gx, 114 - gh, 12, gh))
                pygame.draw.rect(s, (168, 160, 170), (gx + 2, 114 - gh + 2, 8, 2))
            # Arthas kneeling with head bowed, sword planted in earth
            pygame.draw.polygon(s, (124, 28, 36), [(148, 114), (156, 86), (170, 88), (176, 114)])
            pygame.draw.rect(s, (74, 76, 92), (156, 82, 12, 14))
            pygame.draw.circle(s, (86, 88, 104), (166, 80), 5)
            pygame.draw.line(s, (206, 212, 224), (178, 76), (178, 115), 2)
            pygame.draw.line(s, (226, 186, 86), (173, 84), (183, 84), 2)

        elif chapter == 2:
            # SYLVA MEMORY: Merging her human form into the great spirit tree while forest burns
            _draw_gradient_sky(s, (24, 24, 36), (76, 52, 34), 120)
            # Distant fire glow on right edge
            pygame.draw.circle(s, (214, 88, 34), (288, 114), 34)
            # Massive ancient spirit tree center-left
            pygame.draw.rect(s, (56, 40, 30), (118, 20, 44, 110))
            pygame.draw.circle(s, (34, 96, 62), (140, 24), 52)
            # Glowing emerald energy wrapping Sylva as she becomes part of the tree
            pygame.draw.circle(s, (88, 232, 152), (140, 84), 22, 2)
            pygame.draw.polygon(s, (204, 236, 216), [(134, 104), (138, 76), (143, 76), (147, 104)])
            pygame.draw.circle(s, (222, 244, 230), (140, 72), 4)
            pygame.draw.rect(s, (22, 46, 36), (0, 120, w, 60))

        elif chapter == 3:
            # IGNAR MEMORY: Shattering his war blueprint on the anvil before Nox's royal guards
            _draw_gradient_sky(s, (34, 18, 18), (82, 34, 22), 122)
            # Grand forge arches
            for ax in (30, 120, 210):
                pygame.draw.rect(s, (46, 28, 28), (ax, 18, 16, 104))
            # Anvil with sparks
            pygame.draw.rect(s, (74, 68, 74), (118, 104, 34, 16))
            for sx, sy in ((128, 92), (138, 86), (146, 94), (122, 88)):
                pygame.draw.circle(s, (255, 222, 92), (sx, sy), 2)
            # Ignar standing tall with raised hammer
            pygame.draw.rect(s, (66, 48, 50), (90, 74, 22, 46))
            pygame.draw.circle(s, (255, 146, 42), (101, 66), 8)
            # Nox silhouette + royal spears pointing from right
            pygame.draw.polygon(s, (20, 14, 30), [(228, 120), (236, 66), (250, 66), (258, 120)])
            pygame.draw.polygon(s, (242, 198, 86), [(238, 64), (243, 56), (248, 64)])
            for sy in (84, 92, 100):
                pygame.draw.line(s, (198, 206, 224), (170, sy), (224, sy + 6), 2)
            pygame.draw.rect(s, (34, 24, 26), (0, 120, w, 60))

        elif chapter == 4:
            # VELERIA MEMORY: Discovering the forbidden scroll & freezing the Grand Archive
            _draw_gradient_sky(s, (14, 24, 48), (36, 76, 118), 122)
            # Shelves turning to crystalline ice from center outward
            for bx in (24, 72, 220, 268):
                pygame.draw.rect(s, (32, 62, 102), (bx, 22, 28, 100))
            # Floating golden truth scroll emitting blinding light
            pygame.draw.circle(s, (148, 232, 255), (160, 64), 26)
            pygame.draw.rect(s, (248, 232, 178), (150, 56, 20, 16))
            # Veleria raising hands as frost waves radiate
            pygame.draw.polygon(s, (72, 146, 208), [(150, 120), (156, 86), (164, 86), (170, 120)])
            pygame.draw.circle(s, (226, 242, 255), (160, 82), 5)
            pygame.draw.circle(s, (176, 244, 255), (160, 90), 46, 2)
            pygame.draw.rect(s, (26, 56, 94), (0, 120, w, 60))

        else:
            # NOX & AETHER MEMORY: Nox weeping beside Lyra while young Aether & Nox forge the Heart
            _draw_gradient_sky(s, (26, 18, 42), (68, 42, 74), 122)
            # Tall gothic window with moonlight
            pygame.draw.rect(s, (124, 148, 198), (138, 18, 44, 68))
            pygame.draw.line(s, (32, 24, 48), (160, 18), (160, 86), 2)
            # Resting pedestal with Lyra
            pygame.draw.rect(s, (92, 82, 104), (56, 102, 72, 18))
            pygame.draw.rect(s, (244, 236, 228), (64, 96, 54, 8))
            pygame.draw.circle(s, (244, 204, 112), (72, 95), 5)
            # Nox kneeling beside Lyra reaching out
            pygame.draw.polygon(s, (34, 22, 54), [(126, 120), (134, 82), (148, 82), (154, 120)])
            pygame.draw.circle(s, (224, 220, 238), (140, 77), 5)
            # Young Aether standing beside Nox holding the glowing newly forged Heart
            pygame.draw.polygon(s, (46, 54, 108), [(188, 120), (194, 78), (208, 78), (214, 120)])
            pygame.draw.circle(s, (214, 222, 238), (201, 73), 5)
            # Radiant Heart floating between Nox and Aether
            pygame.draw.circle(s, (212, 146, 255), (171, 74), 14)
            pygame.draw.polygon(s, (255, 242, 178), [(171, 64), (178, 74), (171, 84), (164, 74)])
            pygame.draw.rect(s, (26, 18, 36), (0, 120, w, 60))

        # Subtle memory vignette tint border
        pygame.draw.rect(s, (224, 196, 134), (4, 4, w - 8, h - 8), 1)
        return _upscale(s, (SCREEN_W, SCREEN_H))

    def _make_ending_scene(self, ending_id: int) -> pygame.Surface:
        w, h = 320, 180
        s = _px_surface(w, h, alpha=False)

        if ending_id == 1:
            # ENDING 1: THE NEW DAWN — Golden sunrise, freed souls ascending, healing green hills
            _draw_gradient_sky(s, (58, 92, 152), (248, 182, 112), 124)
            # Rising golden sun
            pygame.draw.circle(s, (255, 238, 168), (160, 116), 34)
            pygame.draw.circle(s, (255, 252, 224), (160, 116), 22)
            # Rolling green hills
            pygame.draw.ellipse(s, (46, 106, 68), (-40, 112, 220, 90))
            pygame.draw.ellipse(s, (34, 86, 58), (130, 116, 230, 90))
            # Freed golden souls rising peacefully into the sky
            rng = random.Random(1001)
            for _ in range(42):
                sx = rng.randint(30, 290)
                sy = rng.randint(12, 114)
                pygame.draw.circle(s, (255, 246, 196), (sx, sy), 2)
                pygame.draw.line(s, (255, 228, 148), (sx, sy + 2), (sx, sy + 7), 1)
            # Aether standing peacefully on hill looking at the dawn
            pygame.draw.polygon(s, (38, 46, 92), ([(72, 138), (77, 112), (83, 112), (88, 138)]))
            pygame.draw.circle(s, (214, 222, 238), (80, 108), 4)
        else:
            # ENDING 2: THE ETERNAL KINGDOM — Frozen violet-gold throne, Aether becomes the next Nox
            _draw_gradient_sky(s, (14, 8, 28), (58, 26, 94), 126)
            _draw_stars(s, 2002, 85, 112, [(255, 226, 148), (206, 138, 255)])
            # Restored blinding Heart of Eternity suspended above throne
            cx, cy = 160, 44
            for r, col in ((28, (96, 48, 152)), (18, (182, 114, 255)), (10, (255, 240, 178))):
                pygame.draw.circle(s, col, (cx, cy), r)
            # Tall throne & steps
            pygame.draw.rect(s, (28, 18, 46), (138, 76, 44, 56))
            pygame.draw.rect(s, (224, 184, 86), (138, 76, 44, 56), 2)
            # Aether seated on throne, glowing violet eyes like Nox
            pygame.draw.polygon(s, (32, 34, 78), [(148, 128), (153, 96), (167, 96), (172, 128)])
            pygame.draw.circle(s, (46, 50, 98), (160, 92), 6)
            s.set_at((158, 92), (218, 118, 255))
            s.set_at((162, 92), (218, 118, 255))
            # Frozen stairs
            pygame.draw.rect(s, (32, 22, 52), (0, 128, w, 52))
            for y in range(134, 180, 10):
                pygame.draw.line(s, (112, 78, 166), (40, y), (280, y), 2)

        return _upscale(s, (SCREEN_W, SCREEN_H))

    # ------------------------------------------------------------------
    # DYNAMIC HEART OF ETERNITY ICON (0..5 fragments)
    # ------------------------------------------------------------------
    @staticmethod
    def draw_heart_of_eternity(
        target: pygame.Surface, center: Tuple[int, int], fragments: int, pulse: float, radius: int = 34
    ) -> None:
        cx, cy = center
        frag_colors = [
            (255, 98, 66),   # Ch1 Fire
            (96, 232, 146),  # Ch2 Nature/Ice
            (255, 226, 86),  # Ch3 Thunder
            (112, 228, 255), # Ch4 Ice Shield
            (204, 118, 255), # Ch5 Eternity
        ]
        # Outer aura
        if fragments > 0:
            aura_r = int(radius + 6 + math.sin(pulse * 4.0) * 3)
            aura = pygame.Surface((aura_r * 2 + 4, aura_r * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(aura, (196, 132, 255, 42 + fragments * 12), (aura_r + 2, aura_r + 2), aura_r)
            target.blit(aura, (cx - aura_r - 2, cy - aura_r - 2))

        # 5 crystal petals forming the Heart
        for i in range(5):
            ang = -math.pi / 2 + i * (2 * math.pi / 5)
            px = cx + math.cos(ang) * radius * 0.62
            py = cy + math.sin(ang) * radius * 0.62
            pts = [
                (cx, cy),
                (cx + math.cos(ang - 0.36) * radius * 0.55, cy + math.sin(ang - 0.36) * radius * 0.55),
                (px + math.cos(ang) * radius * 0.42, py + math.sin(ang) * radius * 0.42),
                (cx + math.cos(ang + 0.36) * radius * 0.55, cy + math.sin(ang + 0.36) * radius * 0.55),
            ]
            if i < fragments:
                pygame.draw.polygon(target, frag_colors[i], pts)
                pygame.draw.polygon(target, (255, 248, 230), pts, 2)
            else:
                pygame.draw.polygon(target, (34, 30, 52), pts)
                pygame.draw.polygon(target, (84, 76, 118), pts, 1)

        # Core diamond
        core_col = (255, 242, 186) if fragments >= 5 else (150, 142, 198)
        pygame.draw.circle(target, core_col, (cx, cy), max(5, radius // 4))
