"""Main Pygame Game Engine & State Machine for THE LAST MAGE."""

from __future__ import annotations

import math
import random
from typing import List, Optional, Set, Tuple

import pygame

from .audio import SoundBank
from .config import (
    ALL_SPELLS_WITH_SECRET,
    ARENA_BOTTOM,
    ARENA_LEFT,
    ARENA_RIGHT,
    ARENA_TOP,
    C_ARCANE,
    C_BG_DARK,
    C_BORDER,
    C_BORDER_GOLD,
    C_CRIMSON,
    C_CYAN,
    C_FIRE,
    C_GOLD,
    C_GREEN,
    C_ICE,
    C_PANEL,
    C_PURPLE,
    C_SHIELD,
    C_TEXT,
    C_TEXT_DIM,
    C_THUNDER,
    FPS,
    GAME_TITLE,
    GESTURE_FIST,
    GESTURE_FOUR,
    GESTURE_LABELS_VI,
    GESTURE_OPEN_PALM,
    GESTURE_PEACE,
    GESTURE_PINCH,
    GESTURE_POINT,
    GESTURE_THREE,
    RELICS,
    SCREEN_H,
    SCREEN_W,
    SPELL_ORDER,
    SPELL_UPGRADE_INFO,
    SPELLS,
    UPGRADEABLE_SPELLS,
)
from .entities import (
    BossEntity,
    CastRingEffect,
    EssencePickup,
    FloatingText,
    LightningEffect,
    MinionEntity,
    Particle,
    PlayerAether,
    Projectile,
    TelegraphZone,
)
from .hand_tracker import HandTracker, HandTrackerState
from .pixel_art import PixelArtBank
from .uxui_assets import DeepNightUXUI
from .story import (
    AETHER_MEMORY_LORE,
    CHAPTERS,
    ENDING_1_LINES,
    ENDING_1_TITLE,
    ENDING_1_TRUE_EXTRA,
    ENDING_2_DARK_EXTRA,
    ENDING_2_LINES,
    ENDING_2_TITLE,
    FINAL_CHOICE_PROMPT,
    MORAL_DARK_REACTION,
    MORAL_LIGHT_REACTION,
    PROLOGUE_LINES,
    DialogueLine,
)


def _load_vi_font(size: int, bold: bool = False) -> pygame.font.Font:
    """Load a crisp TrueType font supporting full Vietnamese diacritics."""
    preferred = ["segoeui", "tahoma", "arial", "dejavusans", "verdana"]
    for name in preferred:
        path = pygame.font.match_font(name, bold=bold)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.SysFont(None, size, bold=bold)


def _wrap_text(text: str, font: pygame.font.Font, max_width: int) -> List[str]:
    lines: List[str] = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        cur = ""
        for w in words:
            test = f"{cur} {w}".strip()
            if font.size(test)[0] <= max_width:
                cur = test
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
    return lines


class Button:
    """Interactive UI button supporting Mouse click, Keyboard focus, and Hand cursor + Pinch/Hover."""

    def __init__(self, rect: pygame.Rect, label: str, sublabel: str = "", accent=C_GOLD) -> None:
        self.rect = rect
        self.label = label
        self.sublabel = sublabel
        self.accent = accent
        self.hovered = False
        self.hand_hold_t = 0.0

    def draw(
        self,
        surface: pygame.Surface,
        font_main: pygame.font.Font,
        font_sub: pygame.font.Font,
        selected: bool = False,
        uxui: Optional[DeepNightUXUI] = None,
    ) -> None:
        active = self.hovered or selected
        drawn_skin = uxui.draw_button_bg(surface, self.rect, active) if uxui is not None else False
        if not drawn_skin:
            bg = (36, 30, 62) if active else (20, 18, 36)
            border = self.accent if active else C_BORDER
            pygame.draw.rect(surface, bg, self.rect, border_radius=8)
            pygame.draw.rect(surface, border, self.rect, 2, border_radius=8)
        elif active:
            pygame.draw.rect(surface, self.accent, self.rect, 2, border_radius=8)

        # Hand hover dwell progress bar
        if self.hand_hold_t > 0.05:
            ratio = min(1.0, self.hand_hold_t / 0.85)
            bar_w = int((self.rect.w - 16) * ratio)
            pygame.draw.rect(
                surface, self.accent, (self.rect.x + 8, self.rect.bottom - 7, bar_w, 3), border_radius=2
            )

        lbl_shadow = font_main.render(self.label, True, (12, 8, 22))
        lbl = font_main.render(self.label, True, C_TEXT if not active else self.accent)
        if self.sublabel:
            sub = font_sub.render(self.sublabel, True, C_TEXT if active else C_TEXT_DIM)
            total_h = lbl.get_height() + 5 + sub.get_height()
            top_y = self.rect.centery - total_h // 2
            surface.blit(lbl_shadow, (self.rect.centerx - lbl.get_width() // 2 + 1, top_y + 1))
            surface.blit(lbl, (self.rect.centerx - lbl.get_width() // 2, top_y))
            surface.blit(sub, (self.rect.centerx - sub.get_width() // 2, top_y + lbl.get_height() + 5))
        else:
            tx = self.rect.centerx - lbl.get_width() // 2
            ty = self.rect.centery - lbl.get_height() // 2
            surface.blit(lbl_shadow, (tx + 1, ty + 1))
            surface.blit(lbl, (tx, ty))


class LastMageGame:
    """Complete game controller for THE LAST MAGE."""

    def __init__(
        self,
        model_path: Optional[str] = None,
        camera_index: int = 0,
        enable_camera: bool = True,
        enable_audio: bool = True,
    ) -> None:
        pygame.init()
        pygame.display.set_caption(GAME_TITLE)
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        self.clock = pygame.time.Clock()
        self.running = True

        # Vietnamese fonts
        self.font_title = _load_vi_font(54, bold=True)
        self.font_h1 = _load_vi_font(34, bold=True)
        self.font_h2 = _load_vi_font(24, bold=True)
        self.font_body = _load_vi_font(20, bold=False)
        self.font_body_b = _load_vi_font(20, bold=True)
        self.font_small = _load_vi_font(15, bold=False)
        self.font_tiny = _load_vi_font(13, bold=True)

        # Subsystems (camera is always enabled + Deep-Night UX/UI graphics pack)
        self.art = PixelArtBank()
        self.uxui = DeepNightUXUI()
        self.sfx = SoundBank(enabled=enable_audio)
        self.tracker = HandTracker(model_path=model_path, camera_index=camera_index)
        if enable_camera:
            self.tracker.start()

        # Game state machine
        self.state = "MENU"
        self.prev_state = "MENU"
        self.time_elapsed = 0.0
        self.show_pip = True  # Always show camera PiP

        # Campaign progression + RPG depth (Ma Thach upgrades, Moral Choices, Secrets & Relics)
        self.current_chapter = 1
        self.fragments = 0
        self.unlocked_spells: Set[str] = {"arcane"}
        self.upgraded_spells: Set[str] = set()
        self.magic_stones: int = 0
        self.light_score: int = 0
        self.dark_score: int = 0
        self.boss_choices: dict[int, str] = {}
        self.collected_memories: Set[int] = set()
        self.collected_relics: Set[str] = set()
        self.secret_return_state: str = "MENU"
        self.chosen_ending = 1

        # Dialogue & cinematic state
        self.dialogue_lines: List[DialogueLine] = []
        self.dialogue_idx = 0
        self.dialogue_chars = 0.0
        self.dialogue_next_state = "BATTLE"
        self.dialogue_scene_key: Optional[str] = None
        self.dialogue_header = ""
        self.intro_timer = 0.0

        # Battle state
        self.player = PlayerAether()
        self.boss = BossEntity(1)
        self.minions: List[MinionEntity] = []
        self.projectiles: List[Projectile] = []
        self.telegraphs: List[TelegraphZone] = []
        self.particles: List[Particle] = []
        self.lightnings: List[LightningEffect] = []
        self.cast_rings: List[CastRingEffect] = []
        self.pickups: List[EssencePickup] = []
        self.floats: List[FloatingText] = []
        self.screen_shake = 0.0
        self.screen_flash = 0.0
        self.bark_text = ""
        self.bark_timer = 0.0
        self.hint_cooldown = 0.0
        self.mouse_control_active = False

        # Hidden Skill-Unlock Menu (toggled anytime with key H)
        self.hidden_menu_open = False

        # Pre-allocated reusable overlay surfaces (eliminates per-frame full-screen Surface allocation!)
        self._top_hud_bg = pygame.Surface((SCREEN_W, 88), pygame.SRCALPHA).convert_alpha()
        self._top_hud_bg.fill((12, 10, 22, 214))
        self._bot_hud_bg = pygame.Surface((SCREEN_W, 94), pygame.SRCALPHA).convert_alpha()
        self._bot_hud_bg.fill((12, 10, 22, 234))
        self._hdr_bar_bg = pygame.Surface((SCREEN_W, 56), pygame.SRCALPHA).convert_alpha()
        self._hdr_bar_bg.fill((10, 8, 22, 200))
        self._dim_overlay_128 = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA).convert_alpha()
        self._dim_overlay_128.fill((8, 6, 18, 128))
        self._dim_overlay_195 = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA).convert_alpha()
        self._dim_overlay_195.fill((8, 6, 18, 195))
        self._shield_local = pygame.Surface((132, 132), pygame.SRCALPHA).convert_alpha()
        self._flash_overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA).convert_alpha()
        self._flash_overlay.fill((255, 252, 210, 255))

        # Menu / UI state
        self.menu_idx = 0
        self.ambient_dust: List[List[float]] = [
            [random.uniform(0, SCREEN_W), random.uniform(0, SCREEN_H), random.uniform(14, 42), random.uniform(1.5, 3.5)]
            for _ in range(42)
        ]
        self._build_ui_buttons()

    def _build_ui_buttons(self) -> None:
        bw, bh = 390, 56
        cx = SCREEN_W // 2 - bw // 2
        self.menu_buttons = [
            Button(pygame.Rect(cx, 286, bw, bh), "BẮT ĐẦU HÀNH TRÌNH", "Cốt truyện đầy đủ • Chương 1 → 5 + 2 Kết cục", C_GOLD),
            Button(pygame.Rect(cx, 352, bw, bh), "CHỌN CHƯƠNG & TRÙM", "Vào thẳng bất kỳ Chương nào để chiến đấu", C_CYAN),
            Button(pygame.Rect(cx, 418, bw, bh), "CĂN PHÒNG BÍ MẬT (B)", "Nâng cấp Ma Thạch • Cổ Vật • Phép Ẩn • Quá khứ Nox", C_PURPLE),
            Button(pygame.Rect(cx, 484, bw, bh), "PHÒNG THỬ CỬ CHỈ 21 ĐIỂM", "Kiểm tra webcam & luyện cử chỉ phép thuật", C_SHIELD),
            Button(pygame.Rect(cx, 550, bw, bh), "THOÁT GAME", "Đóng trò chơi", C_CRIMSON),
        ]

        self.chapter_buttons: List[Button] = []
        for ch_num in range(1, 6):
            ch = CHAPTERS[ch_num]
            y = 148 + (ch_num - 1) * 84
            self.chapter_buttons.append(
                Button(
                    pygame.Rect(220, y, 840, 70),
                    f"CHƯƠNG {ch.number}: {ch.title_vi.upper()} — Trùm: {ch.boss_name} ({ch.boss_title_vi})",
                    f"Chủ đề: {ch.theme_vi}  •  Phần thưởng: {ch.reward_title_vi}",
                    C_GOLD,
                )
            )
        self.chapter_back_btn = Button(pygame.Rect(490, 588, 300, 54), "QUAY LẠI MENU", "", C_TEXT_DIM)

        # Post-Boss Moral Choice buttons (Free Soul vs Absorb Power)
        self.moral_free_btn = Button(
            pygame.Rect(100, 388, 500, 155),
            "[1] GIẢI THOÁT LINH HỒN",
            "+15 HP tối đa • +15% Hồi Mana • Hướng về Bình Minh Chân Thực",
            C_CYAN,
        )
        self.moral_absorb_btn = Button(
            pygame.Rect(680, 388, 500, 155),
            "[2] HẤP THỤ SỨC MẠNH MA CHỦ",
            "+18% Sát thương Phép • +15% Cộng Hưởng • Dẫn tới Bóng Tối",
            C_PURPLE,
        )

        # Reward screen Secret Room shortcut button
        self.reward_secret_btn = Button(
            pygame.Rect(SCREEN_W // 2 - 320, 606, 300, 52),
            "[B] NÂNG CẤP MA THẠCH",
            "Vào Căn Phòng Bí Mật",
            C_PURPLE,
        )
        self.reward_continue_btn = Button(
            pygame.Rect(SCREEN_W // 2 + 20, 606, 300, 52),
            "[SPACE] TIẾP TỤC HÀNH TRÌNH",
            "Sang chương kế tiếp",
            C_GREEN,
        )

        # Secret Room upgrade buttons (4 Ma Thach upgrades + Hidden Spell + Back)
        self.secret_upg_rects: List[pygame.Rect] = [
            pygame.Rect(42, 166 + i * 102, 380, 88) for i in range(4)
        ]
        self.secret_nova_btn = Button(
            pygame.Rect(448, 490, 384, 72),
            "[U] THỨC TỈNH PHÉP ẨN: TINH VÂN HƯ VÔ",
            "Cần >= 2 Mảnh Ký Ức Aether (Cử chỉ 4 Ngón / Phím 6)",
            C_PURPLE,
        )
        self.secret_back_btn = Button(pygame.Rect(490, 628, 300, 48), "[ESC / B] QUAY LẠI", "", C_GOLD)

        self.choice_btn_1 = Button(
            pygame.Rect(110, 400, 480, 145),
            "PHÁ HỦY TRÁI TIM VĨNH CỬU",
            "Kết Cục 1: BÌNH MINH MỚI — Giải phóng mọi linh hồn",
            C_GOLD,
        )
        self.choice_btn_2 = Button(
            pygame.Rect(690, 400, 480, 145),
            "KHÔI PHỤC TRÁI TIM VĨNH CỬU",
            "Kết Cục 2: VƯƠNG QUỐC VĨNH HẰNG — Trở thành Nox kế tiếp?",
            C_PURPLE,
        )

        self.defeat_retry_btn = Button(pygame.Rect(340, 430, 270, 62), "CHIẾN ĐẤU LẠI", "Giữ nguyên tiến độ", C_GOLD)
        self.defeat_menu_btn = Button(pygame.Rect(670, 430, 270, 62), "VỀ MENU CHÍNH", "", C_TEXT_DIM)

        # Hidden Menu (key H) buttons — all 6 spells (incl. Hidden Spell!) + Ma Thach/Secrets grant
        mx = SCREEN_W // 2 - 370
        self.hidden_spell_rects: List[pygame.Rect] = [
            pygame.Rect(mx + 26, 146 + i * 62, 688, 54) for i in range(len(ALL_SPELLS_WITH_SECRET))
        ]
        self.hidden_unlock_all_btn = Button(pygame.Rect(mx + 26, 528, 166, 48), "[A] MỞ 6 SKILL", "", C_GOLD)
        self.hidden_refill_btn = Button(pygame.Rect(mx + 202, 528, 166, 48), "[F] ĐẦY HP/MP", "", C_GREEN)
        self.hidden_inf_mana_btn = Button(pygame.Rect(mx + 378, 528, 166, 48), "[G] VÔ HẠN MP", "", C_CYAN)
        self.hidden_secrets_btn = Button(pygame.Rect(mx + 554, 528, 160, 48), "[M] +MA THẠCH", "", C_PURPLE)
        self.hidden_close_btn = Button(pygame.Rect(SCREEN_W // 2 - 120, 588, 240, 42), "[H / ESC] ĐÓNG", "", C_TEXT_DIM)

    # ------------------------------------------------------------------
    # MAIN LOOP
    # ------------------------------------------------------------------
    def run(self) -> None:
        try:
            while self.running:
                dt = min(0.05, self.clock.tick(FPS) / 1000.0)
                self.time_elapsed += dt
                hand_state = self.tracker.get_state()
                self._handle_events(hand_state)
                self._update(dt, hand_state)
                self._render(hand_state)
                pygame.display.flip()
        finally:
            self.tracker.stop()
            pygame.quit()

    def _get_hand_cursor(self, hand_state: HandTrackerState) -> Optional[Tuple[int, int]]:
        if hand_state.move_pos is None:
            return None
        return (int(hand_state.move_pos[0] * SCREEN_W), int(hand_state.move_pos[1] * SCREEN_H))

    # ------------------------------------------------------------------
    # STORY FLOW TRANSITIONS
    # ------------------------------------------------------------------
    def _recompute_player_stats(self) -> None:
        """Apply permanent bonuses from Moral Choices (Free vs Absorb) and Ancient Relics."""
        max_hp = 100.0 + self.light_score * 15.0
        dmg_mult = 1.0 + self.dark_score * 0.12
        mana_mult = 1.0 + self.light_score * 0.15
        res_mult = 1.0 + self.dark_score * 0.15
        poise_mult = 1.0
        reaction_mult = 1.0
        ice_mult = 1.0

        if "arthas_ring" in self.collected_relics:
            max_hp += 20.0
            poise_mult += 0.15
        if "sylva_dew" in self.collected_relics:
            mana_mult += 0.25
            ice_mult += 0.15
        if "ignar_shard" in self.collected_relics:
            reaction_mult += 0.20
        if "lyra_mirror" in self.collected_relics:
            dmg_mult += 0.12

        self.player.max_hp = max_hp
        self.player.hp = min(self.player.max_hp, max(self.player.hp, max_hp))
        self.player.dmg_mult = dmg_mult
        self.player.mana_regen_mult = mana_mult
        self.player.resonance_mult = res_mult
        self.player.poise_mult = poise_mult
        self.player.reaction_mult = reaction_mult
        self.player.ice_mult = ice_mult

    def _open_secret_room(self, return_state: str) -> None:
        self.secret_return_state = return_state
        self.state = "SECRET_ROOM"
        self.sfx.play("secret")

    def _upgrade_spell(self, spell_id: str) -> bool:
        if spell_id not in UPGRADEABLE_SPELLS:
            return False
        if spell_id not in self.unlocked_spells or spell_id in self.upgraded_spells:
            return False
        if self.magic_stones <= 0:
            return False
        self.magic_stones -= 1
        self.upgraded_spells.add(spell_id)
        self.sfx.play("victory")
        return True

    def _unlock_hidden_nova(self) -> bool:
        if "nova" in self.unlocked_spells:
            return True
        if len(self.collected_memories) >= 2:
            self.unlocked_spells.add("nova")
            self.sfx.play("nova")
            return True
        return False

    def _grant_secrets_and_stones(self) -> None:
        self.magic_stones += 4
        for ch_i in range(1, 6):
            self.collected_memories.add(ch_i)
        for rid in RELICS:
            self.collected_relics.add(rid)
        self.unlocked_spells.add("nova")
        self._recompute_player_stats()
        self.sfx.play("secret")

    def _start_new_campaign(self) -> None:
        self.current_chapter = 1
        self.fragments = 0
        self.unlocked_spells = {"arcane"}
        self.upgraded_spells.clear()
        self.magic_stones = 0
        self.light_score = 0
        self.dark_score = 0
        self.boss_choices.clear()
        self._recompute_player_stats()
        self._start_dialogue(
            lines=PROLOGUE_LINES,
            scene_key="prologue",
            header="MỞ ĐẦU — SỰ SỤP ĐỔ CỦA TRÁI TIM VĨNH CỬU",
            next_state="CHAPTER_INTRO",
        )

    def _jump_to_chapter(self, ch_num: int) -> None:
        self.current_chapter = ch_num
        self.fragments = ch_num - 1
        self.unlocked_spells = {"arcane"}
        for prev in range(1, ch_num):
            sp = CHAPTERS[prev].reward_spell
            if sp:
                self.unlocked_spells.add(sp)
        self.magic_stones = max(self.magic_stones, ch_num - 1)
        self._recompute_player_stats()
        self._enter_chapter_intro()

    def _enter_chapter_intro(self) -> None:
        self.state = "CHAPTER_INTRO"
        self.intro_timer = 0.0
        self.sfx.play("ui")

    def _start_dialogue(
        self,
        lines: List[DialogueLine],
        scene_key: Optional[str],
        header: str,
        next_state: str,
    ) -> None:
        self.dialogue_lines = lines
        self.dialogue_idx = 0
        self.dialogue_chars = 0.0
        self.dialogue_scene_key = scene_key
        self.dialogue_header = header
        self.dialogue_next_state = next_state
        self.state = "DIALOGUE"

    def _start_battle(self) -> None:
        self._recompute_player_stats()
        self.player.reset_for_battle()
        self.boss = BossEntity(self.current_chapter)
        self.minions.clear()
        self.projectiles.clear()
        self.telegraphs.clear()
        self.particles.clear()
        self.lightnings.clear()
        self.cast_rings.clear()
        self.pickups.clear()
        self.floats.clear()
        self.screen_shake = 0.0
        self.screen_flash = 0.0
        self.bark_text = ""
        self.bark_timer = 0.0
        self.hint_cooldown = 0.0
        # Spawn 1 initial guardian minion so players immediately feel battlefield depth & auto-aim!
        self.minions.append(MinionEntity(self.current_chapter, 860.0, 220.0))
        self.state = "BATTLE"

    def _advance_dialogue(self) -> None:
        if not self.dialogue_lines:
            return
        cur_text = self.dialogue_lines[self.dialogue_idx].text
        if self.dialogue_chars < len(cur_text) - 1:
            # Reveal full line immediately
            self.dialogue_chars = float(len(cur_text))
            return
        self.sfx.play("ui")
        self.dialogue_idx += 1
        self.dialogue_chars = 0.0
        if self.dialogue_idx >= len(self.dialogue_lines):
            nxt = self.dialogue_next_state
            if nxt == "CHAPTER_INTRO":
                self._enter_chapter_intro()
            elif nxt == "BATTLE":
                self._start_battle()
            elif nxt == "BOSS_CHOICE":
                self.state = "BOSS_CHOICE"
                self.sfx.play("ui")
            elif nxt == "REWARD":
                self.state = "REWARD"
                self.sfx.play("victory")
            elif nxt == "ENDING_DONE":
                self.state = "ENDING_DONE"
            else:
                self.state = "MENU"

    def _on_boss_defeated(self) -> None:
        self.sfx.play("victory")
        ch = CHAPTERS[self.current_chapter]
        self.fragments = max(self.fragments, self.current_chapter)
        self.magic_stones += 1
        if ch.reward_spell:
            self.unlocked_spells.add(ch.reward_spell)
        relic_map = {1: "arthas_ring", 2: "sylva_dew", 3: "ignar_shard", 4: "lyra_mirror", 5: "lyra_mirror"}
        self.collected_relics.add(relic_map[self.current_chapter])
        self._recompute_player_stats()
        self._start_dialogue(
            lines=ch.flashback_lines,
            scene_key=f"flashback_{self.current_chapter}",
            header=ch.flashback_title,
            next_state="BOSS_CHOICE",
        )

    def _apply_boss_moral_choice(self, choice: str) -> None:
        """Apply Free Soul vs Absorb Power choice after defeating each Boss."""
        ch_num = self.current_chapter
        self.boss_choices[ch_num] = choice
        if choice == "free":
            self.light_score += 1
            self.sfx.play("secret")
        else:
            self.dark_score += 1
            self.sfx.play("phase2")
        self._recompute_player_stats()
        self.state = "REWARD"

    def _begin_chapter_dialogue(self) -> None:
        ch = CHAPTERS[self.current_chapter]
        lines = list(ch.pre_battle)
        if self.current_chapter >= 2:
            if self.dark_score > self.light_score:
                lines.insert(1, MORAL_DARK_REACTION)
            elif self.light_score > 0:
                lines.insert(1, MORAL_LIGHT_REACTION)
        self._start_dialogue(
            lines=lines,
            scene_key=None,
            header=f"CHƯƠNG {ch.number} — {ch.title_vi.upper()}",
            next_state="BATTLE",
        )

    def _continue_after_reward(self) -> None:
        self.sfx.play("ui")
        if self.current_chapter < 5:
            self.current_chapter += 1
            self._enter_chapter_intro()
        else:
            self.state = "FINAL_CHOICE"

    def _select_ending(self, ending_num: int) -> None:
        self.chosen_ending = ending_num
        self.sfx.play("victory")
        if ending_num == 1:
            lines = list(ENDING_1_LINES)
            title = ENDING_1_TITLE
            if self.light_score >= self.dark_score and (self.light_score >= 3 or len(self.collected_memories) >= 2):
                lines.append(ENDING_1_TRUE_EXTRA)
                title = "KẾT CỤC CHÂN THỰC: BÌNH MINH VĨNH CỬU (TRUE NEW DAWN)"
            self._start_dialogue(lines=lines, scene_key="ending_1", header=title, next_state="ENDING_DONE")
        else:
            lines = list(ENDING_2_LINES)
            title = ENDING_2_TITLE
            if self.dark_score > self.light_score:
                lines.append(ENDING_2_DARK_EXTRA)
                title = "KẾT CỤC HẮC ÁM: BẠO CHÚA VĨNH HẰNG (DARK ETERNITY)"
            self._start_dialogue(lines=lines, scene_key="ending_2", header=title, next_state="ENDING_DONE")

    # ------------------------------------------------------------------
    # EVENTS & INPUT
    # ------------------------------------------------------------------
    def _handle_events(self, hand_state: HandTrackerState) -> None:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                self.running = False
                return

            if ev.type == pygame.KEYDOWN:
                # Global Secret Hidden Menu toggle (Key H works on ANY screen!)
                if ev.key == pygame.K_h:
                    self.hidden_menu_open = not self.hidden_menu_open
                    self.sfx.play("ui")
                    continue

                if self.hidden_menu_open:
                    if ev.key == pygame.K_ESCAPE:
                        self.hidden_menu_open = False
                        self.sfx.play("ui")
                    elif ev.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6):
                        self._toggle_spell_unlock(ALL_SPELLS_WITH_SECRET[ev.key - pygame.K_1])
                    elif ev.key == pygame.K_a:
                        self._unlock_all_spells()
                    elif ev.key == pygame.K_f:
                        self._refill_vitals()
                    elif ev.key == pygame.K_g:
                        self.player.infinite_mana = not self.player.infinite_mana
                        if self.player.infinite_mana:
                            self.player.mana = self.player.max_mana
                        self.sfx.play("ui")
                    elif ev.key == pygame.K_m:
                        self._grant_secrets_and_stones()
                    continue

                if self.state == "MENU":
                    if ev.key in (pygame.K_UP, pygame.K_w):
                        self.menu_idx = (self.menu_idx - 1) % len(self.menu_buttons)
                        self.sfx.play("ui")
                    elif ev.key in (pygame.K_DOWN, pygame.K_s):
                        self.menu_idx = (self.menu_idx + 1) % len(self.menu_buttons)
                        self.sfx.play("ui")
                    elif ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self._trigger_menu_option(self.menu_idx)
                    elif ev.key == pygame.K_b:
                        self._open_secret_room("MENU")
                    elif ev.key == pygame.K_ESCAPE:
                        self.running = False

                elif self.state == "SECRET_ROOM":
                    if ev.key in (pygame.K_ESCAPE, pygame.K_b):
                        self.state = self.secret_return_state
                        self.sfx.play("ui")
                    elif ev.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                        self._upgrade_spell(UPGRADEABLE_SPELLS[ev.key - pygame.K_1])
                    elif ev.key == pygame.K_u:
                        self._unlock_hidden_nova()

                elif self.state == "BOSS_CHOICE":
                    if ev.key == pygame.K_1:
                        self._apply_boss_moral_choice("free")
                    elif ev.key == pygame.K_2:
                        self._apply_boss_moral_choice("absorb")

                elif self.state == "CHAPTER_SELECT":
                    if ev.key == pygame.K_ESCAPE:
                        self.state = "MENU"
                    elif ev.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5):
                        self._jump_to_chapter(ev.key - pygame.K_0)

                elif self.state == "GESTURE_LAB":
                    if ev.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                        self.state = "MENU"

                elif self.state == "CHAPTER_INTRO":
                    if ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self._begin_chapter_dialogue()

                elif self.state == "DIALOGUE":
                    if ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self._advance_dialogue()
                    elif ev.key == pygame.K_ESCAPE and self.dialogue_next_state == "BATTLE":
                        self._start_battle()

                elif self.state == "REWARD":
                    if ev.key == pygame.K_b:
                        self._open_secret_room("REWARD")
                    elif ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self._continue_after_reward()

                elif self.state == "FINAL_CHOICE":
                    if ev.key == pygame.K_1:
                        self._select_ending(1)
                    elif ev.key == pygame.K_2:
                        self._select_ending(2)

                elif self.state == "ENDING_DONE":
                    if ev.key == pygame.K_r:
                        self.state = "FINAL_CHOICE"
                    elif ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
                        self.state = "MENU"

                elif self.state == "DEFEAT":
                    if ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_r):
                        self._start_battle()
                    elif ev.key == pygame.K_ESCAPE:
                        self.state = "MENU"

                elif self.state == "BATTLE":
                    if ev.key == pygame.K_ESCAPE:
                        self.prev_state = "BATTLE"
                        self.state = "PAUSE"
                    elif ev.key == pygame.K_1:
                        self._cast_spell("arcane")
                    elif ev.key == pygame.K_2:
                        self._cast_spell("fireball")
                    elif ev.key == pygame.K_3:
                        self._cast_spell("ice_arrow")
                    elif ev.key == pygame.K_4:
                        self._cast_spell("thunder")
                    elif ev.key == pygame.K_6:
                        self._cast_spell("nova")
                    elif ev.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                        keys = pygame.key.get_pressed()
                        dx = float(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - float(keys[pygame.K_a] or keys[pygame.K_LEFT])
                        dy = float(keys[pygame.K_s] or keys[pygame.K_DOWN]) - float(keys[pygame.K_w] or keys[pygame.K_UP])
                        if self.player.trigger_dash((dx, dy)):
                            self.sfx.play("ui")
                            self.cast_rings.append(CastRingEffect(self.player.x, self.player.y, C_CYAN, 12, 46, 0.22, 0.22))

                elif self.state == "PAUSE":
                    if ev.key == pygame.K_ESCAPE:
                        self.state = "BATTLE"
                    elif ev.key == pygame.K_m:
                        self.state = "MENU"
                    elif ev.key == pygame.K_r:
                        self._start_battle()

            elif ev.type == pygame.MOUSEBUTTONDOWN:
                mx, my = ev.pos
                if self.hidden_menu_open and ev.button == 1:
                    self._handle_hidden_menu_click(mx, my)
                    continue
                if self.state == "MENU" and ev.button == 1:
                    for idx, btn in enumerate(self.menu_buttons):
                        if btn.rect.collidepoint(mx, my):
                            self._trigger_menu_option(idx)
                            break
                elif self.state == "CHAPTER_SELECT" and ev.button == 1:
                    for idx, btn in enumerate(self.chapter_buttons):
                        if btn.rect.collidepoint(mx, my):
                            self._jump_to_chapter(idx + 1)
                            return
                    if self.chapter_back_btn.rect.collidepoint(mx, my):
                        self.state = "MENU"
                elif self.state == "GESTURE_LAB" and ev.button == 1:
                    if self.chapter_back_btn.rect.collidepoint(mx, my):
                        self.state = "MENU"
                elif self.state == "CHAPTER_INTRO" and ev.button == 1:
                    self._begin_chapter_dialogue()
                elif self.state == "BOSS_CHOICE" and ev.button == 1:
                    if self.moral_free_btn.rect.collidepoint(mx, my):
                        self._apply_boss_moral_choice("free")
                    elif self.moral_absorb_btn.rect.collidepoint(mx, my):
                        self._apply_boss_moral_choice("absorb")
                elif self.state == "SECRET_ROOM" and ev.button == 1:
                    for idx, r in enumerate(self.secret_upg_rects):
                        if r.collidepoint(mx, my):
                            self._upgrade_spell(UPGRADEABLE_SPELLS[idx])
                            break
                    if self.secret_nova_btn.rect.collidepoint(mx, my):
                        self._unlock_hidden_nova()
                    elif self.secret_back_btn.rect.collidepoint(mx, my):
                        self.state = self.secret_return_state
                        self.sfx.play("ui")
                elif self.state == "DIALOGUE" and ev.button == 1:
                    self._advance_dialogue()
                elif self.state == "REWARD" and ev.button == 1:
                    if self.reward_secret_btn.rect.collidepoint(mx, my):
                        self._open_secret_room("REWARD")
                    else:
                        self._continue_after_reward()
                elif self.state == "FINAL_CHOICE" and ev.button == 1:
                    if self.choice_btn_1.rect.collidepoint(mx, my):
                        self._select_ending(1)
                    elif self.choice_btn_2.rect.collidepoint(mx, my):
                        self._select_ending(2)
                elif self.state == "ENDING_DONE" and ev.button == 1:
                    self.state = "MENU"
                elif self.state == "DEFEAT" and ev.button == 1:
                    if self.defeat_retry_btn.rect.collidepoint(mx, my):
                        self._start_battle()
                    elif self.defeat_menu_btn.rect.collidepoint(mx, my):
                        self.state = "MENU"
                elif self.state == "BATTLE":
                    if ev.button == 1:
                        self._cast_spell("arcane")
                    elif ev.button == 3:
                        self._cast_spell("fireball")

        # Hand Pinch trigger for dialogue / intros / rewards (disabled while hidden menu open)
        if hand_state.pinch_just_pressed and not self.hidden_menu_open:
            if self.state == "DIALOGUE":
                self._advance_dialogue()
            elif self.state == "CHAPTER_INTRO":
                self._begin_chapter_dialogue()
            elif self.state == "ENDING_DONE":
                self.state = "MENU"

    def _toggle_spell_unlock(self, spell_id: str) -> None:
        if spell_id in self.unlocked_spells:
            self.unlocked_spells.remove(spell_id)
        else:
            self.unlocked_spells.add(spell_id)
        self.sfx.play("ui")

    def _unlock_all_spells(self) -> None:
        for sp_id in ALL_SPELLS_WITH_SECRET:
            self.unlocked_spells.add(sp_id)
        self.sfx.play("victory")

    def _refill_vitals(self) -> None:
        self.player.hp = self.player.max_hp
        self.player.mana = self.player.max_mana
        self.sfx.play("victory")

    def _handle_hidden_menu_click(self, mx: int, my: int) -> None:
        for idx, r in enumerate(self.hidden_spell_rects):
            if r.collidepoint(mx, my):
                self._toggle_spell_unlock(ALL_SPELLS_WITH_SECRET[idx])
                return
        if self.hidden_unlock_all_btn.rect.collidepoint(mx, my):
            self._unlock_all_spells()
        elif self.hidden_refill_btn.rect.collidepoint(mx, my):
            self._refill_vitals()
        elif self.hidden_inf_mana_btn.rect.collidepoint(mx, my):
            self.player.infinite_mana = not self.player.infinite_mana
            if self.player.infinite_mana:
                self.player.mana = self.player.max_mana
            self.sfx.play("ui")
        elif self.hidden_secrets_btn.rect.collidepoint(mx, my):
            self._grant_secrets_and_stones()
        elif self.hidden_close_btn.rect.collidepoint(mx, my):
            self.hidden_menu_open = False
            self.sfx.play("ui")

    def _trigger_menu_option(self, idx: int) -> None:
        self.sfx.play("ui")
        if idx == 0:
            self._start_new_campaign()
        elif idx == 1:
            self.state = "CHAPTER_SELECT"
        elif idx == 2:
            self._open_secret_room("MENU")
        elif idx == 3:
            self.state = "GESTURE_LAB"
        elif idx == 4:
            self.running = False

    # ------------------------------------------------------------------
    # UPDATE
    # ------------------------------------------------------------------
    def _update(self, dt: float, hand_state: HandTrackerState) -> None:
        # Update ambient drifting motes
        for p in self.ambient_dust:
            p[1] -= p[2] * dt
            p[0] += math.sin(self.time_elapsed * 1.4 + p[3]) * 10 * dt
            if p[1] < -10:
                p[1] = SCREEN_H + 10
                p[0] = random.uniform(0, SCREEN_W)

        hand_cursor = self._get_hand_cursor(hand_state)
        mouse_pos = pygame.mouse.get_pos()

        # When Hidden Menu (H) is open, pause underlying gameplay & allow hand/mouse interaction
        if self.hidden_menu_open:
            action_btns = [
                self.hidden_unlock_all_btn,
                self.hidden_refill_btn,
                self.hidden_inf_mana_btn,
                self.hidden_secrets_btn,
                self.hidden_close_btn,
            ]

            def on_hidden_action(idx: int) -> None:
                if idx == 0:
                    self._unlock_all_spells()
                elif idx == 1:
                    self._refill_vitals()
                elif idx == 2:
                    self.player.infinite_mana = not self.player.infinite_mana
                    if self.player.infinite_mana:
                        self.player.mana = self.player.max_mana
                    self.sfx.play("ui")
                elif idx == 3:
                    self._grant_secrets_and_stones()
                else:
                    self.hidden_menu_open = False
                    self.sfx.play("ui")

            self._update_button_list(action_btns, mouse_pos, hand_cursor, hand_state, dt, on_hidden_action)
            if hand_cursor is not None and hand_state.pinch_just_pressed:
                self._handle_hidden_menu_click(hand_cursor[0], hand_cursor[1])
            return

        if self.state == "MENU":
            self._update_button_list(self.menu_buttons, mouse_pos, hand_cursor, hand_state, dt, self._trigger_menu_option)

        elif self.state == "CHAPTER_SELECT":
            all_btns = self.chapter_buttons + [self.chapter_back_btn]

            def on_ch_click(i: int) -> None:
                if i < 5:
                    self._jump_to_chapter(i + 1)
                else:
                    self.state = "MENU"

            self._update_button_list(all_btns, mouse_pos, hand_cursor, hand_state, dt, on_ch_click)

        elif self.state == "GESTURE_LAB":
            self._update_button_list(
                [self.chapter_back_btn], mouse_pos, hand_cursor, hand_state, dt, lambda _: setattr(self, "state", "MENU")
            )

        elif self.state == "CHAPTER_INTRO":
            self.intro_timer += dt
            if self.intro_timer >= 3.2:
                self._begin_chapter_dialogue()

        elif self.state == "BOSS_CHOICE":
            self._update_button_list(
                [self.moral_free_btn, self.moral_absorb_btn],
                mouse_pos,
                hand_cursor,
                hand_state,
                dt,
                lambda i: self._apply_boss_moral_choice("free" if i == 0 else "absorb"),
            )

        elif self.state == "REWARD":
            self._update_button_list(
                [self.reward_secret_btn, self.reward_continue_btn],
                mouse_pos,
                hand_cursor,
                hand_state,
                dt,
                lambda i: self._open_secret_room("REWARD") if i == 0 else self._continue_after_reward(),
            )

        elif self.state == "SECRET_ROOM":
            self._update_button_list(
                [self.secret_nova_btn, self.secret_back_btn],
                mouse_pos,
                hand_cursor,
                hand_state,
                dt,
                lambda i: self._unlock_hidden_nova() if i == 0 else setattr(self, "state", self.secret_return_state),
            )
            if hand_cursor is not None and hand_state.pinch_just_pressed:
                for idx, r in enumerate(self.secret_upg_rects):
                    if r.collidepoint(hand_cursor):
                        self._upgrade_spell(UPGRADEABLE_SPELLS[idx])
                        break

        elif self.state == "DIALOGUE":
            if self.dialogue_lines:
                cur_text = self.dialogue_lines[self.dialogue_idx].text
                self.dialogue_chars = min(float(len(cur_text)), self.dialogue_chars + 42.0 * dt)

        elif self.state == "FINAL_CHOICE":
            self._update_button_list(
                [self.choice_btn_1, self.choice_btn_2],
                mouse_pos,
                hand_cursor,
                hand_state,
                dt,
                lambda i: self._select_ending(i + 1),
            )

        elif self.state == "DEFEAT":
            self._update_button_list(
                [self.defeat_retry_btn, self.defeat_menu_btn],
                mouse_pos,
                hand_cursor,
                hand_state,
                dt,
                lambda i: self._start_battle() if i == 0 else setattr(self, "state", "MENU"),
            )

        elif self.state == "BATTLE":
            self._update_battle(dt, hand_state)

    def _update_button_list(
        self,
        buttons: List[Button],
        mouse_pos: Tuple[int, int],
        hand_cursor: Optional[Tuple[int, int]],
        hand_state: HandTrackerState,
        dt: float,
        on_activate,
    ) -> None:
        for idx, btn in enumerate(buttons):
            m_hov = btn.rect.collidepoint(mouse_pos)
            h_hov = hand_cursor is not None and btn.rect.collidepoint(hand_cursor)
            btn.hovered = m_hov or h_hov
            if h_hov:
                if hand_state.pinch_just_pressed:
                    btn.hand_hold_t = 0.0
                    on_activate(idx)
                    return
                btn.hand_hold_t += dt
                if btn.hand_hold_t >= 0.85:
                    btn.hand_hold_t = 0.0
                    on_activate(idx)
                    return
            else:
                btn.hand_hold_t = max(0.0, btn.hand_hold_t - dt * 2.0)

    # ------------------------------------------------------------------
    # BATTLE LOGIC & SPELL CASTING
    # ------------------------------------------------------------------
    # ------------------------------------------------------------------
    # SMART 100% AUTO-AIM & ELEMENTAL SYNERGY SYSTEM
    # ------------------------------------------------------------------
    def _select_auto_aim_target(self, prefer_minion_range: float = 440.0):
        """Automatically lock onto the highest-priority live enemy (nearby Minion or Boss)."""
        best_minion: Optional[MinionEntity] = None
        best_dist = 1e9
        for m in self.minions:
            if m.hp <= 0:
                continue
            d = math.hypot(m.x - self.player.x, m.y - self.player.y)
            if d < best_dist:
                best_dist = d
                best_minion = m
        if best_minion is not None and best_dist <= prefer_minion_range:
            return best_minion
        return self.boss

    def _nearest_enemy_pos(self, x: float, y: float) -> Tuple[float, float]:
        """Return position of closest live enemy (Minion or Boss) for homing projectiles."""
        best_pos = (self.boss.x, self.boss.y)
        best_d = math.hypot(self.boss.x - x, self.boss.y - y)
        for m in self.minions:
            if m.hp <= 0:
                continue
            d = math.hypot(m.x - x, m.y - y)
            if d < best_d * 0.88:
                best_d = d
                best_pos = (m.x, m.y)
        return best_pos

    def _build_lightning_bolt(self, x1: float, y1: float, x2: float, y2: float) -> List[Tuple[int, int]]:
        pts = [(int(x1), int(y1))]
        for step in range(1, 7):
            t = step / 7.0
            jx = int(x1 + (x2 - x1) * t + random.randint(-22, 22))
            jy = int(y1 + (y2 - y1) * t + random.randint(-12, 12))
            pts.append((jx, jy))
        pts.append((int(x2), int(y2)))
        return pts

    def _apply_damage_to_minion(self, minion: MinionEntity, dmg: float, element: str, color: Tuple[int, int, int]) -> None:
        if minion.hp <= 0:
            return
        bonus = 1.20 if self.player.is_overdrive else 1.0
        reaction_txt = ""
        reaction_col = color

        # Elemental Reactions on Minion!
        if element == "fire" and minion.slow_timer > 0:
            bonus *= 1.35
            minion.slow_timer = 0.0
            reaction_txt = "TAN CHẢY!"
            reaction_col = C_GOLD
            self.cast_rings.append(CastRingEffect(minion.x, minion.y, C_FIRE, 12, 72, 0.28, 0.28))
        elif element == "thunder" and minion.slow_timer > 0:
            bonus *= 1.30
            minion.slow_timer = 0.0
            reaction_txt = "SIÊU DẪN!"
            reaction_col = C_ICE
            self.cast_rings.append(CastRingEffect(minion.x, minion.y, C_ICE, 12, 78, 0.28, 0.28))
        elif element == "thunder" and minion.burn_timer > 0:
            bonus *= 1.30
            minion.burn_timer = 0.0
            reaction_txt = "QUÁ TẢI!"
            reaction_col = C_THUNDER
            self.cast_rings.append(CastRingEffect(minion.x, minion.y, C_THUNDER, 14, 86, 0.30, 0.30))

        final_dmg = dmg * bonus * self.player.dmg_mult * (self.player.ice_mult if element == "ice" else 1.0)
        minion.hp -= final_dmg
        minion.hit_flash = 0.14
        if element == "ice":
            minion.slow_timer = 3.2
            # Upgraded Ice Arrow freezes minions completely solid!
            if "ice_arrow" in self.upgraded_spells:
                minion.freeze_timer = 2.2
                self._add_float_text(minion.x, minion.y - 42, "ĐÓNG BĂNG!", C_ICE, life=0.8)
        elif element == "fire":
            minion.burn_timer = 3.6

        if self.player.add_combo(6.5):
            self.sfx.play("victory")
            self.floats.append(FloatingText(self.player.x, self.player.y - 52, "THỨC TỈNH MA LỰC!", C_GOLD, life=1.3, big=True))
            self.cast_rings.append(CastRingEffect(self.player.x, self.player.y, C_GOLD, 16, 110, 0.36, 0.36))

        self.sfx.play("hit_boss")
        self.floats.append(FloatingText(minion.x, minion.y - 24, f"-{int(final_dmg)}", reaction_col))
        if reaction_txt:
            self.floats.append(FloatingText(minion.x, minion.y - 48, reaction_txt, reaction_col, life=1.1, big=True))

        if minion.hp <= 0:
            self._spawn_particles(minion.x, minion.y, minion.color, 18)
            self.cast_rings.append(CastRingEffect(minion.x, minion.y, minion.color, 10, 56, 0.26, 0.26))
            # Reward player for slaying minions: chance to drop HP or Mana potion!
            if random.random() < 0.65:
                kind = "hp" if self.player.hp < 70 else "mana"
                self.pickups.append(EssencePickup(minion.x, minion.y, kind))

    def _cast_spell(self, spell_id: str, aim_dir: Optional[Tuple[float, float]] = None) -> bool:
        sp = SPELLS[spell_id]
        if spell_id not in self.unlocked_spells:
            if self.hint_cooldown <= 0:
                self.hint_cooldown = 1.6
                self.floats.append(
                    FloatingText(self.player.x, self.player.y - 44, f"Chưa mở {sp['name']}! (Phím H)", C_GOLD)
                )
            return False
        if self.player.cooldowns[spell_id] > 0:
            return False
        if not self.player.infinite_mana and self.player.mana < sp["mana_cost"]:
            if self.hint_cooldown <= 0:
                self.hint_cooldown = 1.2
                self.floats.append(FloatingText(self.player.x, self.player.y - 44, "Thiếu Mana!", C_CYAN))
            return False

        if not self.player.infinite_mana:
            self.player.mana -= sp["mana_cost"]
        self.player.cooldowns[spell_id] = sp["cooldown"]
        self.player.cast_anim_timer = 0.44

        # 100% Smart Auto-Aim directly at locked Minion or Boss!
        target = self._select_auto_aim_target()
        dx = target.x - self.player.x
        dy = target.y - self.player.y
        d = max(1.0, math.hypot(dx, dy))
        dir_x, dir_y = dx / d, dy / d
        base_ang = math.atan2(dir_y, dir_x)
        px, py = self.player.x + dir_x * 28, self.player.y + dir_y * 28

        # Visual cast ring around Aether for instant crisp spell feedback
        self.cast_rings.append(CastRingEffect(self.player.x, self.player.y, sp["color"], 14, 44, 0.20, 0.20))

        if spell_id == "arcane":
            self.sfx.play("arcane")
            self.projectiles.append(
                Projectile(
                    px, py, dir_x * 610, dir_y * 610, 9, sp["damage"],
                    "player", "arcane", C_ARCANE, homing=4.4, element="arcane"
                )
            )
        elif spell_id == "fireball":
            self.sfx.play("fireball")
            self.screen_shake = max(self.screen_shake, 0.14)
            self.projectiles.append(
                Projectile(
                    px, py, dir_x * 485, dir_y * 485, 18, sp["damage"],
                    "player", "fireball", C_FIRE, homing=3.4, element="fire", destructible=False
                )
            )
            self._spawn_particles(px, py, C_FIRE, 12)
        elif spell_id == "ice_arrow":
            self.sfx.play("ice_arrow")
            for offset in (-0.18, 0.0, 0.18):
                a = base_ang + offset
                self.projectiles.append(
                    Projectile(
                        px, py, math.cos(a) * 560, math.sin(a) * 560, 9, sp["damage"],
                        "player", "ice", C_ICE, homing=4.8, element="ice", slow_boss=True
                    )
                )
        elif spell_id == "thunder":
            self.sfx.play("thunder")
            self.screen_shake = max(self.screen_shake, 0.30)
            self.screen_flash = 0.22
            upg_th = "thunder" in self.upgraded_spells
            tx, ty = target.x, target.y
            self.lightnings.append(LightningEffect(self._build_lightning_bolt(tx, ARENA_TOP - 20, tx, ty), C_THUNDER))
            if upg_th:
                self.lightnings.append(LightningEffect(self._build_lightning_bolt(tx + 24, ARENA_TOP - 20, tx, ty), C_CYAN))
            self.cast_rings.append(CastRingEffect(tx, ty, C_THUNDER, 22, 130 if upg_th else 112, 0.32, 0.32))
            self._spawn_particles(tx, ty, C_THUNDER, 26)

            th_dmg = sp["damage"] * (1.28 if upg_th else 1.0)
            if isinstance(target, MinionEntity):
                self._apply_damage_to_minion(target, th_dmg, "thunder", C_THUNDER)
                self.lightnings.append(LightningEffect(self._build_lightning_bolt(tx, ty, self.boss.x, self.boss.y), C_CYAN, 0.28, 0.28))
                self._damage_boss(th_dmg * 0.72, C_THUNDER, element="thunder", poise_dmg=20.0, stagger=True)
                if upg_th:
                    for m in self.minions:
                        if m is not target and m.hp > 0:
                            self.lightnings.append(LightningEffect(self._build_lightning_bolt(tx, ty, m.x, m.y), C_THUNDER, 0.26, 0.26))
                            self._apply_damage_to_minion(m, th_dmg * 0.75, "thunder", C_THUNDER)
            else:
                self._damage_boss(th_dmg, C_THUNDER, element="thunder", poise_dmg=28.0 if upg_th else 24.0, stagger=True)
                # Upgraded Thunder chains to EVERY live minion on screen!
                chain_list = self.minions if upg_th else self.minions[:3]
                for m in chain_list:
                    if m.hp > 0:
                        self.lightnings.append(LightningEffect(self._build_lightning_bolt(tx, ty, m.x, m.y), C_CYAN, 0.28, 0.28))
                        self._apply_damage_to_minion(m, th_dmg * 0.75, "thunder", C_THUNDER)

            # Thunder protective pulse clears nearby boss projectiles around Aether!
            cleared = []
            for ep in self.projectiles:
                if ep.owner == "boss" and ep.destructible and math.hypot(ep.x - self.player.x, ep.y - self.player.y) < 120:
                    self._spawn_particles(ep.x, ep.y, C_THUNDER, 6)
                else:
                    cleared.append(ep)
            self.projectiles = cleared
        elif spell_id == "nova":
            # HIDDEN SPELL: ARCANE NOVA (4 Fingers / Key 6) — Cosmic screen-wide purge & nuke!
            self.sfx.play("nova")
            self.screen_shake = 0.48
            self.screen_flash = 0.30
            self.cast_rings.append(CastRingEffect(self.player.x, self.player.y, C_PURPLE, 24, 520, 0.50, 0.50))
            self.cast_rings.append(CastRingEffect(self.player.x, self.player.y, C_GOLD, 16, 420, 0.44, 0.44))
            self._add_float_text(self.player.x, self.player.y - 54, "TINH VÂN HƯ VÔ!", C_PURPLE, life=1.3, big=True)
            # Erase ALL boss projectiles on screen!
            kept = []
            for ep in self.projectiles:
                if ep.owner == "boss":
                    self._spawn_particles(ep.x, ep.y, C_PURPLE, 5)
                else:
                    kept.append(ep)
            self.projectiles = kept
            # Strike Boss & EVERY minion with cosmic damage + massive poise break
            self._damage_boss(sp["damage"], C_PURPLE, element="thunder", poise_dmg=48.0, stagger=True)
            for m in self.minions:
                if m.hp > 0:
                    self._apply_damage_to_minion(m, sp["damage"] * 0.85, "thunder", C_PURPLE)
        return True

    def _spawn_fireball_cluster(self, x: float, y: float, base_dmg: float) -> None:
        """Upgraded Fireball: bursts into 5 homing mini-fireballs!"""
        for i in range(5):
            ang = i * (math.tau / 5) + random.uniform(-0.15, 0.15)
            self.projectiles.append(
                Projectile(
                    x, y, math.cos(ang) * 350, math.sin(ang) * 350,
                    9, max(10, int(base_dmg * 0.36)), "player", "mini_fire", C_FIRE,
                    life=2.4, homing=5.2, element="fire", destructible=False
                )
            )

    def _fire_shield_counter_bolts(self) -> None:
        """Upgraded Shield: fires 2 homing counter-bolts returning damage to Boss/Minion!"""
        rt = self._select_auto_aim_target()
        ang0 = math.atan2(rt.y - self.player.y, rt.x - self.player.x)
        for off in (-0.22, 0.22):
            a = ang0 + off
            self.projectiles.append(
                Projectile(
                    self.player.x, self.player.y, math.cos(a) * 580, math.sin(a) * 580,
                    8, 18, "player", "reflected", C_SHIELD, life=3.0, homing=5.2, element="shield"
                )
            )

    def _damage_boss(
        self,
        dmg: float,
        color: Tuple[int, int, int],
        element: str = "arcane",
        slow: bool = False,
        burn: bool = False,
        poise_dmg: float = 4.0,
        stagger: bool = False,
    ) -> None:
        mult = (1.20 if self.player.is_overdrive else 1.0) * self.player.dmg_mult
        if element == "ice":
            mult *= self.player.ice_mult
        reaction_txt = ""
        reaction_col = color
        extra_poise = poise_dmg * self.player.poise_mult

        # Elemental Reactions on Boss (boosted by Ignar's Relic!)
        if element == "fire" and self.boss.slow_timer > 0:
            mult *= 1.35 * self.player.reaction_mult
            self.boss.slow_timer = 0.0
            extra_poise += 16.0
            reaction_txt = "TAN CHẢY! (+35%)"
            reaction_col = C_GOLD
            self.cast_rings.append(CastRingEffect(self.boss.x, self.boss.y, C_FIRE, 24, 128, 0.34, 0.34))
        elif element == "thunder" and self.boss.slow_timer > 0:
            mult *= 1.30 * self.player.reaction_mult
            self.boss.slow_timer = 0.0
            extra_poise += 20.0
            reaction_txt = "SIÊU DẪN! (+30%)"
            reaction_col = C_ICE
            self.cast_rings.append(CastRingEffect(self.boss.x, self.boss.y, C_ICE, 24, 134, 0.34, 0.34))
            for m in self.minions:
                if m.hp > 0:
                    self.lightnings.append(LightningEffect(self._build_lightning_bolt(self.boss.x, self.boss.y, m.x, m.y), C_ICE, 0.30, 0.30))
                    self._apply_damage_to_minion(m, 28, "ice", C_ICE)
        elif element == "thunder" and self.boss.burn_timer > 0:
            mult *= 1.30 * self.player.reaction_mult
            self.boss.burn_timer = 0.0
            extra_poise += 24.0
            reaction_txt = "QUÁ TẢI! (+30%)"
            reaction_col = C_THUNDER
            self.screen_shake = max(self.screen_shake, 0.26)
            self.cast_rings.append(CastRingEffect(self.boss.x, self.boss.y, C_THUNDER, 26, 150, 0.36, 0.36))

        final_dmg = dmg * mult
        new_phase, just_broken, just_transformed = self.boss.take_damage(
            final_dmg,
            slow=(slow or element == "ice"),
            strong_slow=(element == "ice" and "ice_arrow" in self.upgraded_spells),
            burn=(burn or element == "fire"),
            poise_dmg=extra_poise,
            stagger=stagger,
        )
        if self.player.add_combo(4.5 if element == "arcane" else 7.0):
            self.sfx.play("victory")
            self.floats.append(FloatingText(self.player.x, self.player.y - 52, "THỨC TỈNH MA LỰC!", C_GOLD, life=1.3, big=True))
            self.cast_rings.append(CastRingEffect(self.player.x, self.player.y, C_GOLD, 16, 110, 0.36, 0.36))

        self.sfx.play("hit_boss")
        dmg_str = f"-{int(final_dmg)}!" if self.boss.is_broken else f"-{int(final_dmg)}"
        self._add_float_text(
            self.boss.x + random.randint(-30, 30),
            self.boss.y - 54,
            dmg_str,
            C_GOLD if self.boss.is_broken else reaction_col,
            big=bool(reaction_txt or self.boss.is_broken),
        )
        if reaction_txt:
            self._add_float_text(self.boss.x, self.boss.y - 84, reaction_txt, reaction_col, life=1.15, big=True)
        if just_broken:
            self.sfx.play("phase2")
            self.screen_shake = 0.35
            self.cast_rings.append(CastRingEffect(self.boss.x, self.boss.y, C_CYAN, 20, 165, 0.42, 0.42))
            self._add_float_text(self.boss.x, self.boss.y - 112, "PHÁ GIÁP! (+35% ST)", C_CYAN, life=1.6, big=True)

        # DRAMATIC FORM II TRANSFORMATION AT <= 50% HP (VFX + Sound + Second Form!)
        if just_transformed:
            self.sfx.play("transform")
            self.screen_shake = 0.72
            self.screen_flash = 0.30
            f2_name = BossEntity.FORM2_NAMES[self.current_chapter]
            self.bark_text = f"BIẾN HÓA HÌNH DẠNG II — {f2_name}!"
            self.bark_timer = 4.6
            self.cast_rings.append(CastRingEffect(self.boss.x, self.boss.y, C_GOLD, 24, 240, 0.55, 0.55))
            self.cast_rings.append(CastRingEffect(self.boss.x, self.boss.y, self.boss.accent_color, 18, 190, 0.45, 0.45))
            self._add_float_text(self.boss.x, self.boss.y - 120, "BIẾN HÓA HÌNH DẠNG II!", C_GOLD, life=2.0, big=True)
            # Clear nearby player bullets during dramatic transformation
            self.projectiles = [p for p in self.projectiles if p.owner != "player"]

        if new_phase == 2:
            self.sfx.play("phase2")
            self.screen_shake = max(self.screen_shake, 0.36)
            if not just_transformed:
                self.bark_text = CHAPTERS[self.current_chapter].phase2_bark
                self.bark_timer = 4.2
            self._spawn_particles(self.boss.x, self.boss.y, self.boss.accent_color, 34)
            for off_y in (-110, 110):
                self.minions.append(MinionEntity(self.current_chapter, max(440, self.boss.x - 120), max(140, min(560, self.boss.y + off_y))))
        elif new_phase == 3:
            self.sfx.play("ultimate")
            self.screen_shake = max(self.screen_shake, 0.48)
            self.bark_text = f"GIAI ĐOẠN III (30% HP) — {CHAPTERS[self.current_chapter].boss_name} MỞ CHIÊU TỐI THƯỢNG!"
            self.bark_timer = 4.0
            self.cast_rings.append(CastRingEffect(self.boss.x, self.boss.y, C_CRIMSON, 20, 210, 0.48, 0.48))
            self._spawn_particles(self.boss.x, self.boss.y, C_CRIMSON, 42)

    def _spawn_particles(self, x: float, y: float, color: Tuple[int, int, int], count: int) -> None:
        # Cap live particles for locked 60 FPS even during intense Phase 3 Overload combos
        room = max(0, 160 - len(self.particles))
        for _ in range(min(count, room)):
            a = random.uniform(0, math.tau)
            sp = random.uniform(45, 220)
            life = random.uniform(0.25, 0.65)
            self.particles.append(
                Particle(x, y, math.cos(a) * sp, math.sin(a) * sp, color, random.uniform(3, 6), life, life)
            )

    def _add_float_text(
        self,
        x: float,
        y: float,
        text: str,
        color: Tuple[int, int, int],
        life: float = 0.95,
        big: bool = False,
    ) -> None:
        """Spawn floating combat text with automatic anti-overlap vertical spacing."""
        adj_y = y
        for existing in self.floats[-8:]:
            if abs(existing.x - x) < 90 and abs(existing.y - adj_y) < 26:
                adj_y -= 26
        self.floats.append(FloatingText(x, adj_y, text, color, life=life, big=big))

    def _update_battle(self, dt: float, hand_state: HandTrackerState) -> None:
        if self.screen_shake > 0:
            self.screen_shake = max(0.0, self.screen_shake - dt)
        if self.screen_flash > 0:
            self.screen_flash = max(0.0, self.screen_flash - dt)
        if self.bark_timer > 0:
            self.bark_timer = max(0.0, self.bark_timer - dt)
        if self.hint_cooldown > 0:
            self.hint_cooldown = max(0.0, self.hint_cooldown - dt)

        # Keyboard fallback movement
        keys = pygame.key.get_pressed()
        kx = float(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - float(keys[pygame.K_a] or keys[pygame.K_LEFT])
        ky = float(keys[pygame.K_s] or keys[pygame.K_DOWN]) - float(keys[pygame.K_w] or keys[pygame.K_UP])
        if kx != 0 and ky != 0:
            kx *= 0.7071
            ky *= 0.7071

        target_xy: Optional[Tuple[float, float]] = None
        if hand_state.move_pos is not None:
            # Map hand across full playable arena for effortless dodging
            tx = ARENA_LEFT + 28 + hand_state.move_pos[0] * (ARENA_RIGHT - ARENA_LEFT - 56)
            ty = ARENA_TOP + 22 + hand_state.move_pos[1] * (ARENA_BOTTOM - ARENA_TOP - 44)
            target_xy = (tx, ty)

        # Fast hand flick triggers Arcane Blink Dash automatically!
        if hand_state.flick_dash and self.player.trigger_dash(hand_state.move_vel):
            self.sfx.play("ui")
            self.cast_rings.append(CastRingEffect(self.player.x, self.player.y, C_CYAN, 12, 48, 0.22, 0.22))
            self.floats.append(FloatingText(self.player.x, self.player.y - 36, "LƯỚT NÉ!", C_CYAN, life=0.6))

        # Shield / Focus state from Open Palm gesture OR Space/Key 5
        want_shield = (hand_state.gesture == GESTURE_OPEN_PALM) or keys[pygame.K_SPACE] or keys[pygame.K_5]
        if want_shield and "shield" in self.unlocked_spells and (self.player.infinite_mana or self.player.mana > 2.5):
            if not self.player.shield_active:
                self.cast_rings.append(CastRingEffect(self.player.x, self.player.y, C_SHIELD, 18, 56, 0.22, 0.22))
            self.player.shield_active = True
            self.player.focus_regen = False
        else:
            self.player.shield_active = False
            self.player.focus_regen = (hand_state.gesture == GESTURE_OPEN_PALM)

        self.player.update(dt, target_xy, (kx, ky))

        # Cast spells via 21-point hand gestures
        if hand_state.hands:
            g = hand_state.gesture
            if g == GESTURE_POINT:
                self._cast_spell("arcane", hand_state.aim_dir)
            elif g == GESTURE_FIST:
                if "fireball" in self.unlocked_spells:
                    self._cast_spell("fireball", hand_state.aim_dir)
                else:
                    self._cast_spell("fireball", hand_state.aim_dir)  # triggers hint if locked
                    self._cast_spell("arcane", hand_state.aim_dir)
            elif g == GESTURE_PEACE:
                self._cast_spell("ice_arrow", hand_state.aim_dir)
            elif g == GESTURE_THREE:
                self._cast_spell("thunder", hand_state.aim_dir)
            elif g == GESTURE_FOUR:
                self._cast_spell("nova", hand_state.aim_dir)

        # Continuous Mouse left-click hold casting for keyboard/mouse fallback
        if pygame.mouse.get_pressed()[0]:
            self._cast_spell("arcane")

        # Update Boss AI & Summoned Minions
        prev_form = self.boss.form
        self.boss.update(dt, self.player, self.minions, self.projectiles, self.telegraphs, self.particles, self.pickups)
        if self.boss.form == 2 and prev_form == 1:
            # Mid-transformation burst flash!
            self.screen_flash = 0.28
            self.screen_shake = 0.50
            self.cast_rings.append(CastRingEffect(self.boss.x, self.boss.y, C_GOLD, 28, 280, 0.50, 0.50))
        if self.boss.ultimate_just_cast:
            self.sfx.play("ultimate")
            self.screen_shake = 0.40
            self.bark_text = self.boss.last_ultimate_name
            self.bark_timer = 3.4
            self.cast_rings.append(CastRingEffect(self.boss.x, self.boss.y, C_GOLD, 24, 180, 0.42, 0.42))
        self.minions = [m for m in self.minions if m.update(dt, self.player, self.projectiles)]

        # Update Projectiles & Collisions (Auto-Aim Homing into Minions & Boss!)
        boss_slow_proj = 0.66 if self.boss.slow_timer > 0 else 1.0
        alive_proj: List[Projectile] = []

        # Fireball burns small destructible enemy projectiles
        fireballs = [p for p in self.projectiles if p.owner == "player" and p.kind == "fireball"]
        destroyed_ids: Set[int] = set()
        for fb in fireballs:
            for idx, ep in enumerate(self.projectiles):
                if ep.owner == "boss" and ep.destructible:
                    if math.hypot(fb.x - ep.x, fb.y - ep.y) < fb.radius + ep.radius + 14:
                        destroyed_ids.add(idx)
                        self._spawn_particles(ep.x, ep.y, C_FIRE, 6)

        for idx, p in enumerate(self.projectiles):
            if idx in destroyed_ids:
                continue
            if p.owner == "boss":
                target = (self.player.x, self.player.y)
            else:
                target = self._nearest_enemy_pos(p.x, p.y)
            spd_scale = boss_slow_proj if p.owner == "boss" else 1.0
            if not p.update(dt, target, spd_scale):
                continue

            if p.kind == "fireball" and random.random() < 0.65:
                self.particles.append(
                    Particle(p.x, p.y, random.uniform(-40, 40), random.uniform(-40, 40), C_FIRE, 4, 0.22, 0.22)
                )

            hit = False
            if p.owner == "player":
                # Check hit on Minions first
                for m in self.minions:
                    if m.hp > 0 and math.hypot(p.x - m.x, p.y - m.y) <= p.radius + m.radius:
                        hit = True
                        self._apply_damage_to_minion(m, p.damage, p.element, p.color)
                        self._spawn_particles(p.x, p.y, p.color, 14 if p.kind == "fireball" else 8)
                        if p.kind == "fireball":
                            self.screen_shake = max(self.screen_shake, 0.16)
                            self.cast_rings.append(CastRingEffect(p.x, p.y, C_FIRE, 16, 105, 0.28, 0.28))
                            if "fireball" in self.upgraded_spells:
                                self._spawn_fireball_cluster(p.x, p.y, p.damage)
                            for om in self.minions:
                                if om is not m and om.hp > 0 and math.hypot(om.x - p.x, om.y - p.y) <= 105:
                                    self._apply_damage_to_minion(om, p.damage * 0.6, "fire", C_FIRE)
                            if math.hypot(self.boss.x - p.x, self.boss.y - p.y) <= 105 + self.boss.radius:
                                self._damage_boss(p.damage * 0.55, C_FIRE, element="fire", poise_dmg=10.0)
                        break

                # Check hit on Boss
                if not hit and math.hypot(p.x - self.boss.x, p.y - self.boss.y) <= p.radius + self.boss.radius:
                    hit = True
                    poise_d = 26.0 if p.kind == "reflected" else (14.0 if p.kind == "fireball" else (7.0 if p.kind == "ice" else 3.5))
                    self._damage_boss(
                        p.damage,
                        p.color,
                        element=p.element,
                        slow=p.slow_boss,
                        burn=(p.kind in ("fireball", "mini_fire")),
                        poise_dmg=poise_d,
                    )
                    self._spawn_particles(p.x, p.y, p.color, 18 if p.kind == "fireball" else 8)
                    if p.kind == "fireball":
                        self.screen_shake = max(self.screen_shake, 0.16)
                        self.cast_rings.append(CastRingEffect(p.x, p.y, C_FIRE, 18, 105, 0.28, 0.28))
                        if "fireball" in self.upgraded_spells:
                            self._spawn_fireball_cluster(p.x, p.y, p.damage)
                        for om in self.minions:
                            if om.hp > 0 and math.hypot(om.x - p.x, om.y - p.y) <= 110:
                                self._apply_damage_to_minion(om, p.damage * 0.65, "fire", C_FIRE)
            else:
                # Boss / Minion projectile vs Player Shield or Player core hitbox
                dist_p = math.hypot(p.x - self.player.x, p.y - self.player.y)
                if self.player.shield_active and dist_p <= p.radius + 56:
                    # Reflect projectile with 100% auto-aim homing straight back at Boss/Minion!
                    self.sfx.play("reflect")
                    rt = self._select_auto_aim_target()
                    dx = rt.x - p.x
                    dy = rt.y - p.y
                    dl = max(1.0, math.hypot(dx, dy))
                    p.owner = "player"
                    p.kind = "reflected"
                    p.element = "shield"
                    p.color = C_SHIELD
                    p.damage = SPELLS["shield"]["damage"]
                    p.vx = (dx / dl) * 720
                    p.vy = (dy / dl) * 720
                    p.homing = 5.5
                    self._spawn_particles(p.x, p.y, C_SHIELD, 10)
                    self.floats.append(FloatingText(self.player.x, self.player.y - 36, "PHẢN ĐÒN!", C_SHIELD))
                    if "shield" in self.upgraded_spells:
                        self._fire_shield_counter_bolts()
                elif dist_p <= p.radius + self.player.radius:
                    hit = True
                    if self.player.take_damage(p.damage):
                        self.sfx.play("hit_player")
                        self.screen_shake = max(self.screen_shake, 0.24)
                        self._spawn_particles(self.player.x, self.player.y, C_CRIMSON, 14)
                        self.floats.append(
                            FloatingText(self.player.x, self.player.y - 34, f"-{p.damage}", C_CRIMSON)
                        )

            if not hit:
                alive_proj.append(p)
        self.projectiles = alive_proj
        self.minions = [m for m in self.minions if m.hp > 0]

        # Update Telegraphed Hazards
        alive_teles: List[TelegraphZone] = []
        for tz in self.telegraphs:
            if not tz.update(dt):
                continue
            if tz.is_active and tz.hits_point(self.player.x, self.player.y, self.player.radius - 6):
                if self.player.shield_active:
                    if not tz.hit_done:
                        tz.hit_done = True
                        self.sfx.play("reflect")
                        self.floats.append(FloatingText(self.player.x, self.player.y - 36, "CHẶN ĐÒN!", C_SHIELD))
                        if "shield" in self.upgraded_spells:
                            self._fire_shield_counter_bolts()
                elif self.player.take_damage(tz.damage):
                    self.sfx.play("hit_player")
                    self.screen_shake = max(self.screen_shake, 0.28)
                    self._spawn_particles(self.player.x, self.player.y, tz.color, 16)
                    self.floats.append(FloatingText(self.player.x, self.player.y - 34, f"-{tz.damage}", C_CRIMSON))
            alive_teles.append(tz)
        self.telegraphs = alive_teles

        # Boss & Minion contact collisions (rebalanced damage)
        if math.hypot(self.boss.x - self.player.x, self.boss.y - self.player.y) < self.boss.radius + self.player.radius - 6:
            if self.player.take_damage(11):
                self.sfx.play("hit_player")
                self.screen_shake = max(self.screen_shake, 0.22)
                self.floats.append(FloatingText(self.player.x, self.player.y - 34, "-11", C_CRIMSON))
        for m in self.minions:
            if math.hypot(m.x - self.player.x, m.y - self.player.y) < m.radius + self.player.radius:
                if self.player.take_damage(8):
                    self.sfx.play("hit_player")
                    self.screen_shake = max(self.screen_shake, 0.18)
                    self.floats.append(FloatingText(self.player.x, self.player.y - 34, "-8", C_CRIMSON))

        # Update Pickups (including golden Aether Memory Shards side quest!)
        alive_picks: List[EssencePickup] = []
        for pk in self.pickups:
            if not pk.update(dt):
                continue
            if math.hypot(pk.x - self.player.x, pk.y - self.player.y) <= 42:
                if pk.kind == "memory":
                    self.sfx.play("secret")
                    self.collected_memories.add(self.current_chapter)
                    self.magic_stones += 1
                    relic_map = {1: "arthas_ring", 2: "sylva_dew", 3: "ignar_shard", 4: "lyra_mirror", 5: "lyra_mirror"}
                    self.collected_relics.add(relic_map[self.current_chapter])
                    self._recompute_player_stats()
                    self.cast_rings.append(CastRingEffect(pk.x, pk.y, C_GOLD, 16, 120, 0.42, 0.42))
                    self._add_float_text(self.player.x, self.player.y - 48, f"MẢNH KÝ ỨC #{self.current_chapter} (+1 MA THẠCH)!", C_GOLD, life=1.8, big=True)
                    if len(self.collected_memories) >= 2 and "nova" not in self.unlocked_spells:
                        self.unlocked_spells.add("nova")
                        self._add_float_text(self.player.x, self.player.y - 78, "MỞ PHÉP ẨN: TINH VÂN HƯ VÔ!", C_PURPLE, life=2.0, big=True)
                    self._spawn_particles(pk.x, pk.y, C_GOLD, 22)
                else:
                    self.sfx.play("ui")
                    if pk.kind == "hp":
                        self.player.hp = min(self.player.max_hp, self.player.hp + 28)
                        self.floats.append(FloatingText(self.player.x, self.player.y - 34, "+28 HP", C_GREEN))
                    else:
                        self.player.mana = min(self.player.max_mana, self.player.mana + 40)
                        self.floats.append(FloatingText(self.player.x, self.player.y - 34, "+40 MANA", C_CYAN))
                    self._spawn_particles(pk.x, pk.y, C_GREEN if pk.kind == "hp" else C_CYAN, 10)
            else:
                alive_picks.append(pk)
        self.pickups = alive_picks

        # VFX updates
        self.particles = [p for p in self.particles if p.update(dt)]
        self.lightnings = [l for l in self.lightnings if l.update(dt)]
        self.cast_rings = [r for r in self.cast_rings if r.update(dt)]
        self.floats = [f for f in self.floats if f.update(dt)]

        # Check Win / Loss
        if self.boss.hp <= 0:
            self._on_boss_defeated()
        elif self.player.hp <= 0:
            self.sfx.play("hit_player")
            self.state = "DEFEAT"

    # ------------------------------------------------------------------
    # RENDERING
    # ------------------------------------------------------------------
    def _render(self, hand_state: HandTrackerState) -> None:
        if self.state == "MENU":
            self._render_menu(hand_state)
        elif self.state == "CHAPTER_SELECT":
            self._render_chapter_select(hand_state)
        elif self.state == "GESTURE_LAB":
            self._render_gesture_lab(hand_state)
        elif self.state == "CHAPTER_INTRO":
            self._render_chapter_intro(hand_state)
        elif self.state == "DIALOGUE":
            self._render_dialogue(hand_state)
        elif self.state in ("BATTLE", "PAUSE"):
            self._render_battle(hand_state)
            if self.state == "PAUSE":
                self._render_pause_overlay()
        elif self.state == "BOSS_CHOICE":
            self._render_boss_choice(hand_state)
        elif self.state == "SECRET_ROOM":
            self._render_secret_room(hand_state)
        elif self.state == "REWARD":
            self._render_reward(hand_state)
        elif self.state == "FINAL_CHOICE":
            self._render_final_choice(hand_state)
        elif self.state == "ENDING_DONE":
            self._render_ending_done(hand_state)
        elif self.state == "DEFEAT":
            self._render_defeat(hand_state)

        # Draw Hidden Skill-Unlock Menu (Key H) on top of ANY screen
        if self.hidden_menu_open:
            self._render_hidden_menu(hand_state)

        # Draw crisp glowing Hand Cursor reticle on UI screens when hand is detected
        if self.hidden_menu_open or self.state in ("MENU", "CHAPTER_SELECT", "GESTURE_LAB", "BOSS_CHOICE", "SECRET_ROOM", "REWARD", "FINAL_CHOICE", "DEFEAT"):
            hc = self._get_hand_cursor(hand_state)
            if hc is not None:
                col = C_GOLD if hand_state.pinch_active else C_CYAN
                r_out = 18 if hand_state.pinch_active else 15
                pygame.draw.circle(self.screen, (14, 10, 26), hc, r_out + 2, 3)
                pygame.draw.circle(self.screen, col, hc, r_out, 2)
                pygame.draw.line(self.screen, col, (hc[0] - r_out - 5, hc[1]), (hc[0] - 6, hc[1]), 2)
                pygame.draw.line(self.screen, col, (hc[0] + 6, hc[1]), (hc[0] + r_out + 5, hc[1]), 2)
                pygame.draw.line(self.screen, col, (hc[0], hc[1] - r_out - 5), (hc[0], hc[1] - 6), 2)
                pygame.draw.line(self.screen, col, (hc[0], hc[1] + 6), (hc[0], hc[1] + r_out + 5), 2)
                pygame.draw.circle(self.screen, (255, 255, 255), hc, 3)

    def _draw_dust(self, color: Tuple[int, int, int] = (232, 214, 255)) -> None:
        for p in self.ambient_dust:
            pygame.draw.rect(self.screen, color, (int(p[0]), int(p[1]), int(p[3]), int(p[3])))

    def _render_menu(self, hand_state: HandTrackerState) -> None:
        self.screen.blit(self.art.scenes["title"], (0, 0))
        self.screen.blit(self._dim_overlay_128, (0, 0))
        self._draw_dust((248, 224, 152))

        # Title & Subtitle
        title_s = self.font_title.render("THE LAST MAGE", True, C_GOLD)
        shadow_s = self.font_title.render("THE LAST MAGE", True, (24, 14, 42))
        self.screen.blit(shadow_s, (SCREEN_W // 2 - title_s.get_width() // 2 + 3, 73))
        self.screen.blit(title_s, (SCREEN_W // 2 - title_s.get_width() // 2, 70))

        sub = self.font_h2.render("PHÁP SƯ CUỐI CÙNG  •  ĐIỀU KHIỂN BẰNG BÀN TAY 21 ĐIỂM ẢNH", True, C_CYAN)
        self.screen.blit(sub, (SCREEN_W // 2 - sub.get_width() // 2, 138))

        # Heart of Eternity emblem
        self.art.draw_heart_of_eternity(self.screen, (SCREEN_W // 2, 224), 5, self.time_elapsed, radius=38)

        # Menu buttons with Deep-Night textured UI skin
        for idx, btn in enumerate(self.menu_buttons):
            btn.draw(self.screen, self.font_body_b, self.font_small, selected=(idx == self.menu_idx), uxui=self.uxui)

        # Tracker status banner at bottom
        st_col = C_GREEN if hand_state.available else C_GOLD
        st_txt = self.font_small.render(
            f"Trạng thái Hand Landmarker (hand_landmarker.task): {hand_state.status_text}",
            True,
            st_col,
        )
        self.screen.blit(st_txt, (32, SCREEN_H - 36))

        hint = self.font_small.render(
            "Điều khiển UI: Đưa tay + Chụm ngón (hoặc giữ 0.8s) • Chuột • Phím mũi tên + Enter",
            True,
            C_TEXT_DIM,
        )
        self.screen.blit(hint, (32, SCREEN_H - 60))

        # Live PiP preview on menu
        if self.show_pip:
            self.tracker.render_pip(
                self.screen, pygame.Rect(SCREEN_W - 266, SCREEN_H - 196, 246, 176), self.font_tiny, hand_state
            )

    def _render_chapter_select(self, hand_state: HandTrackerState) -> None:
        self.screen.blit(self.art.scenes["title"], (0, 0))
        ov = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        ov.fill((10, 8, 22, 200))
        self.screen.blit(ov, (0, 0))

        hdr = self.font_h1.render("CHỌN CHƯƠNG — HÀNH TRÌNH 5 VỊ HỘ VỆ", True, C_GOLD)
        self.screen.blit(hdr, (SCREEN_W // 2 - hdr.get_width() // 2, 46))
        sub = self.font_small.render(
            "Chọn bất kỳ chương nào để chiến đấu ngay với đầy đủ phép thuật đã mở khóa tới chương đó (hoặc bấm phím 1–5).",
            True,
            C_TEXT_DIM,
        )
        self.screen.blit(sub, (SCREEN_W // 2 - sub.get_width() // 2, 98))

        for btn in self.chapter_buttons:
            btn.draw(self.screen, self.font_body_b, self.font_small, uxui=self.uxui)
        self.chapter_back_btn.draw(self.screen, self.font_body_b, self.font_small, uxui=self.uxui)

        if self.show_pip:
            self.tracker.render_pip(
                self.screen, pygame.Rect(SCREEN_W - 246, 18, 226, 160), self.font_tiny, hand_state
            )

    def _render_gesture_lab(self, hand_state: HandTrackerState) -> None:
        self.screen.fill(C_BG_DARK)
        self._draw_dust((122, 210, 255))

        hdr = self.font_h1.render("PHÒNG THỬ NGHIỆM BÀN TAY 21 ĐIỂM ẢNH (hand_landmarker.task)", True, C_CYAN)
        self.screen.blit(hdr, (SCREEN_W // 2 - hdr.get_width() // 2, 28))

        # Big live webcam + 21 landmark skeleton box on left
        cam_rect = pygame.Rect(48, 96, 560, 400)
        self.tracker.render_pip(self.screen, cam_rect, self.font_small, hand_state)

        status_s = self.font_small.render(hand_state.status_text, True, C_GOLD)
        self.screen.blit(status_s, (48, 508))
        tip1 = self.font_small.render(
            "Mẹo: 1 tay (vừa di chuyển vừa tung chiêu) hoặc 2 tay (trái di chuyển, phải tung chiêu).",
            True,
            C_TEXT_DIM,
        )
        for ti, tline in enumerate(_wrap_text(
            "Mẹo: 1 tay (vừa di chuyển vừa tung chiêu) hoặc 2 tay (tay trái di chuyển, tay phải tung chiêu).",
            self.font_small,
            560,
        )):
            self.screen.blit(self.font_small.render(tline, True, C_TEXT_DIM), (48, 534 + ti * 20))

        # Gesture guide cards on right with Deep-Night skill icons + 9-slice panels
        cards = [
            (GESTURE_POINT, "arcane", "1 Ngón (Chỉ trỏ)", "Tia Ma Pháp (Arcane Bolt) — Mở từ Chương 1", C_ARCANE),
            (GESTURE_FIST, "fireball", "Nắm Đấm (0 ngón)", "Cầu Lửa (Fireball) — Thưởng Chương 1 (Arthas)", C_FIRE),
            (GESTURE_PEACE, "ice_arrow", "2 Ngón (Chữ V)", "Mũi Tên Băng (Ice Arrow) — Thưởng Chương 2 (Sylva)", C_ICE),
            (GESTURE_THREE, "thunder", "3 Ngón Tay", "Sấm Sét (Thunder) — Thưởng Chương 3 (Ignar)", C_THUNDER),
            (GESTURE_OPEN_PALM, "shield", "Xòe Bàn Tay (5 ngón)", "Khiên Ma Pháp (Thưởng Ch4) / Hồi Mana nhanh", C_SHIELD),
            (GESTURE_PINCH, None, "Chụm Ngón Cái + Trỏ", "Xác nhận nút Menu / Qua lời thoại / Chọn Kết cục", C_GOLD),
        ]
        for idx, (gid, sp_id, gname, gdesc, col) in enumerate(cards):
            r = pygame.Rect(646, 96 + idx * 78, 586, 68)
            is_match = hand_state.gesture == gid
            if not self.uxui.draw_9slice(self.screen, "violet" if is_match else "obsidian", r, alpha=238):
                bg = (34, 42, 68) if is_match else (20, 18, 36)
                pygame.draw.rect(self.screen, bg, r, border_radius=8)
            if is_match:
                pygame.draw.rect(self.screen, col, r, 3, border_radius=8)

            tx_off = 16
            if sp_id and sp_id in self.uxui.skill_icons:
                rf = self.uxui.rarity_frames.get(sp_id)
                if rf is not None:
                    self.screen.blit(rf, (r.x + 10, r.y + 8))
                self.screen.blit(self.uxui.skill_icons[sp_id], (r.x + 14, r.y + 12))
                tx_off = 72

            t1 = self.font_body_b.render(f"{gname}  {'[ĐANG NHẬN DIỆN!]' if is_match else ''}", True, col)
            t2 = self.font_small.render(gdesc, True, C_TEXT if is_match else C_TEXT_DIM)
            self.screen.blit(t1, (r.x + tx_off, r.y + 8))
            self.screen.blit(t2, (r.x + tx_off, r.y + 38))

        self.chapter_back_btn.draw(self.screen, self.font_body_b, self.font_small, uxui=self.uxui)

    def _render_chapter_intro(self, hand_state: HandTrackerState) -> None:
        ch = CHAPTERS[self.current_chapter]
        self.screen.blit(self.art.arenas[self.current_chapter], (0, 0))
        ov = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        ov.fill((8, 6, 18, 195))
        self.screen.blit(ov, (0, 0))
        self._draw_dust(C_GOLD)

        t_ch = self.font_h2.render(f"CHƯƠNG {ch.number}  •  {ch.title_en}", True, C_GOLD)
        t_vi = self.font_title.render(ch.title_vi.upper(), True, C_TEXT)
        t_boss = self.font_h2.render(f"Hộ Vệ Sa Ngã: {ch.boss_name} – {ch.boss_title_vi}", True, C_CRIMSON)
        t_theme = self.font_body.render(f"Chủ đề: {ch.theme_vi}", True, C_TEXT_DIM)

        self.screen.blit(t_ch, (SCREEN_W // 2 - t_ch.get_width() // 2, 165))
        self.screen.blit(t_vi, (SCREEN_W // 2 - t_vi.get_width() // 2, 212))
        pygame.draw.line(self.screen, C_BORDER_GOLD, (400, 294), (880, 294), 2)

        # Boss portrait preview
        port = self.art.portraits[ch.boss_id]
        self.screen.blit(port, (SCREEN_W // 2 - 64, 316))
        self.screen.blit(t_boss, (SCREEN_W // 2 - t_boss.get_width() // 2, 466))
        self.screen.blit(t_theme, (SCREEN_W // 2 - t_theme.get_width() // 2, 508))

        skip = self.font_small.render("[ Chụm ngón / Nhấn Space / Click để bắt đầu ]", True, C_CYAN)
        self.screen.blit(skip, (SCREEN_W // 2 - skip.get_width() // 2, 636))

        self.tracker.render_pip(
            self.screen, pygame.Rect(SCREEN_W - 236, 18, 220, 154), self.font_tiny, hand_state
        )

    def _render_dialogue(self, hand_state: HandTrackerState) -> None:
        # Backdrop: cinematic pixel art scene or chapter battle arena
        if self.dialogue_scene_key and self.dialogue_scene_key in self.art.scenes:
            self.screen.blit(self.art.scenes[self.dialogue_scene_key], (0, 0))
        else:
            self.screen.blit(self.art.arenas[self.current_chapter], (0, 0))
            # Show animated Deep-Night Aether & Boss facing off in background
            a_spr = self.uxui.get_char_frame("aether", False, self.time_elapsed) or self.art.sprites["aether"][int(self.time_elapsed * 2) % 2]
            b_id = CHAPTERS[self.current_chapter].boss_id
            b_spr = self.uxui.get_char_frame(b_id, False, self.time_elapsed) or self.art.sprites[b_id][int(self.time_elapsed * 2) % 2]
            self.screen.blit(a_spr, (230 - a_spr.get_width() // 2, 360 - a_spr.get_height() // 2))
            self.screen.blit(b_spr, (960 - b_spr.get_width() // 2, 340 - b_spr.get_height() // 2))

        self._draw_dust((255, 236, 186))

        # Top cinematic header bar
        hdr_bar = pygame.Surface((SCREEN_W, 56), pygame.SRCALPHA)
        hdr_bar.fill((10, 8, 22, 200))
        self.screen.blit(hdr_bar, (0, 0))
        pygame.draw.line(self.screen, C_BORDER_GOLD, (0, 56), (SCREEN_W, 56), 1)
        hdr_t = self.font_h2.render(self.dialogue_header, True, C_GOLD)
        self.screen.blit(hdr_t, (SCREEN_W // 2 - hdr_t.get_width() // 2, 13))

        # Ornate Deep-Night 9-slice Dialogue panel at bottom
        if self.dialogue_lines:
            line = self.dialogue_lines[self.dialogue_idx]
            box = pygame.Rect(56, SCREEN_H - 220, SCREEN_W - 112, 188)
            if not self.uxui.draw_9slice(self.screen, "obsidian", box, alpha=244):
                panel = pygame.Surface((box.w, box.h), pygame.SRCALPHA)
                panel.fill((14, 12, 26, 234))
                self.screen.blit(panel, box.topleft)
                pygame.draw.rect(self.screen, C_BORDER_GOLD, box, 2, border_radius=10)

            text_x = box.x + 32
            if line.portrait and line.portrait in self.art.portraits:
                p_surf = self.art.portraits[line.portrait]
                px, py = box.x + 26, box.y + 30
                self.screen.blit(p_surf, (px, py))
                pygame.draw.rect(self.screen, C_BORDER_GOLD, (px - 2, py - 2, 132, 132), 2)
                text_x = box.x + 180

            spk = self.font_h2.render(line.speaker, True, C_GOLD if line.portrait != "aether" else C_CYAN)
            self.screen.blit(spk, (text_x, box.y + 22))

            visible = line.text[: int(self.dialogue_chars)]
            wrapped = _wrap_text(visible, self.font_body, box.right - text_x - 32)
            for idx, wline in enumerate(wrapped[:4]):
                surf = self.font_body.render(wline, True, C_TEXT)
                self.screen.blit(surf, (text_x, box.y + 62 + idx * 28))

            prog = f"({self.dialogue_idx + 1}/{len(self.dialogue_lines)})  Chụm ngón / Space / Click để tiếp tục >>"
            p_s = self.font_small.render(prog, True, C_TEXT_DIM)
            self.screen.blit(p_s, (box.right - p_s.get_width() - 24, box.bottom - 30))

        if self.show_pip:
            self.tracker.render_pip(
                self.screen, pygame.Rect(SCREEN_W - 230, 66, 210, 146), self.font_tiny, hand_state
            )

    def _render_battle(self, hand_state: HandTrackerState) -> None:
        ox = random.randint(-7, 7) if self.screen_shake > 0 else 0
        oy = random.randint(-7, 7) if self.screen_shake > 0 else 0

        self.screen.blit(self.art.arenas[self.current_chapter], (ox, oy))

        # Chapter-specific atmospheric environmental particles for visual depth
        env_colors = {1: (235, 118, 92), 2: (118, 245, 178), 3: (255, 152, 54), 4: (182, 238, 255), 5: (218, 152, 255)}
        self._draw_dust(env_colors.get(self.current_chapter, (232, 214, 255)))

        # Telegraphed hazard zones under entities
        for tz in self.telegraphs:
            tz.draw(self.screen)

        # Summoned Chapter Minions (real animated Deep-Night sprites + soft glow!)
        for m in self.minions:
            m.draw(self.screen, self.uxui)

        # Auto-Aim Lock Reticle pulsing on the currently targeted Minion or Boss!
        lock_t = self._select_auto_aim_target()
        if lock_t is not None:
            lx, ly = int(lock_t.x) + ox, int(lock_t.y) + oy
            lr = int((30 if isinstance(lock_t, MinionEntity) else 66) + math.sin(self.time_elapsed * 9.0) * 4)
            lcol = C_GOLD if isinstance(lock_t, MinionEntity) else C_CYAN
            # Rotating 4-corner auto-lock brackets
            for ang_off in (0.785, 2.356, 3.927, 5.498):
                a = ang_off + self.time_elapsed * 1.4
                p1 = (lx + math.cos(a) * lr, ly + math.sin(a) * lr)
                p2 = (lx + math.cos(a + 0.25) * (lr - 8), ly + math.sin(a + 0.25) * (lr - 8))
                p3 = (lx + math.cos(a - 0.25) * (lr - 8), ly + math.sin(a - 0.25) * (lr - 8))
                pygame.draw.line(self.screen, lcol, p1, p2, 2)
                pygame.draw.line(self.screen, lcol, p1, p3, 2)

        # Pickups (real Kyrise pixel potions with soft radial bloom!)
        for pk in self.pickups:
            pot = self.uxui.pickups.get(pk.kind)
            if pot is not None:
                bob = int(math.sin(self.time_elapsed * 6.0) * 4)
                cx, cy = int(pk.x), int(pk.y) + bob
                col = C_GREEN if pk.kind == "hp" else C_CYAN
                glow = self.uxui.get_glow(col, 26, 95)
                self.screen.blit(glow, (cx - glow.get_width() // 2, cy - glow.get_height() // 2))
                pygame.draw.circle(self.screen, col, (cx, cy), 19, 2)
                self.screen.blit(pot, (cx - pot.get_width() // 2, cy - pot.get_height() // 2))
            else:
                pk.draw(self.screen, self.time_elapsed)

        # Boss sprite (Form I vs Transformed Form II below 50% HP!) + Transformation VFX + Orbiting Runes
        b_spr = self.uxui.get_char_frame(
            self.boss.boss_id, self.boss.attack_anim_timer > 0, self.boss.anim_t, form=self.boss.form
        )
        if b_spr is None:
            b_frame = int(self.boss.anim_t * 3.5) % 2
            b_spr = self.art.sprites[self.boss.boss_id][b_frame]
        bx = int(self.boss.x - b_spr.get_width() // 2) + ox
        by = int(self.boss.y - b_spr.get_height() // 2) + oy

        # Ground contact shadow under boss
        sh_w = 124 if self.boss.form >= 2 else 104
        pygame.draw.ellipse(
            self.screen, (10, 6, 18), (int(self.boss.x - sh_w // 2) + ox, by + b_spr.get_height() - 12, sh_w, 20)
        )

        # Dramatic Transformation Pillar & Swirling Energy Rings when transforming (< 50% HP)!
        if self.boss.is_transforming:
            prog = 1.0 - (self.boss.transform_timer / 1.65)
            pw = int(38 + math.sin(prog * math.pi) * 110)
            pillar_r = pygame.Rect(int(self.boss.x) - pw // 2 + ox, ARENA_TOP, pw, ARENA_BOTTOM - ARENA_TOP)
            pygame.draw.rect(self.screen, self.boss.accent_color, pillar_r)
            inner_r = pillar_r.inflate(-max(8, pw // 2), 0)
            pygame.draw.rect(self.screen, (255, 246, 204), inner_r)
            for k in range(3):
                rr = int(35 + ((1.0 - prog + k * 0.33) % 1.0) * 150)
                pygame.draw.circle(self.screen, C_GOLD, (int(self.boss.x) + ox, int(self.boss.y) + oy), rr, 3)

        if self.boss.phase >= 2 or self.boss.form >= 2:
            acol = C_CRIMSON if self.boss.phase == 3 else (C_GOLD if self.boss.form >= 2 else self.boss.accent_color)
            glow = self.uxui.get_glow(acol, 112 if self.boss.form >= 2 else 86, 108 if self.boss.form >= 2 else 90)
            self.screen.blit(glow, (int(self.boss.x) - glow.get_width() // 2 + ox, int(self.boss.y) - glow.get_height() // 2 + oy))

        # Orbiting Form II energy runes around transformed boss!
        if self.boss.form >= 2:
            for r_i in range(4):
                ang = self.time_elapsed * 3.2 + r_i * (math.pi / 2)
                rx = int(self.boss.x + math.cos(ang) * 86) + ox
                ry = int(self.boss.y + math.sin(ang) * 72) + oy
                pygame.draw.polygon(self.screen, C_GOLD, [(rx, ry - 7), (rx + 6, ry), (rx, ry + 7), (rx - 6, ry)])
                pygame.draw.circle(self.screen, (255, 255, 255), (rx, ry), 2)

        self.screen.blit(b_spr, (bx, by))
        if self.boss.hit_flash > 0:
            flash = b_spr.copy()
            flash.fill((180, 180, 180, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self.screen.blit(flash, (bx, by))
        if self.boss.is_broken:
            pygame.draw.circle(self.screen, C_CYAN, (int(self.boss.x) + ox, int(self.boss.y) + oy), 74, 3)
        elif self.boss.slow_timer > 0:
            pygame.draw.circle(self.screen, C_ICE, (int(self.boss.x) + ox, int(self.boss.y) + oy), 68, 2)
        if self.boss.burn_timer > 0:
            pygame.draw.circle(self.screen, C_FIRE, (int(self.boss.x) + ox, int(self.boss.y) + oy), 72, 2)

        # Motion afterimage trail using pre-cached glow (zero per-frame Surface allocation!)
        for tx, ty, lf in self.player.trail:
            gl = self.uxui.get_glow(C_CYAN, max(8, int(20 * lf)), 85)
            self.screen.blit(gl, (int(tx - gl.get_width() // 2) + ox, int(ty - gl.get_height() // 2) + oy))

        # Aether sprite (Deep-Night 15-frame animated Wizard Idle + Spellcast!)
        a_spr = self.uxui.get_char_frame("aether", self.player.cast_anim_timer > 0, self.player.anim_t)
        if a_spr is None:
            a_frame = int(self.player.anim_t * 4.5) % 2
            a_spr = self.art.sprites["aether"][a_frame]
        ax = int(self.player.x - a_spr.get_width() // 2) + ox
        ay = int(self.player.y - a_spr.get_height() // 2) + oy

        pygame.draw.ellipse(
            self.screen, (10, 6, 18), (int(self.player.x - 28) + ox, ay + a_spr.get_height() - 8, 56, 12)
        )
        if self.player.invuln_timer <= 0 or int(self.time_elapsed * 18) % 2 == 0:
            self.screen.blit(a_spr, (ax, ay))

        # Golden Overdrive aura when Arcane Surge is active
        if self.player.is_overdrive:
            ov_r = int(44 + math.sin(self.time_elapsed * 12) * 4)
            pygame.draw.circle(self.screen, C_GOLD, (int(self.player.x) + ox, int(self.player.y) + oy), ov_r, 2)

        # Precision bullet-hell hitbox core dot (makes tight dodging super crisp & fair!)
        pygame.draw.circle(self.screen, C_CYAN, (int(self.player.x) + ox, int(self.player.y) + oy), 5)
        pygame.draw.circle(self.screen, (255, 255, 255), (int(self.player.x) + ox, int(self.player.y) + oy), 2)

        if self.player.shield_active:
            # Reusable 132x132 local shield surface (100x faster than allocating 1280x720!)
            self._shield_local.fill((0, 0, 0, 0))
            r = 54
            cxy = 66
            pts = [
                (
                    cxy + math.cos(self.time_elapsed * 2.4 + i * math.pi / 3) * r,
                    cxy + math.sin(self.time_elapsed * 2.4 + i * math.pi / 3) * r,
                )
                for i in range(6)
            ]
            pygame.draw.polygon(self._shield_local, (118, 245, 206, 62), pts)
            pygame.draw.polygon(self._shield_local, (176, 255, 236, 235), pts, 3)
            self.screen.blit(self._shield_local, (int(self.player.x) - cxy + ox, int(self.player.y) - cxy + oy))
        elif self.player.focus_regen:
            pygame.draw.circle(
                self.screen, C_CYAN, (int(self.player.x) + ox, int(self.player.y) + oy), 36, 1
            )

        # Projectiles (with glow bloom + comet trail!), Lightnings, Cast Rings, Particles
        for p in self.projectiles:
            p.draw(self.screen, self.uxui)
        for l in self.lightnings:
            l.draw(self.screen)
        for cr in self.cast_rings:
            cr.draw(self.screen)
        for pt in self.particles:
            pt.draw(self.screen)
        for fl in self.floats:
            font_use = self.font_h2 if fl.big else self.font_body_b
            fs_sh = font_use.render(fl.text, True, (12, 8, 22))
            fs = font_use.render(fl.text, True, fl.color)
            self.screen.blit(fs_sh, (int(fl.x - fs.get_width() // 2) + 1, int(fl.y) + 1))
            self.screen.blit(fs, (int(fl.x - fs.get_width() // 2), int(fl.y)))

        # Low-HP pulsing crimson border warning (< 30 HP)
        if 0 < self.player.hp <= 30:
            pulse_w = 5 + int((math.sin(self.time_elapsed * 10) * 0.5 + 0.5) * 5)
            pygame.draw.rect(self.screen, C_CRIMSON, (0, 88, SCREEN_W, SCREEN_H - 182), pulse_w)

        # Lightning screen flash using reusable pre-allocated overlay
        if self.screen_flash > 0:
            self._flash_overlay.set_alpha(int(105 * (self.screen_flash / 0.22)))
            self.screen.blit(self._flash_overlay, (0, 0))

        # Phase 2 Boss Bark Banner with Deep-Night crimson 9-slice panel
        if self.bark_timer > 0 and self.bark_text:
            bw = 780
            bx_bar = 220
            bark_rect = pygame.Rect(bx_bar, 94, bw, 48)
            if not self.uxui.draw_9slice(self.screen, "crimson", bark_rect, alpha=232):
                bar = pygame.Surface((bw, 48), pygame.SRCALPHA)
                bar.fill((18, 10, 26, 215))
                self.screen.blit(bar, bark_rect.topleft)
                pygame.draw.rect(self.screen, self.boss.accent_color, bark_rect, 2)
            bt = self.font_body_b.render(f"“{self.bark_text}”", True, C_GOLD)
            self.screen.blit(bt, (bx_bar + bw // 2 - bt.get_width() // 2, 105))

        # HUD
        self._render_battle_hud(hand_state)

    def _render_battle_hud(self, hand_state: HandTrackerState) -> None:
        ch = CHAPTERS[self.current_chapter]

        # Top bar: Boss HP, Stagger Break Bar & Heart Fragments + Combo/Resonance (pre-allocated!)
        self.screen.blit(self._top_hud_bg, (0, 0))
        pygame.draw.line(self.screen, C_BORDER, (0, 88), (SCREEN_W, 88), 2)

        # Heart fragment counter + Combo/Resonance on top-left
        self.art.draw_heart_of_eternity(self.screen, (44, 42), self.fragments, self.time_elapsed, radius=21)
        ftxt = self.font_tiny.render(f"Mảnh Trái Tim: {self.fragments}/5 • Ch.{ch.number}", True, C_GOLD)
        self.screen.blit(ftxt, (76, 12))

        if self.player.is_overdrive:
            c_txt = self.font_small.render(f"THỨC TỈNH +20% ST ({self.player.overdrive_timer:.1f}s)", True, C_GOLD)
        elif self.player.combo >= 2:
            c_txt = self.font_small.render(f"COMBO x{self.player.combo}  •  Cộng hưởng {int(self.player.resonance)}%", True, C_CYAN)
        else:
            c_txt = self.font_tiny.render(f"Cộng hưởng Ma Lực: {int(self.player.resonance)}% • AUTO-AIM", True, C_TEXT_DIM)
        self.screen.blit(c_txt, (76, 33))

        # Resonance mini-bar
        res_r = pygame.Rect(76, 58, 220, 10)
        pygame.draw.rect(self.screen, (24, 20, 42), res_r, border_radius=4)
        res_ratio = (self.player.overdrive_timer / 6.5) if self.player.is_overdrive else (self.player.resonance / 100.0)
        res_col = C_GOLD if self.player.is_overdrive else C_PURPLE
        if res_ratio > 0.01:
            pygame.draw.rect(self.screen, res_col, (res_r.x + 1, res_r.y + 1, int((res_r.w - 2) * min(1.0, res_ratio)), 8), border_radius=3)
        pygame.draw.rect(self.screen, C_BORDER, res_r, 1, border_radius=4)

        # Boss HP bar center (3-Stage Phase + Form II badge!)
        if self.boss.is_transforming:
            phase_tag = "  [ĐANG BIẾN HÓA...]"
            bl_col = C_GOLD
        elif self.boss.phase == 3:
            phase_tag = "  [GĐ III • TỐI THƯỢNG]"
            bl_col = C_CRIMSON
        elif self.boss.form >= 2:
            phase_tag = "  [HÌNH DẠNG II • BIẾN HÓA]"
            bl_col = C_GOLD
        elif self.boss.phase == 2:
            phase_tag = "  [GĐ II • TĂNG TỐC]"
            bl_col = C_CYAN
        else:
            phase_tag = "  [GĐ I]"
            bl_col = C_TEXT
        b_label = f"{ch.boss_name} – {ch.boss_title_vi}{phase_tag}"
        bl_s = self.font_body_b.render(b_label, True, bl_col)
        self.screen.blit(bl_s, (SCREEN_W // 2 - bl_s.get_width() // 2, 4))

        bar_rect = pygame.Rect(SCREEN_W // 2 - 280, 34, 560, 32)
        hp_ratio = max(0.0, self.boss.hp / self.boss.max_hp)
        if not self.uxui.draw_rpg_bar(self.screen, "boss", bar_rect, hp_ratio):
            pygame.draw.rect(self.screen, (30, 22, 42), bar_rect, border_radius=6)
            fill_w = int((bar_rect.w - 4) * hp_ratio)
            if fill_w > 0:
                pygame.draw.rect(
                    self.screen, self.boss.accent_color, (bar_rect.x + 2, bar_rect.y + 2, fill_w, bar_rect.h - 4), border_radius=5
                )
            pygame.draw.rect(self.screen, C_BORDER_GOLD, bar_rect, 2, border_radius=6)
        hp_num_sh = self.font_tiny.render(f"{int(self.boss.hp)} / {int(self.boss.max_hp)}", True, (14, 8, 20))
        hp_num = self.font_tiny.render(f"{int(self.boss.hp)} / {int(self.boss.max_hp)}", True, (255, 252, 240))
        self.screen.blit(hp_num_sh, (bar_rect.centerx - hp_num.get_width() // 2 + 1, bar_rect.centery - hp_num.get_height() // 2 + 1))
        self.screen.blit(hp_num, (bar_rect.centerx - hp_num.get_width() // 2, bar_rect.centery - hp_num.get_height() // 2))

        # Boss Poise / Stagger Break Bar directly beneath Boss HP bar
        poise_r = pygame.Rect(SCREEN_W // 2 - 200, 70, 400, 12)
        pygame.draw.rect(self.screen, (20, 16, 32), poise_r, border_radius=4)
        if self.boss.is_broken:
            pr = self.boss.broken_timer / 2.6
            pygame.draw.rect(self.screen, C_CYAN, (poise_r.x + 1, poise_r.y + 1, int((poise_r.w - 2) * pr), 10), border_radius=3)
            plbl = self.font_tiny.render("PHÁ GIÁP! (+25% SÁT THƯƠNG)", True, (10, 18, 28))
        else:
            pr = max(0.0, self.boss.poise / self.boss.max_poise)
            pygame.draw.rect(self.screen, (236, 188, 72), (poise_r.x + 1, poise_r.y + 1, int((poise_r.w - 2) * pr), 10), border_radius=3)
            plbl = self.font_tiny.render("ĐỊNH LỰC TRÙM (PHÁ GIÁP)", True, (240, 236, 248))
        pygame.draw.rect(self.screen, C_BORDER, poise_r, 1, border_radius=4)
        self.screen.blit(plbl, (poise_r.centerx - plbl.get_width() // 2, poise_r.y - 2))

        # Bottom HUD: Aether HP, Mana & 5 Spell/Gesture Slots (pre-allocated!)
        self.screen.blit(self._bot_hud_bg, (0, SCREEN_H - 94))
        pygame.draw.line(self.screen, C_BORDER_GOLD, (0, SCREEN_H - 94), (SCREEN_W, SCREEN_H - 94), 2)

        # Aether RPG HP & Mana bars on bottom-left
        hp_r = pygame.Rect(18, SCREEN_H - 80, 256, 30)
        if not self.uxui.draw_rpg_bar(self.screen, "hp", hp_r, self.player.hp / self.player.max_hp):
            pygame.draw.rect(self.screen, (34, 18, 26), hp_r, border_radius=5)
            pygame.draw.rect(
                self.screen, C_CRIMSON, (hp_r.x + 2, hp_r.y + 2, int((hp_r.w - 4) * (self.player.hp / self.player.max_hp)), 26), border_radius=4
            )
        hp_lbl = self.font_tiny.render(f"HP {int(self.player.hp)}/{int(self.player.max_hp)}", True, (255, 250, 240))
        self.screen.blit(hp_lbl, (hp_r.centerx - hp_lbl.get_width() // 2, hp_r.centery - hp_lbl.get_height() // 2))

        mp_r = pygame.Rect(18, SCREEN_H - 44, 256, 30)
        if not self.uxui.draw_rpg_bar(self.screen, "mana", mp_r, self.player.mana / self.player.max_mana):
            pygame.draw.rect(self.screen, (18, 24, 46), mp_r, border_radius=5)
            pygame.draw.rect(
                self.screen, C_CYAN, (mp_r.x + 2, mp_r.y + 2, int((mp_r.w - 4) * (self.player.mana / self.player.max_mana)), 26), border_radius=4
            )
        mp_lbl_txt = "MANA: VÔ HẠN" if self.player.infinite_mana else f"MANA {int(self.player.mana)}/100"
        mp_lbl = self.font_tiny.render(mp_lbl_txt, True, (240, 250, 255))
        self.screen.blit(mp_lbl, (mp_r.centerx - mp_lbl.get_width() // 2, mp_r.centery - mp_lbl.get_height() // 2))

        # 5 Spell Slots across bottom with real Skill Icons + Rarity Frames!
        start_x = 290
        slot_w = 190
        for i, sp_id in enumerate(SPELL_ORDER):
            sp = SPELLS[sp_id]
            unlocked = sp_id in self.unlocked_spells
            r = pygame.Rect(start_x + i * (slot_w + 7), SCREEN_H - 82, slot_w, 70)
            is_active = hand_state.gesture == sp["gesture"] and unlocked
            if not self.uxui.draw_9slice(self.screen, "violet" if is_active else "obsidian", r, alpha=238):
                bg = (32, 34, 62) if is_active else ((20, 18, 36) if unlocked else (14, 13, 22))
                pygame.draw.rect(self.screen, bg, r, border_radius=7)
            pygame.draw.rect(
                self.screen, sp["color"] if is_active else (C_BORDER if unlocked else (48, 44, 66)), r, 2 if is_active else 1, border_radius=7
            )

            # Skill Icon + Rarity Frame on left of slot
            rf = self.uxui.rarity_frames.get(sp_id if unlocked else "locked")
            ic = self.uxui.skill_icons.get(sp_id)
            if rf is not None:
                self.screen.blit(rf, (r.x + 7, r.y + 9))
            if ic is not None:
                ic_draw = ic.copy()
                if not unlocked:
                    ic_draw.set_alpha(80)
                self.screen.blit(ic_draw, (r.x + 11, r.y + 13))

            tx = r.x + 64
            upg_star = " +" if sp_id in self.upgraded_spells else ""
            name_s = self.font_small.render(
                (sp["name"] + upg_star) if unlocked else f"Khóa (Ch.{sp['unlock_chapter']})",
                True,
                C_GOLD if (unlocked and upg_star) else (sp["color"] if unlocked else (112, 108, 136)),
            )
            gest_s = self.font_tiny.render(sp["gesture_vi"], True, C_TEXT if unlocked else (88, 86, 110))
            key_s = self.font_tiny.render(sp["key_hint"], True, C_TEXT_DIM if unlocked else (68, 66, 88))
            self.screen.blit(name_s, (tx, r.y + 7))
            self.screen.blit(gest_s, (tx, r.y + 29))
            self.screen.blit(key_s, (tx, r.y + 47))

            # Cooldown overlay
            cd = self.player.cooldowns[sp_id]
            if unlocked and cd > 0:
                cd_h = int(r.h * min(1.0, cd / max(0.01, sp["cooldown"])))
                cd_s = pygame.Surface((r.w, cd_h), pygame.SRCALPHA)
                cd_s.fill((8, 6, 18, 165))
                self.screen.blit(cd_s, (r.x, r.bottom - cd_h))

        # Secret Spell (Arcane Nova) ready badge on top-right if unlocked!
        if "nova" in self.unlocked_spells:
            cd_n = self.player.cooldowns["nova"]
            n_txt = f"PHÉP ẨN (4 Ngón / Phím 6): {'SẴN SÀNG!' if cd_n <= 0 else f'{cd_n:.1f}s'}"
            ns = self.font_tiny.render(n_txt, True, C_PURPLE if cd_n <= 0 else C_TEXT_DIM)
            self.screen.blit(ns, (SCREEN_W - ns.get_width() - 20, 62))

        # Live Webcam 21-point PiP (Top-right below top bar)
        if self.show_pip:
            self.tracker.render_pip(
                self.screen, pygame.Rect(SCREEN_W - 236, 92, 220, 154), self.font_tiny, hand_state
            )

    def _render_reward(self, hand_state: HandTrackerState) -> None:
        ch = CHAPTERS[self.current_chapter]
        self.screen.fill(C_BG_DARK)
        self._draw_dust(C_GOLD)

        hdr = self.font_h1.render(f"HOÀN THÀNH CHƯƠNG {ch.number} — THU HỒI MẢNH TRÁI TIM!", True, C_GOLD)
        self.screen.blit(hdr, (SCREEN_W // 2 - hdr.get_width() // 2, 56))

        # Animated Heart of Eternity assembling
        self.art.draw_heart_of_eternity(self.screen, (SCREEN_W // 2, 214), self.fragments, self.time_elapsed, radius=68)
        frag_s = self.font_h2.render(f"Trái Tim Vĩnh Cửu: {self.fragments} / 5 mảnh", True, C_PURPLE)
        self.screen.blit(frag_s, (SCREEN_W // 2 - frag_s.get_width() // 2, 304))

        # Ornate Deep-Night Reward card
        card = pygame.Rect(190, 350, 900, 222)
        if not self.uxui.draw_9slice(self.screen, "ornate", card, alpha=244):
            pygame.draw.rect(self.screen, C_PANEL, card, border_radius=12)
            pygame.draw.rect(self.screen, C_BORDER_GOLD, card, 2, border_radius=12)

        if ch.reward_spell and ch.reward_spell in self.uxui.skill_icons:
            rf = self.uxui.rarity_frames.get(ch.reward_spell)
            if rf is not None:
                self.screen.blit(rf, (card.x + 36, card.y + 34))
            self.screen.blit(self.uxui.skill_icons[ch.reward_spell], (card.x + 40, card.y + 38))

        r_title = self.font_h2.render(f"Phần thưởng mở khóa: {ch.reward_title_vi}", True, C_CYAN)
        self.screen.blit(r_title, (card.centerx - r_title.get_width() // 2, card.y + 24))

        if ch.reward_spell:
            sp = SPELLS[ch.reward_spell]
            desc = self.font_body.render(sp["desc"], True, C_TEXT)
            self.screen.blit(desc, (card.centerx - desc.get_width() // 2, card.y + 68))
            g_hint = self.font_body_b.render(
                f"Cách thi triển: Giơ tay [{sp['gesture_vi']}]  (hoặc {sp['key_hint']})", True, sp["color"]
            )
            self.screen.blit(g_hint, (card.centerx - g_hint.get_width() // 2, card.y + 106))
        else:
            desc = self.font_body.render(
                "Tất cả 5 mảnh Trái Tim Vĩnh Cửu đã hội tụ trong tay Aether.", True, C_TEXT
            )
            self.screen.blit(desc, (card.centerx - desc.get_width() // 2, card.y + 78))

        clue = self.font_body.render(ch.mystery_clue_vi, True, C_GOLD)
        self.screen.blit(clue, (card.centerx - clue.get_width() // 2, card.y + 150))

        stone_info = self.font_small.render(
            f"Nhận +1 Viên Ma Thạch (Hiện có: {self.magic_stones}) • Cổ vật: {len(self.collected_relics)}/4 • Ký ức Aether: {len(self.collected_memories)}/5",
            True,
            C_PURPLE,
        )
        self.screen.blit(stone_info, (card.centerx - stone_info.get_width() // 2, card.y + 184))

        self.reward_secret_btn.draw(self.screen, self.font_body_b, self.font_small, uxui=self.uxui)
        self.reward_continue_btn.draw(self.screen, self.font_body_b, self.font_small, uxui=self.uxui)

        self.tracker.render_pip(
            self.screen, pygame.Rect(SCREEN_W - 236, 18, 220, 154), self.font_tiny, hand_state
        )

    def _render_boss_choice(self, hand_state: HandTrackerState) -> None:
        """Moral Choice screen after defeating each Boss: Free Soul vs Absorb Power."""
        ch = CHAPTERS[self.current_chapter]
        self.screen.blit(self.art.arenas[self.current_chapter], (0, 0))
        self.screen.blit(self._dim_overlay_195, (0, 0))
        self._draw_dust(C_GOLD)

        hdr = self.font_h1.render(f"PHÁN QUYẾT LINH HỒN — {ch.boss_name} ({ch.boss_title_vi})", True, C_GOLD)
        self.screen.blit(hdr, (SCREEN_W // 2 - hdr.get_width() // 2, 42))

        port = self.art.portraits[ch.boss_id]
        self.screen.blit(port, (SCREEN_W // 2 - 64, 114))
        pygame.draw.rect(self.screen, C_BORDER_GOLD, (SCREEN_W // 2 - 66, 112, 132, 132), 2)

        desc1 = self.font_body.render(
            f"{ch.boss_name} đã gục ngã. Linh hồn đầy bi kịch và nguồn ma lực khổng lồ đang lơ lửng trước mặt Aether.",
            True,
            C_TEXT,
        )
        desc2 = self.font_small.render(
            f"Lựa chọn ảnh hưởng trực tiếp chỉ số, hội thoại chương sau & Kết cục! (Thanh Tịnh: {self.light_score}  •  Hắc Ám: {self.dark_score})",
            True,
            C_CYAN,
        )
        self.screen.blit(desc1, (SCREEN_W // 2 - desc1.get_width() // 2, 268))
        self.screen.blit(desc2, (SCREEN_W // 2 - desc2.get_width() // 2, 304))

        self.moral_free_btn.draw(self.screen, self.font_h2, self.font_small, uxui=self.uxui)
        self.moral_absorb_btn.draw(self.screen, self.font_h2, self.font_small, uxui=self.uxui)

        hint = self.font_small.render(
            "Đưa tay Trái/Phải + Chụm ngón (hoặc giữ 0.8s) • Click chuột • Phím [1] Giải Thoát / [2] Hấp Thụ",
            True,
            C_TEXT_DIM,
        )
        self.screen.blit(hint, (SCREEN_W // 2 - hint.get_width() // 2, 594))
        self.tracker.render_pip(self.screen, pygame.Rect(SCREEN_W - 236, 18, 220, 152), self.font_tiny, hand_state)

    def _render_secret_room(self, hand_state: HandTrackerState) -> None:
        """Secret Sanctum: Ma Thach Spell Upgrades, 4 Relics, Hidden Spell & True Past of Nox."""
        self.screen.fill(C_BG_DARK)
        self._draw_dust(C_PURPLE)

        hdr = self.font_h1.render("CĂN PHÒNG BÍ MẬT — MA THẠCH, CỔ VẬT & KÝ ỨC", True, C_GOLD)
        self.screen.blit(hdr, (46, 22))
        stat_s = self.font_body_b.render(
            f"Viên Ma Thạch: {self.magic_stones}   •   Mảnh Ký Ức: {len(self.collected_memories)}/5   •   "
            f"Cổ Vật: {len(self.collected_relics)}/4   •   Thanh Tịnh: {self.light_score} / Hắc Ám: {self.dark_score}",
            True,
            C_CYAN,
        )
        self.screen.blit(stat_s, (46, 72))

        # Column 1 (Left): Ma Thach Spell Upgrades
        col1_t = self.font_h2.render("NÂNG CẤP PHÉP (1 MA THẠCH)", True, C_GOLD)
        self.screen.blit(col1_t, (46, 124))
        mouse_pos = pygame.mouse.get_pos()
        hand_c = self._get_hand_cursor(hand_state)
        for idx, sp_id in enumerate(UPGRADEABLE_SPELLS):
            r = self.secret_upg_rects[idx]
            sp = SPELLS[sp_id]
            upg_name, upg_desc = SPELL_UPGRADE_INFO[sp_id]
            unlocked = sp_id in self.unlocked_spells
            upgraded = sp_id in self.upgraded_spells
            can_buy = unlocked and not upgraded and self.magic_stones > 0
            hov = r.collidepoint(mouse_pos) or (hand_c is not None and r.collidepoint(hand_c))

            self.uxui.draw_9slice(self.screen, "violet" if (upgraded or hov) else "obsidian", r, alpha=238)
            pygame.draw.rect(self.screen, C_GOLD if upgraded else (sp["color"] if can_buy else C_BORDER), r, 2 if (upgraded or hov) else 1, border_radius=8)

            rf = self.uxui.rarity_frames.get(sp_id)
            ic = self.uxui.skill_icons.get(sp_id)
            if rf is not None:
                self.screen.blit(rf, (r.x + 10, r.y + 18))
            if ic is not None:
                self.screen.blit(ic, (r.x + 14, r.y + 22))

            tag = "[MAX]" if upgraded else ("[NÂNG CẤP]" if can_buy else ("[KHÓA]" if not unlocked else "[THIẾU ĐÁ]"))
            tag_c = C_GOLD if upgraded else (C_GREEN if can_buy else C_TEXT_DIM)
            t1 = self.font_small.render(f"[{idx + 1}] {upg_name}", True, sp["color"] if unlocked else C_TEXT_DIM)
            self.screen.blit(t1, (r.x + 70, r.y + 10))
            for li, wl in enumerate(_wrap_text(upg_desc, self.font_tiny, r.w - 82)[:2]):
                self.screen.blit(self.font_tiny.render(wl, True, C_TEXT), (r.x + 70, r.y + 36 + li * 16))
            ts = self.font_tiny.render(tag, True, tag_c)
            self.screen.blit(ts, (r.right - ts.get_width() - 10, r.y + 10))

        # Column 2 (Center): 4 Ancient Relics + Hidden Spell Ritual
        col2_t = self.font_h2.render("CỔ VẬT & PHÉP THUẬT ẨN", True, C_SHIELD)
        self.screen.blit(col2_t, (452, 124))
        for idx, (rid, rinfo) in enumerate(RELICS.items()):
            rr = pygame.Rect(448, 166 + idx * 76, 384, 66)
            owned = rid in self.collected_relics
            self.uxui.draw_9slice(self.screen, "violet" if owned else "obsidian", rr, alpha=232)
            pygame.draw.rect(self.screen, rinfo["color"] if owned else C_BORDER, rr, 2 if owned else 1, border_radius=8)
            st_lbl = "[ĐÃ MỞ]" if owned else f"[Ch.{rinfo['chapter']}]"
            t1 = self.font_small.render(rinfo["name"], True, rinfo["color"] if owned else C_TEXT_DIM)
            t2 = self.font_tiny.render(rinfo["bonus_desc"], True, C_TEXT if owned else (110, 108, 134))
            t3 = self.font_tiny.render(st_lbl, True, C_GREEN if owned else C_TEXT_DIM)
            self.screen.blit(t1, (rr.x + 14, rr.y + 10))
            self.screen.blit(t2, (rr.x + 14, rr.y + 38))
            self.screen.blit(t3, (rr.right - t3.get_width() - 10, rr.y + 10))

        self.secret_nova_btn.label = (
            "PHÉP ẨN: TINH VÂN HƯ VÔ [ĐÃ MỞ]" if "nova" in self.unlocked_spells else "[U] THỨC TỈNH PHÉP ẨN: TINH VÂN HƯ VÔ"
        )
        self.secret_nova_btn.draw(self.screen, self.font_small, self.font_tiny, uxui=self.uxui)

        # Column 3 (Right): 5 Aether Memory Shards — True Past of Nox!
        col3_t = self.font_h2.render("QUÁ KHỨ THẬT CỦA NOX", True, C_PURPLE)
        self.screen.blit(col3_t, (856, 124))
        for ch_i in range(1, 6):
            mr = pygame.Rect(852, 166 + (ch_i - 1) * 86, 392, 78)
            found = ch_i in self.collected_memories
            self.uxui.draw_9slice(self.screen, "obsidian", mr, alpha=236)
            pygame.draw.rect(self.screen, C_GOLD if found else C_BORDER, mr, 1, border_radius=6)
            m_title, m_body = AETHER_MEMORY_LORE[ch_i]
            if found:
                self.screen.blit(self.font_tiny.render(m_title, True, C_GOLD), (mr.x + 10, mr.y + 6))
                for li, wl in enumerate(_wrap_text(m_body, self.font_tiny, mr.w - 20)[:3]):
                    self.screen.blit(self.font_tiny.render(wl, True, C_TEXT), (mr.x + 10, mr.y + 24 + li * 16))
            else:
                self.screen.blit(self.font_tiny.render(f"Mảnh Ký Ức #{ch_i} — [CHƯA TÌM THẤY]", True, C_TEXT_DIM), (mr.x + 10, mr.y + 14))
                self.screen.blit(
                    self.font_tiny.render(f"Nhặt cầu ánh sáng vàng xuất hiện trong trận đấu Chương {ch_i}!", True, (124, 120, 148)),
                    (mr.x + 10, mr.y + 40),
                )

        self.secret_back_btn.draw(self.screen, self.font_body_b, self.font_small, uxui=self.uxui)
        self.tracker.render_pip(self.screen, pygame.Rect(SCREEN_W - 216, 12, 200, 108), self.font_tiny, hand_state)

    def _render_final_choice(self, hand_state: HandTrackerState) -> None:
        self.screen.blit(self.art.arenas[5], (0, 0))
        ov = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        ov.fill((10, 6, 22, 180))
        self.screen.blit(ov, (0, 0))
        self._draw_dust(C_GOLD)

        hdr = self.font_h1.render("PHÁN QUYẾT CUỐI CÙNG — TRÁI TIM VĨNH CỬU", True, C_GOLD)
        self.screen.blit(hdr, (SCREEN_W // 2 - hdr.get_width() // 2, 48))

        self.art.draw_heart_of_eternity(self.screen, (SCREEN_W // 2, 190), 5, self.time_elapsed, radius=64)

        for idx, line in enumerate(FINAL_CHOICE_PROMPT.split("\n")):
            t = self.font_body.render(line, True, C_TEXT)
            self.screen.blit(t, (SCREEN_W // 2 - t.get_width() // 2, 286 + idx * 30))

        self.choice_btn_1.draw(self.screen, self.font_h2, self.font_small, uxui=self.uxui)
        self.choice_btn_2.draw(self.screen, self.font_h2, self.font_small, uxui=self.uxui)

        hint = self.font_small.render(
            "Đưa bàn tay sang Trái/Phải và Chụm ngón (hoặc giữ 0.8s) • Click chuột • Bấm phím [1] hoặc [2]",
            True,
            C_CYAN,
        )
        self.screen.blit(hint, (SCREEN_W // 2 - hint.get_width() // 2, 608))

        if self.show_pip:
            self.tracker.render_pip(
                self.screen, pygame.Rect(SCREEN_W - 236, 18, 220, 152), self.font_tiny, hand_state
            )

    def _render_ending_done(self, hand_state: HandTrackerState) -> None:
        scene_key = f"ending_{self.chosen_ending}"
        self.screen.blit(self.art.scenes[scene_key], (0, 0))
        ov = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        ov.fill((8, 6, 18, 120))
        self.screen.blit(ov, (0, 0))
        self._draw_dust(C_GOLD if self.chosen_ending == 1 else C_PURPLE)

        title = ENDING_1_TITLE if self.chosen_ending == 1 else ENDING_2_TITLE
        col = C_GOLD if self.chosen_ending == 1 else C_PURPLE
        t1 = self.font_h1.render(title, True, col)
        self.screen.blit(t1, (SCREEN_W // 2 - t1.get_width() // 2, 210))

        sub_txt = (
            "Cảm ơn bạn đã hoàn thành hành trình của THE LAST MAGE!"
        )
        t2 = self.font_h2.render(sub_txt, True, C_TEXT)
        self.screen.blit(t2, (SCREEN_W // 2 - t2.get_width() // 2, 276))

        t3 = self.font_body.render(
            "[ Nhấn R để chọn lại Kết cục kia  •  Space / Click / Chụm ngón để về Menu chính ]",
            True,
            C_CYAN,
        )
        self.screen.blit(t3, (SCREEN_W // 2 - t3.get_width() // 2, 560))

        self.tracker.render_pip(
            self.screen, pygame.Rect(SCREEN_W - 236, 18, 220, 154), self.font_tiny, hand_state
        )

    def _render_defeat(self, hand_state: HandTrackerState) -> None:
        self.screen.fill((16, 8, 14))
        hdr = self.font_title.render("AETHER ĐÃ GỤC NGÃ", True, C_CRIMSON)
        self.screen.blit(hdr, (SCREEN_W // 2 - hdr.get_width() // 2, 186))
        sub = self.font_body.render(
            f"Ngọn lửa ma thuật vẫn chưa tắt. Hãy đứng dậy đối mặt lại với {CHAPTERS[self.current_chapter].boss_name}!",
            True,
            C_TEXT,
        )
        self.screen.blit(sub, (SCREEN_W // 2 - sub.get_width() // 2, 286))
        self.defeat_retry_btn.draw(self.screen, self.font_body_b, self.font_small, uxui=self.uxui)
        self.defeat_menu_btn.draw(self.screen, self.font_body_b, self.font_small, uxui=self.uxui)

        if self.show_pip:
            self.tracker.render_pip(
                self.screen, pygame.Rect(SCREEN_W - 236, 18, 220, 152), self.font_tiny, hand_state
            )

    def _render_pause_overlay(self) -> None:
        ov = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        ov.fill((8, 6, 18, 185))
        self.screen.blit(ov, (0, 0))
        pbox = pygame.Rect(SCREEN_W // 2 - 260, 185, 520, 310)
        self.uxui.draw_9slice(self.screen, "obsidian", pbox, alpha=244)
        t1 = self.font_h1.render("TẠM DỪNG", True, C_GOLD)
        self.screen.blit(t1, (SCREEN_W // 2 - t1.get_width() // 2, 220))
        lines = [
            "ESC — Tiếp tục trận chiến",
            "R — Đấu lại chương hiện tại",
            "Camera 21 điểm ảnh luôn bật",
            "M — Về Menu chính",
        ]
        for idx, line in enumerate(lines):
            s = self.font_body.render(line, True, C_TEXT)
            self.screen.blit(s, (SCREEN_W // 2 - s.get_width() // 2, 300 + idx * 40))

    def _render_hidden_menu(self, hand_state: HandTrackerState) -> None:
        """Secret Hidden Menu (toggled anytime with key H) to unlock/lock skills & test spells."""
        ov = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        ov.fill((6, 4, 14, 205))
        self.screen.blit(ov, (0, 0))

        panel_rect = pygame.Rect(SCREEN_W // 2 - 370, 44, 740, 608)
        if not self.uxui.draw_9slice(self.screen, "ornate", panel_rect, alpha=248):
            pygame.draw.rect(self.screen, C_PANEL, panel_rect, border_radius=12)
            pygame.draw.rect(self.screen, C_BORDER_GOLD, panel_rect, 2, border_radius=12)

        hdr = self.font_h1.render("SỔ PHÉP BÍ MẬT — MỞ KHÓA KỸ NĂNG", True, C_GOLD)
        self.screen.blit(hdr, (panel_rect.centerx - hdr.get_width() // 2, panel_rect.y + 18))
        sub = self.font_small.render(
            "Menu ẩn (Phím H) • Click / 1–6 mở 6 kỹ năng (gồm Phép Ẩn) • Phím M thêm Ma Thạch & Mở Ký ức",
            True,
            C_TEXT_DIM,
        )
        self.screen.blit(sub, (panel_rect.centerx - sub.get_width() // 2, panel_rect.y + 62))

        mouse_pos = pygame.mouse.get_pos()
        hand_cursor = self._get_hand_cursor(hand_state)

        for idx, sp_id in enumerate(ALL_SPELLS_WITH_SECRET):
            sp = SPELLS[sp_id]
            r = self.hidden_spell_rects[idx]
            unlocked = sp_id in self.unlocked_spells
            hov = r.collidepoint(mouse_pos) or (hand_cursor is not None and r.collidepoint(hand_cursor))

            if not self.uxui.draw_9slice(self.screen, "violet" if unlocked else "obsidian", r, alpha=236):
                pygame.draw.rect(self.screen, (32, 28, 56) if unlocked else (18, 16, 30), r, border_radius=8)
            border_c = sp["color"] if (hov or unlocked) else C_BORDER
            pygame.draw.rect(self.screen, border_c, r, 2 if (hov or unlocked) else 1, border_radius=8)

            rf = self.uxui.rarity_frames.get(sp_id if unlocked else "locked")
            ic = self.uxui.skill_icons.get(sp_id)
            if rf is not None:
                self.screen.blit(rf, (r.x + 8, r.y + 1))
            if ic is not None:
                ic_s = ic.copy()
                if not unlocked:
                    ic_s.set_alpha(90)
                self.screen.blit(ic_s, (r.x + 12, r.y + 5))

            title_t = self.font_body_b.render(
                f"[{idx + 1}] {sp['name']} ({sp['en_name']})",
                True,
                sp["color"] if unlocked else C_TEXT_DIM,
            )
            gest_t = self.font_small.render(
                f"Cử chỉ: {sp['gesture_vi']}  •  Phím: {sp['key_hint']}",
                True,
                C_TEXT if unlocked else (120, 116, 142),
            )
            self.screen.blit(title_t, (r.x + 70, r.y + 4))
            self.screen.blit(gest_t, (r.x + 70, r.y + 28))

            badge_txt = "ĐÃ MỞ" if unlocked else "ĐANG KHÓA"
            badge_col = C_GREEN if unlocked else C_CRIMSON
            badge_r = pygame.Rect(r.right - 126, r.centery - 14, 112, 28)
            pygame.draw.rect(self.screen, (14, 12, 26), badge_r, border_radius=6)
            pygame.draw.rect(self.screen, badge_col, badge_r, 2, border_radius=6)
            bs = self.font_small.render(badge_txt, True, badge_col)
            self.screen.blit(bs, (badge_r.centerx - bs.get_width() // 2, badge_r.centery - bs.get_height() // 2))

        self.hidden_inf_mana_btn.label = (
            "[G] VÔ HẠN MP: BẬT" if self.player.infinite_mana else "[G] VÔ HẠN MP: TẮT"
        )
        self.hidden_unlock_all_btn.draw(self.screen, self.font_small, self.font_tiny, uxui=self.uxui)
        self.hidden_refill_btn.draw(self.screen, self.font_small, self.font_tiny, uxui=self.uxui)
        self.hidden_inf_mana_btn.draw(self.screen, self.font_small, self.font_tiny, uxui=self.uxui)
        self.hidden_secrets_btn.draw(self.screen, self.font_small, self.font_tiny, uxui=self.uxui)
        self.hidden_close_btn.draw(self.screen, self.font_small, self.font_tiny, uxui=self.uxui)
