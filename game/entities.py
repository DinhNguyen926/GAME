"""Deep Combat Entities: Aether (Combo/Overdrive/Dash), Minions, 3-Phase Bosses,
Elemental Reactions (Melt/Superconduct/Overload), Stagger Break, and Auto-Aim Projectiles."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import pygame

from .config import (
    ARENA_BOTTOM,
    ARENA_LEFT,
    ARENA_RIGHT,
    ARENA_TOP,
    C_ARCANE,
    C_CRIMSON,
    C_CYAN,
    C_FIRE,
    C_GOLD,
    C_GREEN,
    C_ICE,
    C_PURPLE,
    C_SHIELD,
    C_THUNDER,
    SPELLS,
)


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    color: Tuple[int, int, int]
    size: float
    life: float
    max_life: float
    gravity: float = 0.0

    def update(self, dt: float) -> bool:
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy += self.gravity * dt
        self.life -= dt
        return self.life > 0

    def draw(self, surface: pygame.Surface) -> None:
        ratio = max(0.0, self.life / self.max_life)
        r = max(1, int(self.size * ratio))
        pygame.draw.rect(surface, self.color, (int(self.x - r), int(self.y - r), r * 2, r * 2))


@dataclass
class FloatingText:
    x: float
    y: float
    text: str
    color: Tuple[int, int, int]
    life: float = 0.95
    vy: float = -48.0
    big: bool = False

    def update(self, dt: float) -> bool:
        self.y += self.vy * dt
        self.life -= dt
        return self.life > 0


@dataclass
class LightningEffect:
    points: List[Tuple[int, int]]
    color: Tuple[int, int, int] = (255, 224, 72)
    life: float = 0.28
    max_life: float = 0.28

    def update(self, dt: float) -> bool:
        self.life -= dt
        return self.life > 0

    def draw(self, surface: pygame.Surface) -> None:
        if len(self.points) < 2:
            return
        w_outer = max(2, int(9 * (self.life / self.max_life)))
        pygame.draw.lines(surface, self.color, False, self.points, w_outer)
        pygame.draw.lines(surface, (255, 255, 245), False, self.points, max(1, w_outer // 3))


@dataclass
class CastRingEffect:
    """Expanding arcane cast/shockwave ring when casting spells or triggering elemental reactions."""
    x: float
    y: float
    color: Tuple[int, int, int]
    start_r: float
    end_r: float
    life: float = 0.28
    max_life: float = 0.28

    def update(self, dt: float) -> bool:
        self.life -= dt
        return self.life > 0

    def draw(self, surface: pygame.Surface) -> None:
        t = 1.0 - max(0.0, self.life / self.max_life)
        r = int(self.start_r + (self.end_r - self.start_r) * t)
        w = max(1, int(4 * (1.0 - t)))
        if r > 2:
            pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), r, w)


@dataclass
class TelegraphZone:
    """Telegraphed hazard zone (frost laser, void pillar, falling sword, lava burst)."""
    kind: str  # "beam_h", "pillar_v", "circle"
    x: float
    y: float
    w: float
    h: float
    warn_time: float
    active_time: float
    color: Tuple[int, int, int]
    damage: int = 18
    elapsed: float = 0.0
    hit_done: bool = False

    @property
    def is_active(self) -> bool:
        return self.elapsed >= self.warn_time

    def update(self, dt: float) -> bool:
        self.elapsed += dt
        return self.elapsed < self.warn_time + self.active_time

    def hits_point(self, px: float, py: float, radius: float) -> bool:
        if not self.is_active:
            return False
        if self.kind == "circle":
            return math.hypot(px - self.x, py - self.y) <= self.w + radius
        rect = pygame.Rect(int(self.x - self.w / 2), int(self.y - self.h / 2), int(self.w), int(self.h))
        return rect.inflate(int(radius * 2), int(radius * 2)).collidepoint(int(px), int(py))

    def draw(self, surface: pygame.Surface) -> None:
        if not self.is_active:
            ratio = self.elapsed / max(0.01, self.warn_time)
            alpha = int(50 + 135 * ratio)
            if self.kind == "circle":
                r = int(self.w)
                tmp = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
                pygame.draw.circle(tmp, (*self.color, alpha), (r + 2, r + 2), r, 2)
                pygame.draw.circle(tmp, (*self.color, alpha // 2), (r + 2, r + 2), int(r * ratio))
                surface.blit(tmp, (int(self.x - r - 2), int(self.y - r - 2)))
            else:
                tmp = pygame.Surface((int(self.w), int(self.h)), pygame.SRCALPHA)
                tmp.fill((*self.color, alpha // 2))
                pygame.draw.rect(tmp, (*self.color, 225), (0, 0, int(self.w), int(self.h)), 2)
                surface.blit(tmp, (int(self.x - self.w / 2), int(self.y - self.h / 2)))
        else:
            if self.kind == "circle":
                r = int(self.w)
                pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), r)
                pygame.draw.circle(surface, (255, 255, 255), (int(self.x), int(self.y)), max(4, r // 2))
            else:
                rect = pygame.Rect(int(self.x - self.w / 2), int(self.y - self.h / 2), int(self.w), int(self.h))
                pygame.draw.rect(surface, self.color, rect)
                inner = rect.inflate(
                    -int(rect.w * 0.45) if rect.w > 18 else 0,
                    -int(rect.h * 0.45) if rect.h > 18 else 0,
                )
                pygame.draw.rect(surface, (255, 255, 255), inner)


@dataclass
class Projectile:
    x: float
    y: float
    vx: float
    vy: float
    radius: float
    damage: int
    owner: str  # "player" or "boss"
    kind: str   # "arcane", "fireball", "ice", "reflected", "sword", "thorn", "spore", "lava", "frost", "void", "minion"
    color: Tuple[int, int, int]
    life: float = 4.5
    homing: float = 0.0
    element: str = "arcane"  # "arcane", "fire", "ice", "thunder", "shield"
    slow_boss: bool = False
    destructible: bool = True

    def update(self, dt: float, target_pos: Optional[Tuple[float, float]] = None, slow_factor: float = 1.0) -> bool:
        if self.homing > 0 and target_pos is not None:
            tx, ty = target_pos
            desired_x = tx - self.x
            desired_y = ty - self.y
            d = math.hypot(desired_x, desired_y)
            if d > 1:
                spd = math.hypot(self.vx, self.vy)
                desired_vx = (desired_x / d) * spd
                desired_vy = (desired_y / d) * spd
                blend = min(1.0, self.homing * dt)
                self.vx += (desired_vx - self.vx) * blend
                self.vy += (desired_vy - self.vy) * blend
                # Re-normalize speed so homing bolts stay razor fast
                cur_spd = max(1.0, math.hypot(self.vx, self.vy))
                self.vx = (self.vx / cur_spd) * spd
                self.vy = (self.vy / cur_spd) * spd

        self.x += self.vx * dt * slow_factor
        self.y += self.vy * dt * slow_factor
        self.life -= dt
        margin = 90
        in_bounds = -margin <= self.x <= 1280 + margin and -margin <= self.y <= 720 + margin
        return self.life > 0 and in_bounds

    def draw(self, surface: pygame.Surface, uxui=None) -> None:
        ix, iy = int(self.x), int(self.y)
        r = int(self.radius)
        # Soft pre-cached radial bloom halo + comet motion streak
        if uxui is not None:
            glow_r = r + 14 if self.kind == "fireball" else r + 9
            glow = uxui.get_glow(self.color, glow_r, 95 if self.owner == "player" else 78)
            surface.blit(glow, (ix - glow.get_width() // 2, iy - glow.get_height() // 2))

        spd = math.hypot(self.vx, self.vy)
        if spd > 10:
            tx = ix - int((self.vx / spd) * (r + 14))
            ty = iy - int((self.vy / spd) * (r + 14))
            pygame.draw.line(surface, self.color, (ix, iy), (tx, ty), max(2, r // 2))

        if self.kind == "fireball":
            pygame.draw.circle(surface, (255, 84, 32), (ix, iy), r + 3)
            pygame.draw.circle(surface, (255, 174, 52), (ix, iy), r)
            pygame.draw.circle(surface, (255, 248, 196), (ix, iy), max(3, r // 2))
        elif self.kind == "ice":
            ang = math.atan2(self.vy, self.vx)
            tip = (ix + math.cos(ang) * (r + 10), iy + math.sin(ang) * (r + 10))
            left = (ix + math.cos(ang + 2.4) * (r + 2), iy + math.sin(ang + 2.4) * (r + 2))
            right = (ix + math.cos(ang - 2.4) * (r + 2), iy + math.sin(ang - 2.4) * (r + 2))
            pygame.draw.polygon(surface, C_ICE, [tip, left, right])
            pygame.draw.polygon(surface, (255, 255, 255), [tip, left, right], 1)
        elif self.kind == "sword":
            ang = math.atan2(self.vy, self.vx)
            pts = [
                (ix + math.cos(ang) * (r + 13), iy + math.sin(ang) * (r + 13)),
                (ix + math.cos(ang + 1.4) * (r + 4), iy + math.sin(ang + 1.4) * (r + 4)),
                (ix + math.cos(ang - 1.4) * (r + 4), iy + math.sin(ang - 1.4) * (r + 4)),
            ]
            pygame.draw.polygon(surface, self.color, pts)
            pygame.draw.polygon(surface, (255, 230, 190), pts, 2)
        else:
            pygame.draw.circle(surface, self.color, (ix, iy), r + 1)
            pygame.draw.circle(surface, (255, 255, 255), (ix, iy), max(2, r // 2))


@dataclass
class EssencePickup:
    x: float
    y: float
    kind: str  # "hp", "mana", or "memory" (Aether Memory Shard side quest!)
    life: float = 9.0

    def update(self, dt: float) -> bool:
        self.life -= dt
        return self.life > 0

    def draw(self, surface: pygame.Surface, t: float) -> None:
        bob = int(math.sin(t * 6.0) * 4)
        col = C_GOLD if self.kind == "memory" else ((102, 245, 146) if self.kind == "hp" else (112, 224, 255))
        cx, cy = int(self.x), int(self.y) + bob
        r_ring = 16 if self.kind == "memory" else 11
        pygame.draw.circle(surface, col, (cx, cy), r_ring, 2)
        pygame.draw.polygon(surface, col, [(cx, cy - 10), (cx + 9, cy), (cx, cy + 10), (cx - 9, cy)])
        pygame.draw.circle(surface, (255, 255, 255), (cx, cy), 4)


class MinionEntity:
    """Chapter-themed summoned mob/minion for deeper combat & auto-aim target priority."""

    MINION_SPECS = {
        1: ("U Hồn Kỵ Sĩ", 78, (238, 78, 72), 95.0, 2.25),
        2: ("Tinh Linh Gai", 92, (92, 236, 148), 105.0, 2.10),
        3: ("Hỏa Hồn", 110, (255, 134, 42), 115.0, 2.00),
        4: ("Tinh Thể Băng", 125, (118, 228, 255), 100.0, 1.90),
        5: ("Mảnh Hư Vô", 145, (206, 122, 255), 120.0, 1.80),
    }

    def __init__(self, chapter: int, x: float, y: float) -> None:
        name, hp, color, spd, fire_cd = self.MINION_SPECS[chapter]
        self.chapter = chapter
        self.name = name
        self.x = x
        self.y = y
        self.max_hp = float(hp)
        self.hp = float(hp)
        self.color = color
        self.speed = spd
        self.fire_cd = fire_cd
        self.fire_timer = random.uniform(0.9, fire_cd)
        self.radius = 22.0
        self.anim_t = random.uniform(0, 6.28)
        self.hit_flash = 0.0
        self.slow_timer = 0.0
        self.freeze_timer = 0.0  # Solid freeze from upgraded Ice Arrow!
        self.burn_timer = 0.0
        self.orbit_dir = random.choice((-1.0, 1.0))

    def update(self, dt: float, player: "PlayerAether", projectiles: List[Projectile]) -> bool:
        self.anim_t += dt
        if self.hit_flash > 0:
            self.hit_flash = max(0.0, self.hit_flash - dt)
        if self.slow_timer > 0:
            self.slow_timer = max(0.0, self.slow_timer - dt)
        if self.burn_timer > 0:
            self.burn_timer = max(0.0, self.burn_timer - dt)
            self.hp -= 12.0 * dt  # Burn DoT
        if self.freeze_timer > 0:
            self.freeze_timer = max(0.0, self.freeze_timer - dt)
            return self.hp > 0  # Completely frozen solid — cannot move or shoot!

        spd_mult = 0.55 if self.slow_timer > 0 else 1.0
        # Flank & maintain mid-range pressure around Aether
        dx = player.x - self.x
        dy = player.y - self.y
        dist = max(1.0, math.hypot(dx, dy))
        nx, ny = dx / dist, dy / dist
        # Move closer if far, strafe/orbit at mid-range
        radial = 1.0 if dist > 300 else (-0.5 if dist < 170 else 0.1)
        tx = nx * radial + (-ny * self.orbit_dir) * 0.72
        ty = ny * radial + (nx * self.orbit_dir) * 0.72
        tl = max(0.01, math.hypot(tx, ty))
        self.x += (tx / tl) * self.speed * spd_mult * dt
        self.y += (ty / tl) * self.speed * spd_mult * dt
        self.x = max(ARENA_LEFT + 36, min(ARENA_RIGHT - 36, self.x))
        self.y = max(ARENA_TOP + 36, min(ARENA_BOTTOM - 36, self.y))

        # Shoot aimed minion bolt at Aether
        self.fire_timer -= dt * spd_mult
        if self.fire_timer <= 0:
            self.fire_timer = self.fire_cd
            ang = math.atan2(player.y - self.y, player.x - self.x)
            b_spd = 215 + self.chapter * 12
            projectiles.append(
                Projectile(
                    self.x, self.y, math.cos(ang) * b_spd, math.sin(ang) * b_spd,
                    7, 8 + self.chapter, "boss", "minion", self.color, life=4.2
                )
            )
        return self.hp > 0

    def draw(self, surface: pygame.Surface, uxui=None) -> None:
        bob = int(math.sin(self.anim_t * 6.0) * 4)
        cx, cy = int(self.x), int(self.y) + bob
        col = (255, 255, 255) if self.hit_flash > 0 else self.color

        # Ground shadow + soft elemental glow behind real animated pixel minion
        pygame.draw.ellipse(surface, (10, 6, 18), (cx - 18, cy + 20, 36, 9))
        if uxui is not None:
            glow = uxui.get_glow(self.color, 34, 72)
            surface.blit(glow, (cx - glow.get_width() // 2, cy - glow.get_height() // 2))
            spr = uxui.get_minion_frame(self.chapter, self.anim_t)
        else:
            spr = None

        if spr is not None:
            sx = cx - spr.get_width() // 2
            sy = cy - spr.get_height() // 2
            surface.blit(spr, (sx, sy))
            if self.hit_flash > 0:
                pygame.draw.circle(surface, (255, 255, 255), (cx, cy), 22, 2)
        else:
            # Fallback procedural wisp
            pts = [(cx, cy - 20), (cx + 16, cy), (cx, cy + 18), (cx - 16, cy)]
            pygame.draw.polygon(surface, (36, 22, 46), pts)
            pygame.draw.polygon(surface, col, pts, 3)

        # Elemental aura indicators (Solid Freeze / Chill / Burn)
        if self.freeze_timer > 0:
            pygame.draw.polygon(
                surface, (148, 240, 255),
                [(cx, cy - 30), (cx + 24, cy), (cx, cy + 30), (cx - 24, cy)], 3
            )
        elif self.slow_timer > 0:
            pygame.draw.circle(surface, C_ICE, (cx, cy), 27, 2)
        if self.burn_timer > 0:
            pygame.draw.circle(surface, C_FIRE, (cx, cy), 30, 2)

        # Crisp mini HP bar above minion
        bw = 44
        bx = cx - bw // 2
        by = cy - 38
        pygame.draw.rect(surface, (14, 10, 24), (bx - 1, by - 1, bw + 2, 7), border_radius=2)
        fw = int((bw - 2) * max(0.0, self.hp / self.max_hp))
        if fw > 0:
            pygame.draw.rect(surface, self.color, (bx + 1, by + 1, fw, 3))


class PlayerAether:
    """Aether, The Last Mage — precision dodging, Dash, Combo, and Arcane Overdrive."""

    def __init__(self) -> None:
        self.x: float = 240.0
        self.y: float = 380.0
        self.vx: float = 0.0
        self.vy: float = 0.0
        self.radius: float = 15.0  # Crisp bullet-hell core hitbox for high-skill dodging!
        self.hp: float = 100.0
        self.max_hp: float = 100.0
        self.mana: float = 100.0
        self.max_mana: float = 100.0
        self.invuln_timer: float = 0.0
        self.shield_active: bool = False
        self.focus_regen: bool = False
        self.infinite_mana: bool = False
        self.cooldowns: Dict[str, float] = {k: 0.0 for k in SPELLS}
        self.anim_t: float = 0.0
        self.hit_flash: float = 0.0
        self.cast_anim_timer: float = 0.0
        self.dash_timer: float = 0.0
        self.dash_cd: float = 0.0
        self.dash_dir: Tuple[float, float] = (1.0, 0.0)
        self.trail: List[Tuple[float, float, float]] = []

        # Depth mechanics: Combo & Arcane Resonance Overdrive
        self.combo: int = 0
        self.combo_timer: float = 0.0
        self.resonance: float = 0.0  # 0..100
        self.overdrive_timer: float = 0.0

        # Permanent RPG progression stats from Moral Choices & Ancient Relics
        self.dmg_mult: float = 1.0
        self.mana_regen_mult: float = 1.0
        self.poise_mult: float = 1.0
        self.reaction_mult: float = 1.0
        self.ice_mult: float = 1.0
        self.resonance_mult: float = 1.0

    def reset_for_battle(self) -> None:
        self.x = 230.0
        self.y = 380.0
        self.vx = 0.0
        self.vy = 0.0
        self.hp = self.max_hp
        self.mana = self.max_mana
        self.invuln_timer = 0.0
        self.shield_active = False
        self.focus_regen = False
        self.cooldowns = {k: 0.0 for k in SPELLS}
        self.hit_flash = 0.0
        self.cast_anim_timer = 0.0
        self.dash_timer = 0.0
        self.dash_cd = 0.0
        self.trail.clear()
        self.combo = 0
        self.combo_timer = 0.0
        self.resonance = 0.0
        self.overdrive_timer = 0.0

    @property
    def is_overdrive(self) -> bool:
        return self.overdrive_timer > 0

    def add_combo(self, gain_res: float = 5.5) -> bool:
        """Increment combo & resonance; returns True if Overdrive just triggered!"""
        self.combo += 1
        self.combo_timer = 4.2
        if self.overdrive_timer <= 0:
            self.resonance = min(100.0, self.resonance + gain_res * self.resonance_mult)
            if self.resonance >= 100.0:
                self.resonance = 0.0
                self.overdrive_timer = 6.5
                self.mana = self.max_mana
                return True
        return False

    def trigger_dash(self, dir_xy: Tuple[float, float]) -> bool:
        if self.dash_cd > 0 or self.dash_timer > 0:
            return False
        dx, dy = dir_xy
        d = math.hypot(dx, dy)
        if d < 0.05:
            dx, dy = 0.0, -1.0
        else:
            dx, dy = dx / d, dy / d
        self.dash_dir = (dx, dy)
        self.dash_timer = 0.16
        self.dash_cd = 0.80
        self.invuln_timer = max(self.invuln_timer, 0.25)
        return True

    def update(self, dt: float, target_xy: Optional[Tuple[float, float]], key_vel: Tuple[float, float]) -> None:
        self.anim_t += dt
        if self.cast_anim_timer > 0:
            self.cast_anim_timer = max(0.0, self.cast_anim_timer - dt)
        if self.invuln_timer > 0:
            self.invuln_timer = max(0.0, self.invuln_timer - dt)
        if self.hit_flash > 0:
            self.hit_flash = max(0.0, self.hit_flash - dt)
        if self.dash_cd > 0:
            self.dash_cd = max(0.0, self.dash_cd - dt)
        if self.combo_timer > 0:
            self.combo_timer = max(0.0, self.combo_timer - dt)
            if self.combo_timer <= 0:
                self.combo = 0
        if self.overdrive_timer > 0:
            self.overdrive_timer = max(0.0, self.overdrive_timer - dt)

        cd_speed = 1.35 if self.is_overdrive else 1.0
        for k in self.cooldowns:
            if self.cooldowns[k] > 0:
                self.cooldowns[k] = max(0.0, self.cooldowns[k] - dt * cd_speed)

        self.trail = [(tx, ty, lf - dt * 4.2) for (tx, ty, lf) in self.trail if lf - dt * 4.2 > 0]
        prev_x, prev_y = self.x, self.y

        if self.dash_timer > 0:
            self.dash_timer = max(0.0, self.dash_timer - dt)
            dash_spd = 620.0
            self.x += self.dash_dir[0] * dash_spd * dt
            self.y += self.dash_dir[1] * dash_spd * dt
            self.trail.append((self.x, self.y, 0.92))
        elif target_xy is not None:
            # Smooth, controlled hand follow with max movement speed cap (335 px/s)
            tx, ty = target_xy
            tx = max(ARENA_LEFT + 22, min(ARENA_RIGHT - 22, tx))
            ty = max(ARENA_TOP + 22, min(ARENA_BOTTOM - 22, ty))
            dx, dy = tx - self.x, ty - self.y
            dist = math.hypot(dx, dy)
            if dist > 2.0:
                rate = 11.0 if dist > 70 else 8.0
                step = min(dist * min(1.0, dt * rate), 335.0 * dt)
                self.x += (dx / dist) * step
                self.y += (dy / dist) * step
                if dist > 70:
                    self.trail.append((self.x, self.y, 0.45))
        else:
            max_spd = 310.0
            target_vx = key_vel[0] * max_spd
            target_vy = key_vel[1] * max_spd
            accel = min(1.0, dt * 13.0)
            self.vx += (target_vx - self.vx) * accel
            self.vy += (target_vy - self.vy) * accel
            self.x += self.vx * dt
            self.y += self.vy * dt

        self.x = max(ARENA_LEFT + 22, min(ARENA_RIGHT - 22, self.x))
        self.y = max(ARENA_TOP + 22, min(ARENA_BOTTOM - 22, self.y))
        if dt > 1e-4:
            self.vx = (self.x - prev_x) / dt
            self.vy = (self.y - prev_y) / dt

        if self.infinite_mana:
            self.mana = self.max_mana
        elif self.shield_active:
            self.mana -= SPELLS["shield"]["mana_cost"] * dt
            if self.mana <= 0.5:
                self.mana = 0.0
                self.shield_active = False
        else:
            regen = (32.0 if self.focus_regen else (26.0 if self.is_overdrive else 19.5)) * self.mana_regen_mult
            self.mana = min(self.max_mana, self.mana + regen * dt)

    def can_cast(self, spell_id: str, unlocked_spells: set[str]) -> bool:
        if spell_id not in unlocked_spells:
            return False
        if self.cooldowns[spell_id] > 0:
            return False
        if self.infinite_mana:
            return True
        return self.mana >= SPELLS[spell_id]["mana_cost"]

    def take_damage(self, dmg: float) -> bool:
        if self.invuln_timer > 0 or self.shield_active:
            return False
        self.hp = max(0.0, self.hp - dmg)
        self.invuln_timer = 0.68  # Tighter challenge window
        self.hit_flash = 0.25
        self.combo = 0
        self.combo_timer = 0.0
        return True


class BossEntity:
    """3-Phase High-Difficulty Corrupted Guardians with Stagger Break Bar & Minion Summoning."""

    # (boss_id, max_hp, accent_color, max_poise)
    BOSS_STATS = {
        1: ("arthas", 680, (235, 76, 68), 100.0),
        2: ("sylva", 900, (92, 232, 146), 120.0),
        3: ("ignar", 1180, (255, 132, 42), 140.0),
        4: ("veleria", 1450, (112, 224, 255), 160.0),
        5: ("nox", 1950, (204, 118, 255), 190.0),
    }

    def __init__(self, chapter: int) -> None:
        self.chapter = chapter
        boss_id, max_hp, accent, max_poise = self.BOSS_STATS[chapter]
        self.boss_id = boss_id
        self.accent_color = accent
        self.max_hp = float(max_hp)
        self.hp = float(max_hp)

        self.max_poise = max_poise
        self.poise = max_poise
        self.broken_timer: float = 0.0

        self.x: float = 980.0
        self.y: float = 360.0
        self.home_x: float = 980.0
        self.home_y: float = 360.0
        self.radius: float = 54.0

        self.phase: int = 1                  # 1: 100-70%, 2: 70-30%, 3: 30-0% Ultimate
        self.phase2_triggered: bool = False
        self.phase3_triggered: bool = False
        self.form: int = 1                   # 1: Base Form, 2: Transformed Form II (< 50% HP!)
        self.form2_triggered: bool = False
        self.transform_timer: float = 0.0    # Dramatic transformation sequence duration (1.65s)
        self.transform_burst_done: bool = False
        self.ultimate_cd: float = 4.5
        self.last_ultimate_name: str = ""
        self.ultimate_just_cast: bool = False
        self.memory_orb_dropped: bool = False
        self.anim_t: float = 0.0
        self.hit_flash: float = 0.0
        self.slow_timer: float = 0.0
        self.slow_strength: float = 0.68
        self.burn_timer: float = 0.0
        self.stagger_timer: float = 0.0
        self.attack_anim_timer: float = 0.0

        self.attack_timer: float = 1.15
        self.attack_index: int = 0
        self.summon_timer: float = 5.5
        self.charge_target: Optional[Tuple[float, float]] = None
        self.charge_timer: float = 0.0
        self.drop_65_done: bool = False
        self.drop_35_done: bool = False

    FORM2_NAMES = {
        1: "HUYẾT KỴ SĨ BẤT DIỆT",
        2: "ĐẠI THẦN RỪNG CUỒNG NỘ",
        3: "LÒ RÈN THÁI DƯƠNG TẬN THẾ",
        4: "NỮ HOÀNG BĂNG VĨNH CỬU",
        5: "VUA HƯ VÔ THỨC TỈNH",
    }

    ULTIMATE_NAMES = {
        1: "TỐI THƯỢNG: MƯA KIẾM THẨM PHÁN!",
        2: "TỐI THƯỢNG: CƠN THỊNH NỘ ĐẠI NGÀN!",
        3: "TỐI THƯỢNG: THIÊN THẠCH TẬN THẾ!",
        4: "TỐI THƯỢNG: ĐÓNG BĂNG TUYỆT ĐỐI!",
        5: "TỐI THƯỢNG: HƯ VÔ VĨNH HẰNG!",
    }

    @property
    def is_broken(self) -> bool:
        return self.broken_timer > 0

    @property
    def is_transforming(self) -> bool:
        return self.transform_timer > 0

    def take_damage(
        self,
        dmg: float,
        slow: bool = False,
        strong_slow: bool = False,
        burn: bool = False,
        poise_dmg: float = 0.0,
        stagger: bool = False,
    ) -> Tuple[int, bool, bool]:
        """Apply damage + status + poise break + 3-Phase & Form II (<50%) triggers.

        Returns:
            (new_phase_triggered: 0|2|3, just_poise_broken: bool, just_transformed_form2: bool)
        """
        if self.is_transforming:
            return 0, False, False

        mult = 1.25 if self.is_broken else 1.0
        self.hp = max(0.0, self.hp - dmg * mult)
        self.hit_flash = 0.14
        if slow or strong_slow:
            self.slow_timer = 3.6 if strong_slow else 3.0
            self.slow_strength = 0.45 if strong_slow else 0.68
        if burn:
            self.burn_timer = 3.6
        if stagger:
            self.stagger_timer = 0.30

        just_broken = False
        if not self.is_broken and poise_dmg > 0:
            self.poise = max(0.0, self.poise - poise_dmg)
            if self.poise <= 0:
                self.broken_timer = 2.6
                just_broken = True

        # Exact 3-Stage Phase thresholds: 100-70% (Phase 1), 70-30% (Phase 2), 30-0% (Phase 3 Ultimate)
        new_phase = 0
        if self.hp <= self.max_hp * 0.70 and not self.phase2_triggered:
            self.phase = 2
            self.phase2_triggered = True
            new_phase = 2
        if self.hp <= self.max_hp * 0.30 and not self.phase3_triggered:
            self.phase = 3
            self.phase3_triggered = True
            new_phase = 3
            self.ultimate_cd = 1.2  # Cast first Ultimate quickly on entering 30% HP!

        # Dramatic Form II Transformation trigger at <= 50% HP!
        just_transformed = False
        if self.hp <= self.max_hp * 0.50 and self.hp > 0 and not self.form2_triggered:
            self.form2_triggered = True
            self.transform_timer = 1.65
            self.transform_burst_done = False
            self.broken_timer = 0.0
            self.poise = self.max_poise
            just_transformed = True

        return new_phase, just_broken, just_transformed

    def update(
        self,
        dt: float,
        player: PlayerAether,
        minions: List[MinionEntity],
        projectiles: List[Projectile],
        telegraphs: List[TelegraphZone],
        particles: List[Particle],
        pickups: List[EssencePickup],
    ) -> None:
        self.anim_t += dt
        self.ultimate_just_cast = False

        # Dramatic Form II Transformation cinematic sequence (below 50% HP)!
        if self.transform_timer > 0:
            self.transform_timer = max(0.0, self.transform_timer - dt)
            # Pull swirling vortex particles inward into Boss during charge-up
            for _ in range(3):
                ang = random.uniform(0, math.tau)
                r = random.uniform(80, 180)
                px = self.x + math.cos(ang) * r
                py = self.y + math.sin(ang) * r
                particles.append(
                    Particle(px, py, -math.cos(ang) * 240, -math.sin(ang) * 240, self.accent_color, 5, 0.45, 0.45)
                )
            # Midpoint flash -> switch permanently to Form II!
            if self.transform_timer <= 0.65 and self.form == 1:
                self.form = 2
                self.transform_burst_done = True
                for _ in range(34):
                    a = random.uniform(0, math.tau)
                    sp = random.uniform(110, 340)
                    particles.append(Particle(self.x, self.y, math.cos(a) * sp, math.sin(a) * sp, C_GOLD, 5, 0.6, 0.6))
            return

        if self.attack_anim_timer > 0:
            self.attack_anim_timer = max(0.0, self.attack_anim_timer - dt)
        if self.hit_flash > 0:
            self.hit_flash = max(0.0, self.hit_flash - dt)
        if self.slow_timer > 0:
            self.slow_timer = max(0.0, self.slow_timer - dt)
        if self.burn_timer > 0:
            self.burn_timer = max(0.0, self.burn_timer - dt)
            self.hp = max(1.0, self.hp - 10.0 * dt)  # Burn DoT ticks

        # Poise Broken state: boss is stunned and vulnerable!
        if self.broken_timer > 0:
            self.broken_timer = max(0.0, self.broken_timer - dt)
            if self.broken_timer <= 0:
                self.poise = self.max_poise
            return

        if self.stagger_timer > 0:
            self.stagger_timer = max(0.0, self.stagger_timer - dt)
            return

        speed_mult = self.slow_strength if self.slow_timer > 0 else 1.0
        if self.phase == 2:
            speed_mult *= 1.14
        elif self.phase == 3:
            speed_mult *= 1.26
        if self.form == 2:
            speed_mult *= 1.08

        # Spawn Aether Memory Shard side-quest collectible at ~58% HP!
        if not self.memory_orb_dropped and self.hp <= self.max_hp * 0.58:
            self.memory_orb_dropped = True
            pickups.append(EssencePickup(random.randint(360, 740), random.randint(170, 520), "memory", life=12.0))

        # Phase 3 (30-0% HP): Boss Ultimate Signature Attack scheduler!
        if self.phase == 3:
            self.ultimate_cd -= dt * (0.75 if self.slow_timer > 0 else 1.0)
            if self.ultimate_cd <= 0:
                self.ultimate_cd = 6.2
                self._perform_ultimate(player, projectiles, telegraphs, particles)
                self.ultimate_just_cast = True
                self.last_ultimate_name = self.ULTIMATE_NAMES[self.chapter]
                self.attack_timer = 1.65
                return

        # Spawn essence pickups at HP milestones
        if not self.drop_65_done and self.hp <= self.max_hp * 0.65:
            self.drop_65_done = True
            pickups.append(EssencePickup(580, random.randint(190, 520), "hp"))
            pickups.append(EssencePickup(460, random.randint(190, 520), "mana"))
        if not self.drop_35_done and self.hp <= self.max_hp * 0.35:
            self.drop_35_done = True
            pickups.append(EssencePickup(540, random.randint(190, 520), "hp"))
            pickups.append(EssencePickup(640, random.randint(190, 520), "mana"))

        # Minion summoning scheduler (adds battlefield depth & targets for auto-aim!)
        max_minions = 2 if self.phase == 1 else (3 if self.phase == 2 else 4)
        self.summon_timer -= dt * (1.25 if self.phase >= 2 else 1.0)
        if self.summon_timer <= 0 and len(minions) < max_minions:
            self.summon_timer = 6.8 if self.phase == 1 else (5.2 if self.phase == 2 else 4.2)
            mx = max(420.0, min(1120.0, self.x + random.uniform(-160, 80)))
            my = max(140.0, min(560.0, self.y + random.uniform(-160, 160)))
            minions.append(MinionEntity(self.chapter, mx, my))
            for _ in range(12):
                a = random.uniform(0, math.tau)
                sp = random.uniform(40, 140)
                particles.append(Particle(mx, my, math.cos(a) * sp, math.sin(a) * sp, self.accent_color, 4, 0.4, 0.4))

        # Boss movement pattern (steadier, more readable pacing)
        if self.charge_timer > 0 and self.charge_target is not None:
            self.charge_timer -= dt
            tx, ty = self.charge_target
            self.x += (tx - self.x) * min(1.0, dt * 4.8 * speed_mult)
            self.y += (ty - self.y) * min(1.0, dt * 4.8 * speed_mult)
            if self.charge_timer <= 0:
                self.charge_target = None
        else:
            target_x = self.home_x + math.sin(self.anim_t * 0.85 * speed_mult) * 75
            target_y = self.home_y + math.sin(self.anim_t * 1.25 * speed_mult) * 155
            self.x += (target_x - self.x) * min(1.0, dt * 3.0)
            self.y += (target_y - self.y) * min(1.0, dt * 3.0)

        # Attack scheduler
        self.attack_timer -= dt * speed_mult
        if self.attack_timer <= 0:
            self._perform_attack(player, projectiles, telegraphs, particles)

    def _aim_angle(self, player: PlayerAether, lead: float = 0.0) -> float:
        px = player.x + player.vx * lead
        py = player.y + player.vy * lead
        return math.atan2(py - self.y, px - self.x)

    def _perform_attack(
        self,
        player: PlayerAether,
        projectiles: List[Projectile],
        telegraphs: List[TelegraphZone],
        particles: List[Particle],
    ) -> None:
        pattern = self.attack_index % 4
        self.attack_index += 1
        self.attack_anim_timer = 0.65
        p2 = self.phase >= 2
        p3 = self.phase >= 3
        base_ang = self._aim_angle(player, lead=0.22 if p2 else 0.0)

        for _ in range(10):
            a = random.uniform(0, math.tau)
            sp = random.uniform(55, 190)
            particles.append(
                Particle(self.x, self.y, math.cos(a) * sp, math.sin(a) * sp, self.accent_color, 4, 0.45, 0.45)
            )

        prev_p_len = len(projectiles)
        prev_t_len = len(telegraphs)
        self._spawn_pattern(pattern, player, projectiles, telegraphs, base_ang, p2, p3)
        for p in projectiles[prev_p_len:]:
            p.vx *= 0.78
            p.vy *= 0.78
            p.damage = max(8, int(round(p.damage * 0.70)))
        for tz in telegraphs[prev_t_len:]:
            tz.warn_time += 0.14
            tz.damage = max(10, int(round(tz.damage * 0.72)))

    def _spawn_pattern(
        self,
        pattern: int,
        player: PlayerAether,
        projectiles: List[Projectile],
        telegraphs: List[TelegraphZone],
        base_ang: float,
        p2: bool,
        p3: bool,
    ) -> None:
        if self.chapter == 1:
            # ARTHAS – The Fallen Knight (Harder)
            if pattern == 0:
                count = 7 if p3 else (5 if p2 else 4)
                for i in range(count):
                    ang = base_ang + (i - (count - 1) / 2) * 0.21
                    spd = 410 if p3 else (375 if p2 else 340)
                    projectiles.append(
                        Projectile(self.x - 30, self.y, math.cos(ang) * spd, math.sin(ang) * spd, 11, 16, "boss", "sword", (238, 78, 66))
                    )
                self.attack_timer = 1.15 if p3 else (1.30 if p2 else 1.48)
            elif pattern == 1:
                n_blades = 6 if p3 else (5 if p2 else 3)
                for i in range(n_blades):
                    px = player.x if i == 0 else max(110, min(920, player.x + random.randint(-280, 280)))
                    telegraphs.append(TelegraphZone("pillar_v", px, 360, 48, 540, 0.80, 0.28, (235, 76, 66), 18))
                self.attack_timer = 1.45 if p3 else (1.65 if p2 else 1.85)
            elif pattern == 2:
                # Knight Lunge + Crimson Ring
                self.charge_target = (max(300, player.x + 150), player.y)
                self.charge_timer = 0.72
                ring_n = 14 if p3 else (11 if p2 else 8)
                for i in range(ring_n):
                    ang = self.anim_t + i * (math.tau / ring_n)
                    projectiles.append(
                        Projectile(self.x, self.y, math.cos(ang) * 285, math.sin(ang) * 285, 9, 15, "boss", "sword", (255, 118, 72))
                    )
                self.attack_timer = 1.35 if p2 else 1.65
            else:
                # Dual horizontal sword shockwaves
                for off in (-65, 65) if p2 else (0,):
                    telegraphs.append(TelegraphZone("beam_h", 640, max(130, min(580, player.y + off)), 1180, 38, 0.82, 0.28, (235, 76, 66), 17))
                self.attack_timer = 1.45

        elif self.chapter == 2:
            # SYLVA – The Forest Goddess (Harder)
            if pattern == 0:
                count = 9 if p3 else (7 if p2 else 5)
                for i in range(count):
                    ang = base_ang + (i - (count - 1) / 2) * 0.17
                    projectiles.append(
                        Projectile(self.x, self.y, math.cos(ang) * 370, math.sin(ang) * 370, 9, 16, "boss", "thorn", (92, 232, 136))
                    )
                self.attack_timer = 1.12 if p3 else (1.28 if p2 else 1.42)
            elif pattern == 1:
                n_spores = 6 if p3 else (4 if p2 else 3)
                for i in range(n_spores):
                    ang = base_ang + (i - (n_spores - 1) / 2) * 0.48
                    projectiles.append(
                        Projectile(self.x, self.y, math.cos(ang) * 235, math.sin(ang) * 235, 11, 16, "boss", "spore", (156, 255, 186), life=3.9, homing=2.5)
                    )
                self.attack_timer = 1.55 if p2 else 1.85
            elif pattern == 2:
                ring_n = 16 if p3 else (12 if p2 else 9)
                for i in range(ring_n):
                    ang = self.anim_t * 1.4 + i * (math.tau / ring_n)
                    projectiles.append(
                        Projectile(self.x, self.y, math.cos(ang) * 275, math.sin(ang) * 275, 8, 15, "boss", "thorn", (72, 206, 126))
                    )
                for k in range(3 if p2 else 2):
                    tx = player.x if k == 0 else max(110, min(900, player.x + random.randint(-200, 200)))
                    ty = player.y if k == 0 else max(140, min(560, player.y + random.randint(-150, 150)))
                    telegraphs.append(TelegraphZone("circle", tx, ty, 74, 74, 0.80, 0.30, (96, 238, 142), 18))
                self.attack_timer = 1.48 if p2 else 1.72
            else:
                # Double Helix Vine burst
                for i in range(10 if p2 else 7):
                    ang = base_ang + math.sin(i) * 0.45
                    spd = 260 + i * 22
                    projectiles.append(Projectile(self.x, self.y, math.cos(ang) * spd, math.sin(ang) * spd, 8, 15, "boss", "thorn", (124, 245, 168)))
                self.attack_timer = 1.32

        elif self.chapter == 3:
            # IGNAR – The Fire God (Harder)
            if pattern == 0:
                ring_n = 18 if p3 else (14 if p2 else 11)
                for i in range(ring_n):
                    ang = self.anim_t + i * (math.tau / ring_n)
                    projectiles.append(Projectile(self.x, self.y, math.cos(ang) * 315, math.sin(ang) * 315, 11, 17, "boss", "lava", (255, 118, 38)))
                self.attack_timer = 1.15 if p3 else (1.30 if p2 else 1.45)
            elif pattern == 1:
                count = 7 if p3 else (5 if p2 else 4)
                for i in range(count):
                    tx = player.x if i == 0 else max(110, min(920, random.randint(130, 880)))
                    ty = player.y if i == 0 else max(140, min(580, random.randint(150, 560)))
                    telegraphs.append(TelegraphZone("circle", tx, ty, 72, 72, 0.78, 0.32, (255, 124, 38), 19))
                self.attack_timer = 1.45 if p2 else 1.75
            elif pattern == 2:
                spreads = (-0.34, -0.20, -0.07, 0.07, 0.20, 0.34) if p3 else ((-0.26, -0.09, 0.09, 0.26) if p2 else (-0.18, 0.0, 0.18))
                for sp in spreads:
                    ang = base_ang + sp
                    projectiles.append(Projectile(self.x, self.y, math.cos(ang) * 410, math.sin(ang) * 410, 12, 18, "boss", "lava", (255, 182, 56)))
                self.attack_timer = 1.15 if p2 else 1.38
            else:
                # Cross Lava Eruption
                telegraphs.append(TelegraphZone("beam_h", 640, player.y, 1180, 44, 0.80, 0.32, (255, 118, 38), 19))
                telegraphs.append(TelegraphZone("pillar_v", player.x, 360, 48, 540, 0.80, 0.32, (255, 174, 48), 19))
                self.attack_timer = 1.55

        elif self.chapter == 4:
            # VELERIA – The Ice Queen (Harder)
            if pattern == 0:
                n_beams = 4 if p3 else (3 if p2 else 2)
                for i in range(n_beams):
                    by = player.y if i == 0 else random.randint(145, 575)
                    telegraphs.append(TelegraphZone("beam_h", 640, by, 1180, 42, 0.80, 0.32, (112, 228, 255), 19))
                if p2:
                    telegraphs.append(TelegraphZone("pillar_v", player.x, 360, 44, 540, 0.84, 0.32, (162, 238, 255), 19))
                self.attack_timer = 1.48 if p2 else 1.75
            elif pattern == 1:
                count = 11 if p3 else (8 if p2 else 6)
                for i in range(count):
                    ang = base_ang + (i - (count - 1) / 2) * 0.15
                    projectiles.append(Projectile(self.x, self.y, math.cos(ang) * 405, math.sin(ang) * 405, 9, 17, "boss", "frost", (134, 232, 255)))
                self.attack_timer = 1.12 if p3 else (1.28 if p2 else 1.42)
            elif pattern == 2:
                ring_n = 16 if p3 else (13 if p2 else 10)
                for i in range(ring_n):
                    ang = self.anim_t * 1.7 + i * (math.tau / ring_n)
                    projectiles.append(Projectile(self.x, self.y, math.cos(ang) * 295, math.sin(ang) * 295, 9, 16, "boss", "frost", (176, 242, 255)))
                self.attack_timer = 1.25 if p2 else 1.50
            else:
                # Homing Crystal Shards + Frost Cage
                for j in (-0.7, 0.0, 0.7):
                    projectiles.append(Projectile(self.x, self.y, math.cos(base_ang + j) * 240, math.sin(base_ang + j) * 240, 10, 17, "boss", "frost", (128, 236, 255), life=3.6, homing=2.3))
                self.attack_timer = 1.45

        else:
            # NOX – The Eternal King (Final Boss — Epic 3-Phase Challenge!)
            if pattern == 0:
                ring_n = 18 if p3 else (14 if p2 else 12)
                for i in range(ring_n):
                    ang = self.anim_t * 2.0 + i * (math.tau / ring_n)
                    col = (206, 118, 255) if i % 2 == 0 else (248, 206, 102)
                    spd = 330 if i % 2 == 0 else 265
                    projectiles.append(Projectile(self.x, self.y, math.cos(ang) * spd, math.sin(ang) * spd, 10, 18, "boss", "void", col))
                self.attack_timer = 1.05 if p3 else (1.22 if p2 else 1.35)
            elif pattern == 1:
                telegraphs.append(TelegraphZone("beam_h", 640, player.y, 1180, 44, 0.78, 0.32, (206, 118, 255), 20))
                telegraphs.append(TelegraphZone("pillar_v", player.x, 360, 48, 540, 0.78, 0.32, (248, 206, 102), 20))
                if p2:
                    telegraphs.append(TelegraphZone("circle", player.x, player.y, 78, 78, 0.86, 0.30, (226, 142, 255), 20))
                if p3:
                    telegraphs.append(TelegraphZone("beam_h", 640, max(130, min(580, player.y + 130)), 1180, 38, 0.88, 0.30, (206, 118, 255), 18))
                self.attack_timer = 1.45 if p3 else (1.62 if p2 else 1.80)
            elif pattern == 2:
                cnt = 7 if p3 else (5 if p2 else 4)
                for i in range(cnt):
                    ang = base_ang + (i - (cnt - 1) / 2) * 0.18
                    projectiles.append(Projectile(self.x, self.y, math.cos(ang) * 420, math.sin(ang) * 420, 11, 18, "boss", "void", (246, 204, 102)))
                for j in (-0.85, 0.85):
                    projectiles.append(Projectile(self.x, self.y, math.cos(base_ang + j) * 245, math.sin(base_ang + j) * 245, 11, 18, "boss", "void", (196, 106, 255), life=4.0, homing=2.5))
                self.attack_timer = 1.18 if p2 else 1.42
            else:
                # Sovereign Void Nova (2 staggered rings!)
                for r_idx in range(2):
                    spd = 260 + r_idx * 95
                    for i in range(12 if p2 else 9):
                        ang = self.anim_t + r_idx * 0.25 + i * (math.tau / (12 if p2 else 9))
                        projectiles.append(Projectile(self.x, self.y, math.cos(ang) * spd, math.sin(ang) * spd, 9, 17, "boss", "void", (222, 134, 255)))
                self.attack_timer = 1.40

    def _perform_ultimate(
        self,
        player: PlayerAether,
        projectiles: List[Projectile],
        telegraphs: List[TelegraphZone],
        particles: List[Particle],
    ) -> None:
        """Devastating Phase 3 (30-0% HP) Ultimate Signature Attack per Boss."""
        self.attack_anim_timer = 0.95
        prev_p_len = len(projectiles)
        prev_t_len = len(telegraphs)
        for _ in range(24):
            a = random.uniform(0, math.tau)
            sp = random.uniform(90, 260)
            particles.append(Particle(self.x, self.y, math.cos(a) * sp, math.sin(a) * sp, C_GOLD, 5, 0.55, 0.55))

        self._spawn_ultimate_pattern(player, projectiles, telegraphs)
        for p in projectiles[prev_p_len:]:
            p.vx *= 0.78
            p.vy *= 0.78
            p.damage = max(10, int(round(p.damage * 0.70)))
        for tz in telegraphs[prev_t_len:]:
            tz.warn_time += 0.16
            tz.damage = max(12, int(round(tz.damage * 0.72)))

    def _spawn_ultimate_pattern(
        self,
        player: PlayerAether,
        projectiles: List[Projectile],
        telegraphs: List[TelegraphZone],
    ) -> None:
        if self.chapter == 1:
            # ARTHAS ULTIMATE: Sweeping Judgment Blades + 16-Sword Crimson Nova
            for idx, px in enumerate(range(140, 960, 140)):
                telegraphs.append(TelegraphZone("pillar_v", px, 360, 52, 540, 0.85 + idx * 0.08, 0.30, (255, 76, 62), 22))
            for i in range(16):
                ang = i * (math.tau / 16)
                projectiles.append(Projectile(self.x, self.y, math.cos(ang) * 320, math.sin(ang) * 320, 11, 18, "boss", "sword", (255, 92, 68)))
        elif self.chapter == 2:
            # SYLVA ULTIMATE: 5 Root Eruptions + Dual Emerald Helix
            for k in range(5):
                tx = player.x if k == 0 else random.randint(140, 880)
                ty = player.y if k == 0 else random.randint(150, 560)
                telegraphs.append(TelegraphZone("circle", tx, ty, 82, 82, 0.86, 0.34, (96, 245, 152), 22))
            for i in range(18):
                ang = self.anim_t + i * (math.tau / 18)
                projectiles.append(Projectile(self.x, self.y, math.cos(ang) * 290, math.sin(ang) * 290, 9, 17, "boss", "thorn", (118, 255, 176)))
        elif self.chapter == 3:
            # IGNAR ULTIMATE: Apocalyptic Meteor Storm + Cross Lava Beams
            telegraphs.append(TelegraphZone("beam_h", 640, player.y, 1180, 48, 0.86, 0.34, (255, 118, 34), 22))
            telegraphs.append(TelegraphZone("pillar_v", player.x, 360, 52, 540, 0.86, 0.34, (255, 186, 48), 22))
            for k in range(6):
                telegraphs.append(TelegraphZone("circle", random.randint(140, 880), random.randint(150, 560), 76, 76, 0.95 + k * 0.06, 0.32, (255, 134, 38), 22))
        elif self.chapter == 4:
            # VELERIA ULTIMATE: Absolute Zero Frost Grid + Homing Crystal Shards
            for by in (170, 340, 510):
                telegraphs.append(TelegraphZone("beam_h", 640, by, 1180, 42, 0.90, 0.34, (112, 228, 255), 22))
            telegraphs.append(TelegraphZone("pillar_v", player.x, 360, 52, 540, 0.88, 0.34, (186, 244, 255), 22))
            for i in range(6):
                ang = i * (math.tau / 6)
                projectiles.append(Projectile(self.x, self.y, math.cos(ang) * 245, math.sin(ang) * 245, 10, 18, "boss", "frost", (152, 238, 255), life=4.2, homing=2.4))
        else:
            # NOX ULTIMATE: Eternal Nothingness — Cross Void Beams + Double Helix + Homing Heart Shards
            telegraphs.append(TelegraphZone("beam_h", 640, player.y, 1180, 50, 0.85, 0.35, (206, 118, 255), 24))
            telegraphs.append(TelegraphZone("pillar_v", player.x, 360, 54, 540, 0.85, 0.35, (248, 206, 102), 24))
            for r_idx in range(2):
                spd = 250 + r_idx * 105
                for i in range(16):
                    ang = self.anim_t + r_idx * 0.2 + i * (math.tau / 16)
                    col = (206, 118, 255) if r_idx == 0 else (248, 206, 102)
                    projectiles.append(Projectile(self.x, self.y, math.cos(ang) * spd, math.sin(ang) * spd, 10, 19, "boss", "void", col))
