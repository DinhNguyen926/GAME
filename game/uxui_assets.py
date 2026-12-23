"""Deep-Night UX/UI & Multi-Frame Pixel Sprite Asset Loader.

Loads real pixel-art UI panels, 9-slice frames, textured buttons, RPG health/mana
bars, skill icons, rarity frames, potion pickups, animated hand cursor, and
multi-frame Idle + Attack sprites from `Deep-Night-character-uxui`.
"""

from __future__ import annotations

import os
from typing import Dict, List, Optional, Tuple

import numpy as np
import pygame

from .config import BASE_DIR, RESOURCE_DIR


def _find_uxui_root() -> str:
    for root in (RESOURCE_DIR, BASE_DIR):
        cand = os.path.join(root, "Deep-Night-character-uxui")
        if os.path.isdir(cand):
            return cand
    return os.path.join(RESOURCE_DIR, "Deep-Night-character-uxui")


UXUI_ROOT = _find_uxui_root()
DEEP_NIGHT_DIR = os.path.join(UXUI_ROOT, "output", "deep-night")
UI_KIT_DIR = os.path.join(DEEP_NIGHT_DIR, "ui_kit", "assets")
MONSTERS_G2_DIR = os.path.join(DEEP_NIGHT_DIR, "monsters_group2", "assets")
BOSSES_DIR = os.path.join(MONSTERS_G2_DIR, "pixel_bosses")
KNIGHT_DIR = os.path.join(DEEP_NIGHT_DIR, "ashen_knight", "animations")


def _load_png(path: str) -> Optional[pygame.Surface]:
    if not os.path.isfile(path):
        return None
    try:
        surf = pygame.image.load(path)
        if pygame.display.get_surface() is not None:
            return surf.convert_alpha()
        return surf
    except Exception:
        return None


def _slice_strip(
    sheet: pygame.Surface,
    frame_w: int,
    frame_h: int,
    count: int,
    row: int = 0,
    start_col: int = 0,
    flip_x: bool = False,
    scale: float = 1.0,
    trim_bottom_pad: int = 0,
) -> List[pygame.Surface]:
    frames: List[pygame.Surface] = []
    sw, sh = sheet.get_size()
    y = row * frame_h
    if y + frame_h > sh:
        y = 0
    for i in range(count):
        x = (start_col + i) * frame_w
        if x + frame_w > sw:
            break
        sub = sheet.subsurface(pygame.Rect(x, y, frame_w, frame_h - trim_bottom_pad)).copy()
        if flip_x:
            sub = pygame.transform.flip(sub, True, False)
        if scale != 1.0:
            nw = max(1, int(round(sub.get_width() * scale)))
            nh = max(1, int(round(sub.get_height() * scale)))
            sub = pygame.transform.scale(sub, (nw, nh))
        frames.append(sub)
    return frames


def _tint_surface(
    surf: pygame.Surface,
    rgb_mult: Tuple[float, float, float],
    rgb_add: Tuple[int, int, int] = (0, 0, 0),
) -> pygame.Surface:
    """Fast NumPy-vectorized color grading (~150x faster than Python pixel loops)."""
    out = surf.convert_alpha() if pygame.display.get_surface() is not None else surf.copy()
    arr = pygame.surfarray.pixels3d(out)
    alpha = pygame.surfarray.pixels_alpha(out)
    mask = alpha > 0
    if np.any(mask):
        f = arr.astype(np.float32)
        f[..., 0] = f[..., 0] * rgb_mult[0] + rgb_add[0]
        f[..., 1] = f[..., 1] * rgb_mult[1] + rgb_add[1]
        f[..., 2] = f[..., 2] * rgb_mult[2] + rgb_add[2]
        np.clip(f, 0, 255, out=f)
        arr[mask] = f[mask].astype(np.uint8)
    del arr
    del alpha
    return out


def _trim_transparent(surf: pygame.Surface) -> pygame.Surface:
    """Crop tight around non-transparent pixels while keeping clean center alignment."""
    rect = surf.get_bounding_rect(min_alpha=10)
    if rect.w <= 0 or rect.h <= 0:
        return surf
    return surf.subsurface(rect).copy()


def _normalize_frame_list(frames: List[pygame.Surface], target_h: int) -> List[pygame.Surface]:
    """Scale frames uniformly to target_h using nearest-neighbor pixel scaling."""
    if not frames:
        return []
    # Find union bounding box across all frames so animation doesn't jitter!
    boxes = [f.get_bounding_rect(min_alpha=10) for f in frames]
    valid = [b for b in boxes if b.w > 0 and b.h > 0]
    if not valid:
        return frames
    min_x = min(b.left for b in valid)
    min_y = min(b.top for b in valid)
    max_x = max(b.right for b in valid)
    max_y = max(b.bottom for b in valid)
    crop = pygame.Rect(min_x, min_y, max(1, max_x - min_x), max(1, max_y - min_y))

    scale = target_h / max(1, crop.h)
    nw = max(1, int(round(crop.w * scale)))
    nh = max(1, int(round(crop.h * scale)))

    result: List[pygame.Surface] = []
    for f in frames:
        sub = f.subsurface(crop).copy()
        result.append(pygame.transform.scale(sub, (nw, nh)))
    return result


class DeepNightUXUI:
    """Repository for Deep-Night UI Kit elements and real animated pixel-art sprites."""

    def __init__(self) -> None:
        self.available = os.path.isdir(UI_KIT_DIR)
        self.panels: Dict[str, Tuple[pygame.Surface, int]] = {}
        self.buttons: Dict[str, List[pygame.Surface]] = {}
        self.bars: Dict[str, Tuple[pygame.Surface, pygame.Surface]] = {}
        self.skill_icons: Dict[str, pygame.Surface] = {}
        self.rarity_frames: Dict[str, pygame.Surface] = {}
        self.pickups: Dict[str, pygame.Surface] = {}
        self.cursor_frames: List[pygame.Surface] = []
        self.portrait_frame: Optional[pygame.Surface] = None
        self.header_banner: Optional[pygame.Surface] = None

        # Multi-frame sprites: char_id -> {"idle": [...], "attack": [...]}
        self.char_anims: Dict[str, Dict[str, List[pygame.Surface]]] = {}
        # Transformed Form II boss sprites (below 50% HP): boss_id -> {"idle": [...], "attack": [...]}
        self.form2_anims: Dict[str, Dict[str, List[pygame.Surface]]] = {}
        # Multi-frame animated minions per chapter (1..5)
        self.minion_anims: Dict[int, List[pygame.Surface]] = {}
        self._nine_slice_cache: Dict[Tuple[str, int, int], pygame.Surface] = {}
        self._glow_cache: Dict[Tuple[Tuple[int, int, int], int, int], pygame.Surface] = {}

        if self.available:
            self._load_ui_kit()
        if os.path.isdir(DEEP_NIGHT_DIR):
            self._load_character_sprites()
            self._build_form2_boss_sprites()
            self._load_minion_sprites()

    # ------------------------------------------------------------------
    # UI KIT LOADING
    # ------------------------------------------------------------------
    def _load_ui_kit(self) -> None:
        panel_specs = {
            "obsidian": ("panels/manasoul_panel_obsidian.png", 18),
            "violet": ("panels/manasoul_panel_violet.png", 18),
            "ornate": ("panels/dragon_panel_b_ornate.png", 16),
            "arcane": ("panels/dragon_panel_a_arcane.png", 26),
            "ice": ("panels/dragon_panel_c_ice.png", 12),
            "gold": ("panels/dragon_panel_d_gold.png", 12),
            "crimson": ("panels/dragon_panel_e_crimson.png", 12),
        }
        for key, (rel, margin) in panel_specs.items():
            img = _load_png(os.path.join(UI_KIT_DIR, rel))
            if img is not None:
                self.panels[key] = (img, margin)

        # Button sheets (dragon_btn_a_sheet: 400x35 -> 4 states of 100x35)
        btn_sheet = _load_png(os.path.join(UI_KIT_DIR, "buttons/dragon_btn_a_sheet.png"))
        if btn_sheet is not None:
            self.buttons["dragon"] = _slice_strip(btn_sheet, 100, 35, 4)

        self.header_banner = _load_png(os.path.join(UI_KIT_DIR, "buttons/manasoul_header_a.png"))

        # Bars (frame + fill pairs)
        bar_specs = {
            "boss": ("bars/dragon_bar_boss_frame.png", "bars/dragon_bar_boss_fill.png"),
            "hp": ("bars/dragon_bar_gold_frame.png", "bars/dragon_bar_gold_fill_hp.png"),
            "mana": ("bars/dragon_bar_arcane_frame.png", "bars/dragon_bar_arcane_fill.png"),
        }
        for key, (f_rel, fill_rel) in bar_specs.items():
            f_img = _load_png(os.path.join(UI_KIT_DIR, f_rel))
            fill_img = _load_png(os.path.join(UI_KIT_DIR, fill_rel))
            if f_img is not None and fill_img is not None:
                self.bars[key] = (f_img, fill_img)

        # Spell icons (32x32 -> crisp 44x44)
        icon_specs = {
            "arcane": "icons/skill_vortex.png",
            "fireball": "icons/skill_meteor.png",
            "ice_arrow": "icons/skill_frost.png",
            "thunder": "icons/skill_lightning.png",
            "shield": "icons/skill_barrier.png",
        }
        for sp_id, rel in icon_specs.items():
            img = _load_png(os.path.join(UI_KIT_DIR, rel))
            if img is not None:
                self.skill_icons[sp_id] = pygame.transform.scale(img, (44, 44))

        # Rarity frames around spell icons (32x32 -> 52x52)
        rarity_specs = {
            "arcane": "slots/rarity_rare.png",
            "fireball": "slots/rarity_legendary.png",
            "ice_arrow": "slots/rarity_uncommon.png",
            "thunder": "slots/rarity_epic.png",
            "shield": "slots/rarity_mythic.png",
            "locked": "slots/rarity_common.png",
        }
        for sp_id, rel in rarity_specs.items():
            img = _load_png(os.path.join(UI_KIT_DIR, rel))
            if img is not None:
                self.rarity_frames[sp_id] = pygame.transform.scale(img, (52, 52))

        # Potions for HP / Mana battle pickups
        hp_pot = _load_png(os.path.join(UI_KIT_DIR, "icons/kyrise_potion_01a.png"))
        mp_pot = _load_png(os.path.join(UI_KIT_DIR, "icons/kyrise_potion_01b.png"))
        if hp_pot is not None:
            self.pickups["hp"] = pygame.transform.scale(hp_pot, (32, 32))
        if mp_pot is not None:
            self.pickups["mana"] = pygame.transform.scale(mp_pot, (32, 32))

        # Animated target cursor for 21-point hand reticle
        cur_sheet = _load_png(os.path.join(UI_KIT_DIR, "icons/manasoul_cursor_target.png"))
        if cur_sheet is not None:
            raw = _slice_strip(cur_sheet, 63, 64, 5)
            self.cursor_frames = [pygame.transform.scale(_trim_transparent(c), (40, 40)) for c in raw]

        # Ornate portrait frame
        pframe = _load_png(os.path.join(UI_KIT_DIR, "slots/manasoul_portrait_frame.png"))
        if pframe is not None:
            self.portrait_frame = pframe

    # ------------------------------------------------------------------
    # REAL ANIMATED PIXEL SPRITES (AETHER + 5 BOSSES)
    # ------------------------------------------------------------------
    def _load_character_sprites(self) -> None:
        # 1. AETHER – The Last Mage (shadow_pyromancer wizard 81x66 x 15 frames, flipped right, arcane indigo tint!)
        wiz_sheet = _load_png(os.path.join(BOSSES_DIR, "shadow_pyromancer", "wizard.png"))
        if wiz_sheet is not None:
            idle_raw = _slice_strip(wiz_sheet, 81, 66, 6, start_col=0, flip_x=True)
            cast_raw = _slice_strip(wiz_sheet, 81, 66, 9, start_col=6, flip_x=True)
            # Recolor robes from crimson-magenta to Aether's arcane royal indigo-blue while keeping bright spell glow
            idle_tinted = [_tint_surface(f, (0.58, 0.72, 1.35), (8, 12, 34)) for f in idle_raw]
            cast_tinted = [_tint_surface(f, (0.72, 0.84, 1.28), (10, 14, 28)) for f in cast_raw]
            self.char_anims["aether"] = {
                "idle": _normalize_frame_list(idle_tinted, 96),
                "attack": _normalize_frame_list(cast_tinted, 102),
            }

        # 2. CHAPTER 1 BOSS – ARTHAS (Ashen Knight: idle 64x64 west + slash 128x128 west!)
        ak_idle = _load_png(os.path.join(KNIGHT_DIR, "idle.png"))
        ak_walk = _load_png(os.path.join(KNIGHT_DIR, "walk.png"))
        ak_slash = _load_png(os.path.join(KNIGHT_DIR, "slash.png"))
        if ak_idle is not None and ak_slash is not None:
            idle_f = _slice_strip(ak_idle, 64, 64, 2, row=1)
            if ak_walk is not None:
                idle_f = _slice_strip(ak_walk, 64, 64, 6, row=1, start_col=1)
            atk_f = _slice_strip(ak_slash, 128, 128, 6, row=1)
            self.char_anims["arthas"] = {
                "idle": _normalize_frame_list(idle_f, 138),
                "attack": _normalize_frame_list(atk_f, 168),
            }

        # 3. CHAPTER 2 BOSS – SYLVA (Fallen Seraph recolored to Luminous Emerald Forest Goddess!)
        fa_idle = _load_png(os.path.join(BOSSES_DIR, "fallen_angel", "idle.png"))
        fa_atk = _load_png(os.path.join(BOSSES_DIR, "fallen_angel", "attack.png"))
        if fa_idle is not None and fa_atk is not None:
            idle_raw = _slice_strip(fa_idle, 122, 117, 8)
            atk_raw = _slice_strip(fa_atk, 122, 117, 5)
            idle_em = [_tint_surface(f, (0.52, 1.25, 0.72), (0, 22, 10)) for f in idle_raw]
            atk_em = [_tint_surface(f, (0.56, 1.32, 0.76), (0, 26, 12)) for f in atk_raw]
            self.char_anims["sylva"] = {
                "idle": _normalize_frame_list(idle_em, 158),
                "attack": _normalize_frame_list(atk_em, 164),
            }

        # 4. CHAPTER 3 BOSS – IGNAR (Infernal Hell-Beast Fire God: 96x160 x 6 frames!)
        hb_idle = _load_png(os.path.join(BOSSES_DIR, "hell_beast", "idle.png"))
        hb_atk = _load_png(os.path.join(BOSSES_DIR, "hell_beast", "attack.png"))
        if hb_idle is not None and hb_atk is not None:
            idle_raw = _slice_strip(hb_idle, 96, 160, 6)
            atk_raw = _slice_strip(hb_atk, 96, 160, 6)
            self.char_anims["ignar"] = {
                "idle": _normalize_frame_list(idle_raw, 164),
                "attack": _normalize_frame_list(atk_raw, 174),
            }

        # 5. CHAPTER 4 BOSS – VELERIA (Frost Marble Avatar: 64x76 x 7 frames, crystalline sapphire tint!)
        fg_walk = _load_png(os.path.join(BOSSES_DIR, "frost_golem", "walk.png"))
        fg_atk = _load_png(os.path.join(BOSSES_DIR, "frost_golem", "attack.png"))
        if fg_walk is not None and fg_atk is not None:
            idle_raw = _slice_strip(fg_walk, 64, 76, 7, row=1)
            atk_raw = _slice_strip(fg_atk, 64, 76, 7, row=1)
            idle_ice = [_tint_surface(f, (0.72, 1.04, 1.32), (8, 22, 42)) for f in idle_raw]
            atk_ice = [_tint_surface(f, (0.78, 1.08, 1.36), (12, 28, 48)) for f in atk_raw]
            self.char_anims["veleria"] = {
                "idle": _normalize_frame_list(idle_ice, 154),
                "attack": _normalize_frame_list(atk_ice, 164),
            }

        # 6. CHAPTER 5 FINAL BOSS – NOX (Abyssal Winged Demon Overlord: 224x192 x 6 idle / 11 attack!)
        do_idle = _load_png(os.path.join(BOSSES_DIR, "demon_overlord", "idle.png"))
        do_atk = _load_png(os.path.join(BOSSES_DIR, "demon_overlord", "attack.png"))
        if do_idle is not None and do_atk is not None:
            idle_raw = _slice_strip(do_idle, 224, 192, 6)
            atk_raw = _slice_strip(do_atk, 224, 192, 11)
            idle_nox = [_tint_surface(f, (0.94, 0.82, 1.24), (10, 0, 22)) for f in idle_raw]
            atk_nox = [_tint_surface(f, (1.02, 0.85, 1.28), (14, 4, 26)) for f in atk_raw]
            self.char_anims["nox"] = {
                "idle": _normalize_frame_list(idle_nox, 210),
                "attack": _normalize_frame_list(atk_nox, 224),
            }

    def _load_minion_sprites(self) -> None:
        """Load real multi-frame animated pixel-art minions for all 5 Chapters."""
        # Ch 1: Crimson Sword Wraith (imp2/red/walk__sword.png: 256x256 -> 4 frames of 64x64, row 1=west)
        imp_red = _load_png(os.path.join(MONSTERS_G2_DIR, "imp2", "red", "walk__sword.png"))
        if imp_red is not None:
            self.minion_anims[1] = _normalize_frame_list(_slice_strip(imp_red, 64, 64, 4, row=1), 62)

        # Ch 2: Emerald Briar Sprite (imp2/green/walk__pitchfork.png)
        imp_grn = _load_png(os.path.join(MONSTERS_G2_DIR, "imp2", "green", "walk__pitchfork.png"))
        if imp_grn is not None:
            self.minion_anims[2] = _normalize_frame_list(_slice_strip(imp_grn, 64, 64, 4, row=1), 62)

        # Ch 3: Blazing Fire Skull (fire_skull/idle.png: 768x112 -> 8 frames of 96x112)
        fskull = _load_png(os.path.join(BOSSES_DIR, "fire_skull", "idle.png"))
        if fskull is not None:
            raw_skull = _slice_strip(fskull, 96, 112, 8)
            self.minion_anims[3] = _normalize_frame_list(raw_skull, 66)
            # Ch 5: Cosmic Void Skull (fire_skull tinted royal violet-gold!)
            void_skull = [_tint_surface(f, (0.88, 0.42, 1.45), (28, 0, 56)) for f in raw_skull]
            self.minion_anims[5] = _normalize_frame_list(void_skull, 68)

        # Ch 4: Frost Lancer Sentinel (imp2/blue/walk__pitchfork.png)
        imp_blu = _load_png(os.path.join(MONSTERS_G2_DIR, "imp2", "blue", "walk__pitchfork.png"))
        if imp_blu is not None:
            self.minion_anims[4] = _normalize_frame_list(_slice_strip(imp_blu, 64, 64, 4, row=1), 62)

    def get_minion_frame(self, chapter: int, t: float) -> Optional[pygame.Surface]:
        frames = self.minion_anims.get(chapter)
        if not frames:
            return None
        return frames[int(t * 9.0) % len(frames)]

    def get_glow(self, color: Tuple[int, int, int], radius: int, max_alpha: int = 110) -> pygame.Surface:
        """Cached soft radial bloom surface (zero per-frame Surface allocation!)."""
        key = (color, radius, max_alpha)
        cached = self._glow_cache.get(key)
        if cached is not None:
            return cached
        size = radius * 2 + 2
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        cx = radius + 1
        # 5 concentric soft steps for authentic luminous pixel-RPG bloom
        for step in range(5, 0, -1):
            frac = step / 5.0
            r = max(2, int(radius * frac))
            a = int(max_alpha * ((1.0 - frac * 0.72) ** 1.4))
            pygame.draw.circle(surf, (*color, max(4, min(255, a))), (cx, cx), r)
        if pygame.display.get_surface() is not None:
            surf = surf.convert_alpha()
        self._glow_cache[key] = surf
        return surf

    # ------------------------------------------------------------------
    # RENDERING HELPERS
    # ------------------------------------------------------------------
    def _build_form2_boss_sprites(self) -> None:
        """Create visually transformed Form II (enlarged + dramatically recolored) sprites for all 5 bosses."""
        form2_grades = {
            "arthas": ((1.55, 0.62, 0.58), (58, 8, 8), 1.18),      # Blazing Crimson Oath Knight
            "sylva": ((0.72, 1.48, 0.98), (12, 46, 26), 1.16),     # Awakened Emerald-Venom Seraph
            "ignar": ((1.55, 1.28, 0.55), (65, 38, 0), 1.18),      # White-Hot Solar Magma God
            "veleria": ((0.68, 1.28, 1.65), (18, 48, 72), 1.18),   # Absolute Zero Crystal Sovereign
            "nox": ((1.42, 0.62, 1.65), (42, 6, 62), 1.14),        # Ascended Void-Gold Eternal King
        }
        for bid, (mult, add, sc) in form2_grades.items():
            base_anim = self.char_anims.get(bid)
            if not base_anim:
                continue
            f2_idle: List[pygame.Surface] = []
            f2_atk: List[pygame.Surface] = []
            for f in base_anim.get("idle", []):
                t = _tint_surface(f, mult, add)
                f2_idle.append(pygame.transform.scale(t, (int(t.get_width() * sc), int(t.get_height() * sc))))
            for f in base_anim.get("attack", []):
                t = _tint_surface(f, mult, add)
                f2_atk.append(pygame.transform.scale(t, (int(t.get_width() * sc), int(t.get_height() * sc))))
            self.form2_anims[bid] = {"idle": f2_idle, "attack": f2_atk}

    def get_char_frame(self, char_id: str, attacking: bool, t: float, form: int = 1) -> Optional[pygame.Surface]:
        anim = self.form2_anims.get(char_id) if form >= 2 else None
        if not anim:
            anim = self.char_anims.get(char_id)
        if not anim:
            return None
        frames = anim["attack"] if (attacking and anim.get("attack")) else anim.get("idle", [])
        if not frames:
            return None
        fps = 12.0 if (attacking or form >= 2) else 7.0
        idx = int(t * fps) % len(frames)
        return frames[idx]

    def draw_9slice(
        self,
        target: pygame.Surface,
        panel_key: str,
        rect: pygame.Rect,
        alpha: int = 242,
    ) -> bool:
        """Render a crisp 9-slice scaled pixel-art panel with caching."""
        entry = self.panels.get(panel_key)
        if entry is None:
            return False
        cache_key = (panel_key, rect.w, rect.h)
        cached = self._nine_slice_cache.get(cache_key)
        if cached is None:
            src, m = entry
            sw, sh = src.get_size()
            m = min(m, sw // 3, sh // 3, rect.w // 3, rect.h // 3)
            out = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)

            cw = max(1, rect.w - 2 * m)
            ch = max(1, rect.h - 2 * m)
            scw = max(1, sw - 2 * m)
            sch = max(1, sh - 2 * m)

            # 4 Corners (unscaled crisp pixels)
            out.blit(src.subsurface((0, 0, m, m)), (0, 0))
            out.blit(src.subsurface((sw - m, 0, m, m)), (rect.w - m, 0))
            out.blit(src.subsurface((0, sh - m, m, m)), (0, rect.h - m))
            out.blit(src.subsurface((sw - m, sh - m, m, m)), (rect.w - m, rect.h - m))

            # 4 Edges
            out.blit(pygame.transform.scale(src.subsurface((m, 0, scw, m)), (cw, m)), (m, 0))
            out.blit(pygame.transform.scale(src.subsurface((m, sh - m, scw, m)), (cw, m)), (m, rect.h - m))
            out.blit(pygame.transform.scale(src.subsurface((0, m, m, sch)), (m, ch)), (0, m))
            out.blit(pygame.transform.scale(src.subsurface((sw - m, m, m, sch)), (m, ch)), (rect.w - m, m))

            # Center
            out.blit(pygame.transform.scale(src.subsurface((m, m, scw, sch)), (cw, ch)), (m, m))
            if alpha < 255:
                out.set_alpha(alpha)
            self._nine_slice_cache[cache_key] = out
            cached = out

        target.blit(cached, rect.topleft)
        return True

    def draw_button_bg(self, target: pygame.Surface, rect: pygame.Rect, active: bool) -> bool:
        """Render a crisp 9-slice dark-fantasy pixel button from dragon_btn_a_sheet."""
        states = self.buttons.get("dragon")
        if not states or len(states) < 4:
            return False
        # State 3 = deep obsidian-indigo normal; State 2 = warm royal crimson-plum hover
        src = states[2] if active else states[3]
        key = f"btn_{'hi' if active else 'lo'}"
        cache_key = (key, rect.w, rect.h)
        cached = self._nine_slice_cache.get(cache_key)
        if cached is None:
            sw, sh = src.get_size()
            mx = 14
            my = 7
            out = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
            cw = max(1, rect.w - 2 * mx)
            ch = max(1, rect.h - 2 * my)
            scw = max(1, sw - 2 * mx)
            sch = max(1, sh - 2 * my)

            out.blit(src.subsurface((0, 0, mx, my)), (0, 0))
            out.blit(src.subsurface((sw - mx, 0, mx, my)), (rect.w - mx, 0))
            out.blit(src.subsurface((0, sh - my, mx, my)), (0, rect.h - my))
            out.blit(src.subsurface((sw - mx, sh - my, mx, my)), (rect.w - mx, rect.h - my))

            out.blit(pygame.transform.scale(src.subsurface((mx, 0, scw, my)), (cw, my)), (mx, 0))
            out.blit(pygame.transform.scale(src.subsurface((mx, sh - my, scw, my)), (cw, my)), (mx, rect.h - my))
            out.blit(pygame.transform.scale(src.subsurface((0, my, mx, sch)), (mx, ch)), (0, my))
            out.blit(pygame.transform.scale(src.subsurface((sw - mx, my, mx, sch)), (mx, ch)), (rect.w - mx, my))
            out.blit(pygame.transform.scale(src.subsurface((mx, my, scw, sch)), (cw, ch)), (mx, my))
            self._nine_slice_cache[cache_key] = out
            cached = out

        target.blit(cached, rect.topleft)
        return True

    def draw_rpg_bar(
        self,
        target: pygame.Surface,
        bar_key: str,
        rect: pygame.Rect,
        ratio: float,
    ) -> bool:
        """Render a crisp pixel RPG frame + clipped fill bar (boss / hp / mana)."""
        pair = self.bars.get(bar_key)
        if pair is None:
            return False
        frame_src, fill_src = pair
        ratio = max(0.0, min(1.0, ratio))

        f_key = (f"bar_f_{bar_key}", rect.w, rect.h)
        frame_scaled = self._nine_slice_cache.get(f_key)
        if frame_scaled is None:
            frame_scaled = pygame.transform.scale(frame_src, (rect.w, rect.h))
            self._nine_slice_cache[f_key] = frame_scaled

        fill_key = (f"bar_fill_{bar_key}", rect.w, rect.h)
        fill_scaled = self._nine_slice_cache.get(fill_key)
        if fill_scaled is None:
            fill_scaled = pygame.transform.scale(fill_src, (rect.w, rect.h))
            self._nine_slice_cache[fill_key] = fill_scaled

        target.blit(frame_scaled, rect.topleft)
        if ratio > 0.005:
            # Leave slight inset for ornate endcaps
            inset = max(6, int(rect.w * 0.035))
            usable_w = max(1, rect.w - 2 * inset)
            clip_w = max(1, int(usable_w * ratio))
            clip_rect = pygame.Rect(inset, 0, clip_w, rect.h)
            target.blit(fill_scaled, (rect.x + inset, rect.y), area=clip_rect)
        return True

    def draw_hand_cursor(self, target: pygame.Surface, pos: Tuple[int, int], t: float, pinching: bool) -> bool:
        if not self.cursor_frames:
            return False
        idx = int(t * (14.0 if pinching else 8.0)) % len(self.cursor_frames)
        img = self.cursor_frames[idx]
        target.blit(img, (pos[0] - img.get_width() // 2, pos[1] - img.get_height() // 2))
        return True
