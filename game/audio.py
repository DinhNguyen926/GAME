"""Procedural retro sound effects synthesizer using numpy and pygame.mixer."""

from __future__ import annotations

from typing import Dict
import numpy as np
import pygame


class SoundBank:
    """Generates retro pixel-RPG sound effects in memory (zero external audio files)."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = False
        self.sounds: Dict[str, pygame.mixer.Sound] = {}
        if not enabled:
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self.enabled = True
            self._build_sfx()
        except Exception:
            self.enabled = False

    def _to_sound(self, wave: np.ndarray, volume: float = 0.35) -> pygame.mixer.Sound:
        clipped = np.clip(wave * volume, -1.0, 1.0)
        samples = (clipped * 32767).astype(np.int16)
        return pygame.mixer.Sound(buffer=samples.tobytes())

    def _build_sfx(self) -> None:
        sr = 22050

        # 1. Arcane Bolt: crisp descending synth chirp
        t = np.linspace(0, 0.11, int(sr * 0.11), False)
        freq = np.linspace(860, 420, len(t))
        w = np.sin(2 * np.pi * np.cumsum(freq) / sr) * np.exp(-t * 22)
        self.sounds["arcane"] = self._to_sound(w, 0.28)

        # 2. Fireball: punchy low boom + crackle noise
        t = np.linspace(0, 0.28, int(sr * 0.28), False)
        rng = np.random.default_rng(42)
        noise = rng.uniform(-1, 1, len(t))
        low = np.sin(2 * np.pi * np.cumsum(np.linspace(220, 58, len(t))) / sr)
        w = (low * 0.65 + noise * 0.45) * np.exp(-t * 9.5)
        self.sounds["fireball"] = self._to_sound(w, 0.38)

        # 3. Ice Arrow: crystalline high shimmer
        t = np.linspace(0, 0.18, int(sr * 0.18), False)
        w = (
            np.sin(2 * np.pi * 1320 * t) * 0.5
            + np.sin(2 * np.pi * 1980 * t) * 0.35
            + np.sin(2 * np.pi * 2640 * t) * 0.2
        ) * np.exp(-t * 16)
        self.sounds["ice_arrow"] = self._to_sound(w, 0.26)

        # 4. Thunder: sharp electric crack + rumble
        t = np.linspace(0, 0.42, int(sr * 0.42), False)
        noise = rng.uniform(-1, 1, len(t))
        zap = np.sign(np.sin(2 * np.pi * np.cumsum(np.linspace(1400, 90, len(t))) / sr))
        w = (noise * 0.6 + zap * 0.4) * np.exp(-t * 6.5)
        self.sounds["thunder"] = self._to_sound(w, 0.42)

        # 5. Shield reflect: bright harmonic ping
        t = np.linspace(0, 0.16, int(sr * 0.16), False)
        w = (np.sin(2 * np.pi * 740 * t) + 0.6 * np.sin(2 * np.pi * 1110 * t)) * np.exp(-t * 14)
        self.sounds["reflect"] = self._to_sound(w, 0.32)

        # 6. Boss hit: percussive thud
        t = np.linspace(0, 0.09, int(sr * 0.09), False)
        w = np.sign(np.sin(2 * np.pi * np.linspace(190, 95, len(t)) * t)) * np.exp(-t * 28)
        self.sounds["hit_boss"] = self._to_sound(w, 0.22)

        # 7. Player hurt: harsh downward buzzer
        t = np.linspace(0, 0.22, int(sr * 0.22), False)
        w = np.sign(np.sin(2 * np.pi * np.cumsum(np.linspace(320, 110, len(t))) / sr)) * np.exp(-t * 10)
        self.sounds["hit_player"] = self._to_sound(w, 0.36)

        # 8. Dialogue blip / UI confirm
        t = np.linspace(0, 0.06, int(sr * 0.06), False)
        w = np.sin(2 * np.pi * 620 * t) * np.exp(-t * 32)
        self.sounds["ui"] = self._to_sound(w, 0.20)

        # 9. Boss phase 2 / roar
        t = np.linspace(0, 0.50, int(sr * 0.50), False)
        w = (
            np.sin(2 * np.pi * np.cumsum(np.linspace(180, 72, len(t))) / sr) * 0.6
            + np.sin(2 * np.pi * np.cumsum(np.linspace(270, 108, len(t))) / sr) * 0.4
        ) * np.exp(-t * 4.5)
        self.sounds["phase2"] = self._to_sound(w, 0.40)

        # 10. Victory / Memory chime (arpeggio)
        notes = [523.25, 659.25, 783.99, 1046.5]
        chunks = []
        for f in notes:
            tn = np.linspace(0, 0.14, int(sr * 0.14), False)
            chunks.append(np.sin(2 * np.pi * f * tn) * np.exp(-tn * 8))
        w = np.concatenate(chunks)
        self.sounds["victory"] = self._to_sound(w, 0.34)

        # 11. Boss Form II Transformation (dramatic rising energy surge + bass shockwave boom!)
        t1 = np.linspace(0, 0.95, int(sr * 0.95), False)
        rise_f = np.linspace(110, 660, len(t1))
        surge = (
            np.sin(2 * np.pi * np.cumsum(rise_f) / sr) * 0.45
            + np.sin(2 * np.pi * np.cumsum(rise_f * 1.5) / sr) * 0.30
            + np.sign(np.sin(2 * np.pi * np.cumsum(rise_f * 0.5) / sr)) * 0.25
        ) * (t1 / 0.95)
        t2 = np.linspace(0, 0.65, int(sr * 0.65), False)
        boom_f = np.linspace(180, 42, len(t2))
        boom = (
            np.sin(2 * np.pi * np.cumsum(boom_f) / sr) * 0.65
            + rng.uniform(-1, 1, len(t2)) * 0.35
        ) * np.exp(-t2 * 4.2)
        self.sounds["transform"] = self._to_sound(np.concatenate([surge, boom]), 0.48)

        # 12. Boss Ultimate Charge Warning (urgent ominous twin chime)
        t_u = np.linspace(0, 0.46, int(sr * 0.46), False)
        u_wave = (
            np.sin(2 * np.pi * 440 * t_u) * 0.5
            + np.sin(2 * np.pi * 622.25 * t_u) * 0.45
            + np.sin(2 * np.pi * 220 * t_u) * 0.35
        ) * np.exp(-t_u * 4.5)
        self.sounds["ultimate"] = self._to_sound(u_wave, 0.40)

        # 13. Hidden Spell Arcane Nova (cosmic resonant blast)
        t_n = np.linspace(0, 0.60, int(sr * 0.60), False)
        nf = np.linspace(980, 140, len(t_n))
        n_wave = (
            np.sin(2 * np.pi * np.cumsum(nf) / sr) * 0.55
            + np.sin(2 * np.pi * np.cumsum(nf * 0.5) / sr) * 0.35
            + rng.uniform(-1, 1, len(t_n)) * 0.25
        ) * np.exp(-t_n * 4.8)
        self.sounds["nova"] = self._to_sound(n_wave, 0.45)

        # 14. Memory Shard / Relic / Upgrade shimmer
        m_notes = [659.25, 880.0, 1174.66, 1318.51]
        m_chunks = []
        for f in m_notes:
            tm = np.linspace(0, 0.11, int(sr * 0.11), False)
            m_chunks.append(np.sin(2 * np.pi * f * tm) * np.exp(-tm * 9.5))
        self.sounds["secret"] = self._to_sound(np.concatenate(m_chunks), 0.34)

    def play(self, name: str) -> None:
        if not self.enabled:
            return
        snd = self.sounds.get(name)
        if snd is not None:
            try:
                snd.play()
            except Exception:
                pass
