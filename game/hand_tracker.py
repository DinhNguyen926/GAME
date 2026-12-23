"""21-point Hand Landmark Tracker using MediaPipe Tasks (hand_landmarker.task).

Always keeps the webcam running on a background thread with automatic backend
fallback & reconnection, overlaying the 21 hand landmarks whenever
hand_landmarker.task is present. Pygame stays locked at 60 FPS without stutter.
"""

from __future__ import annotations

import collections
import math
import os
import threading
import time
from dataclasses import dataclass, field
from typing import Deque, List, Optional, Tuple

import cv2
import numpy as np
import pygame

from .config import (
    DEFAULT_MODEL_PATHS,
    FINGERTIP_IDS,
    GESTURE_FIST,
    GESTURE_FOUR,
    GESTURE_LABELS_VI,
    GESTURE_NONE,
    GESTURE_OPEN_PALM,
    GESTURE_PEACE,
    GESTURE_PINCH,
    GESTURE_POINT,
    GESTURE_THREE,
    HAND_CONNECTIONS,
)


@dataclass
class SingleHandData:
    landmarks: List[Tuple[float, float, float]]  # 21 (x, y, z) normalized in [0, 1]
    palm_pos: Tuple[float, float]                # normalized palm center
    aim_dir: Tuple[float, float]                 # normalized unit vector from palm -> index tip
    gesture: str
    handedness: str = "Right"
    extended_count: int = 0
    pinch_ratio: float = 1.0


@dataclass
class HandTrackerState:
    available: bool = False
    camera_open: bool = False
    active: bool = False
    status_text: str = "Đang bật camera..."
    model_path: Optional[str] = None
    hands: List[SingleHandData] = field(default_factory=list)
    move_pos: Optional[Tuple[float, float]] = None   # smoothed normalized [0..1, 0..1]
    move_vel: Tuple[float, float] = (0.0, 0.0)       # normalized velocity vector
    aim_dir: Tuple[float, float] = (1.0, 0.0)
    gesture: str = GESTURE_NONE
    pinch_active: bool = False
    pinch_just_pressed: bool = False
    flick_dash: bool = False                         # edge-triggered fast hand flick dash
    hand_speed: float = 0.0
    fps: float = 0.0
    frame_rgb: Optional[np.ndarray] = None


class _OneEuroAxis:
    """One-Euro Filter for ultra-low-latency, zero-jitter 1D hand coordinate smoothing."""

    def __init__(self, min_cutoff: float = 1.6, beta: float = 0.14, d_cutoff: float = 1.0) -> None:
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        self.x_prev: Optional[float] = None
        self.dx_prev: float = 0.0

    @staticmethod
    def _alpha(cutoff: float, dt: float) -> float:
        tau = 1.0 / (2.0 * math.pi * max(1e-4, cutoff))
        return 1.0 / (1.0 + tau / max(1e-4, dt))

    def reset(self) -> None:
        self.x_prev = None
        self.dx_prev = 0.0

    def filter(self, x: float, dt: float) -> float:
        if self.x_prev is None:
            self.x_prev = x
            self.dx_prev = 0.0
            return x
        dx = (x - self.x_prev) / max(1e-4, dt)
        a_d = self._alpha(self.d_cutoff, dt)
        dx_hat = a_d * dx + (1.0 - a_d) * self.dx_prev
        cutoff = self.min_cutoff + self.beta * abs(dx_hat)
        a = self._alpha(cutoff, dt)
        x_hat = a * x + (1.0 - a) * self.x_prev
        self.x_prev = x_hat
        self.dx_prev = dx_hat
        return x_hat


def _dist2d(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def classify_21_landmarks(
    landmarks: List[Tuple[float, float, float]],
) -> Tuple[str, int, float, Tuple[float, float], Tuple[float, float]]:
    """Classify a single hand's 21 landmarks into a game gesture + palm + aim vector."""
    wrist = landmarks[0]
    mid_mcp = landmarks[9]
    palm_scale = max(0.025, _dist2d(wrist, mid_mcp))

    # Stable palm anchor weighted toward wrist(0) & middle MCP(9) so curling fingers
    # to cast Fist/Peace/Three does NOT jerk Aether's position!
    palm_x = (
        landmarks[0][0] * 0.30
        + landmarks[9][0] * 0.30
        + landmarks[5][0] * 0.15
        + landmarks[13][0] * 0.13
        + landmarks[17][0] * 0.12
    )
    palm_y = (
        landmarks[0][1] * 0.30
        + landmarks[9][1] * 0.30
        + landmarks[5][1] * 0.15
        + landmarks[13][1] * 0.13
        + landmarks[17][1] * 0.12
    )

    # Aim direction from palm toward index fingertip (landmark 8)
    dx = landmarks[8][0] - palm_x
    dy = landmarks[8][1] - palm_y
    aim_len = math.hypot(dx, dy)
    if aim_len > 1e-4:
        aim_dir = (dx / aim_len, dy / aim_len)
    else:
        aim_dir = (1.0, 0.0)

    def is_finger_extended(tip_i: int, pip_i: int, mcp_i: int) -> bool:
        d_tip_w = _dist2d(landmarks[tip_i], wrist)
        d_pip_w = _dist2d(landmarks[pip_i], wrist)
        d_tip_mcp = _dist2d(landmarks[tip_i], landmarks[mcp_i])
        return d_tip_w > d_pip_w * 1.08 and d_tip_mcp > palm_scale * 0.42

    index_up = is_finger_extended(8, 6, 5)
    middle_up = is_finger_extended(12, 10, 9)
    ring_up = is_finger_extended(16, 14, 13)
    pinky_up = is_finger_extended(20, 18, 17)

    d_thumb_tip = _dist2d(landmarks[4], landmarks[17])
    d_thumb_ip = _dist2d(landmarks[3], landmarks[17])
    d_thumb_idx = _dist2d(landmarks[4], landmarks[5])
    thumb_up = d_thumb_tip > d_thumb_ip * 1.07 and d_thumb_idx > palm_scale * 0.42

    non_thumb = int(index_up) + int(middle_up) + int(ring_up) + int(pinky_up)
    total_up = non_thumb + int(thumb_up)

    pinch_ratio = _dist2d(landmarks[4], landmarks[8]) / palm_scale

    if non_thumb == 0:
        gesture = GESTURE_FIST
    elif pinch_ratio < 0.36 and (middle_up or ring_up or pinky_up):
        gesture = GESTURE_PINCH
    elif index_up and not middle_up and not ring_up and not pinky_up:
        gesture = GESTURE_POINT
    elif index_up and middle_up and not ring_up and not pinky_up:
        gesture = GESTURE_PEACE
    elif index_up and middle_up and ring_up and not pinky_up:
        gesture = GESTURE_THREE
    elif non_thumb >= 4:
        # 4 non-thumb fingers with thumb tucked = GESTURE_FOUR (Hidden Spell); all 5 open = OPEN_PALM
        gesture = GESTURE_OPEN_PALM if thumb_up else GESTURE_FOUR
    elif non_thumb == 3:
        gesture = GESTURE_THREE
    elif non_thumb == 2:
        gesture = GESTURE_PEACE
    else:
        gesture = GESTURE_POINT

    return gesture, total_up, pinch_ratio, (palm_x, palm_y), aim_dir


def resolve_model_path(explicit_path: Optional[str] = None) -> Optional[str]:
    candidates: List[str] = []
    if explicit_path:
        candidates.append(explicit_path)
    candidates.extend(DEFAULT_MODEL_PATHS)
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    return None


class HandTracker:
    """Always-on webcam + threaded MediaPipe HandLandmarker tracker (21 landmarks)."""

    def __init__(
        self,
        model_path: Optional[str] = None,
        camera_index: int = 0,
        capture_size: Tuple[int, int] = (480, 360),
    ) -> None:
        self.requested_model = model_path
        self.camera_index = camera_index
        self.capture_size = capture_size

        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

        self._state = HandTrackerState()
        self._gesture_history: Deque[str] = collections.deque(maxlen=3)
        self._filter_x = _OneEuroAxis(min_cutoff=1.15, beta=0.06)
        self._filter_y = _OneEuroAxis(min_cutoff=1.15, beta=0.06)
        self._smooth_pos: Optional[Tuple[float, float]] = None
        self._prev_pos: Optional[Tuple[float, float]] = None
        self._last_filter_t: float = 0.0
        self._last_seen_hand_t: float = 0.0
        self._last_flick_t: float = 0.0
        self._prev_pinch: bool = False

    def start(self) -> None:
        """Always launch the background camera + 21-point landmark thread."""
        if self._thread and self._thread.is_alive():
            return
        with self._lock:
            self._state.status_text = "Đang bật camera..."
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run_loop, daemon=True, name="HandTrackerThread"
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.5)
        self._thread = None

    def _open_camera(self) -> Optional[cv2.VideoCapture]:
        """Try multiple backends and indices so webcam turns on reliably."""
        indices = [self.camera_index]
        for idx in (0, 1, 2):
            if idx not in indices:
                indices.append(idx)

        backends = [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY] if os.name == "nt" else [cv2.CAP_ANY]

        for idx in indices:
            for backend in backends:
                if self._stop_event.is_set():
                    return None
                cap = None
                try:
                    cap = cv2.VideoCapture(idx, backend)
                    if cap is not None and cap.isOpened():
                        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.capture_size[0])
                        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.capture_size[1])
                        cap.set(cv2.CAP_PROP_FPS, 30)
                        ok, frame = cap.read()
                        if ok and frame is not None and frame.size > 0:
                            return cap
                    if cap is not None:
                        cap.release()
                except Exception:
                    if cap is not None:
                        try:
                            cap.release()
                        except Exception:
                            pass
        return None

    def _init_landmarker(self, model_path: str):
        os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
        import mediapipe as mp
        from mediapipe.tasks import python as mp_python
        from mediapipe.tasks.python import vision

        base_options = mp_python.BaseOptions(model_asset_path=model_path)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.VIDEO,
            num_hands=2,
            min_hand_detection_confidence=0.52,
            min_hand_presence_confidence=0.48,
            min_tracking_confidence=0.48,
        )
        return mp, vision.HandLandmarker.create_from_options(options)

    def _run_loop(self) -> None:
        cap: Optional[cv2.VideoCapture] = None
        landmarker = None
        mp_mod = None
        loaded_model_path: Optional[str] = None
        last_model_check = 0.0
        last_ts_ms = 0
        fps_counter = 0
        fps_timer = time.monotonic()
        measured_fps = 0.0
        fail_reads = 0

        try:
            while not self._stop_event.is_set():
                # 1. Always ensure camera is open (auto-reconnect if unplugged/busy)
                if cap is None or not cap.isOpened():
                    with self._lock:
                        self._state.camera_open = False
                        self._state.status_text = "Đang kết nối lại Webcam..."
                    cap = self._open_camera()
                    if cap is None:
                        with self._lock:
                            self._state.camera_open = False
                            self._state.available = False
                            self._state.active = False
                            self._state.status_text = "Chưa tìm thấy Webcam (đang tự dò lại...)"
                        time.sleep(1.0)
                        continue
                    fail_reads = 0
                    with self._lock:
                        self._state.camera_open = True

                # 2. Load hand_landmarker.task if available (re-check every 2s if missing)
                now_mono = time.monotonic()
                if landmarker is None and (now_mono - last_model_check >= 2.0):
                    last_model_check = now_mono
                    resolved = resolve_model_path(self.requested_model)
                    if resolved:
                        try:
                            mp_mod, landmarker = self._init_landmarker(resolved)
                            loaded_model_path = resolved
                            with self._lock:
                                self._state.model_path = resolved
                                self._state.available = True
                                self._state.active = True
                                self._state.status_text = "Camera BẬT • Hand Landmarker 21 điểm sẵn sàng"
                        except Exception as exc:  # noqa: BLE001
                            landmarker = None
                            with self._lock:
                                self._state.available = False
                                self._state.status_text = f"Camera BẬT • Lỗi model: {type(exc).__name__}"
                    else:
                        with self._lock:
                            self._state.available = False
                            self._state.active = False
                            self._state.status_text = "Camera BẬT • Đặt file hand_landmarker.task để điều khiển tay"

                # 3. Read frame from always-on camera
                ok, frame = cap.read()
                if not ok or frame is None:
                    fail_reads += 1
                    if fail_reads >= 25:
                        try:
                            cap.release()
                        except Exception:
                            pass
                        cap = None
                    time.sleep(0.02)
                    continue
                fail_reads = 0

                # Mirror horizontally so left/right matches player movement
                frame = cv2.flip(frame, 1)
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                rgb_contig = np.ascontiguousarray(rgb)

                hands_parsed: List[SingleHandData] = []
                if landmarker is not None and mp_mod is not None:
                    now_ms = int(time.monotonic() * 1000)
                    if now_ms <= last_ts_ms:
                        now_ms = last_ts_ms + 1
                    last_ts_ms = now_ms

                    mp_image = mp_mod.Image(image_format=mp_mod.ImageFormat.SRGB, data=rgb_contig)
                    result = landmarker.detect_for_video(mp_image, now_ms)

                    if result and result.hand_landmarks:
                        for idx, lm_list in enumerate(result.hand_landmarks):
                            pts = [(float(p.x), float(p.y), float(p.z)) for p in lm_list]
                            gesture, ext_cnt, pinch_r, palm_pos, aim_dir = classify_21_landmarks(pts)
                            label = "Right"
                            if result.handedness and idx < len(result.handedness):
                                if result.handedness[idx]:
                                    label = result.handedness[idx][0].category_name
                            hands_parsed.append(
                                SingleHandData(
                                    landmarks=pts,
                                    palm_pos=palm_pos,
                                    aim_dir=aim_dir,
                                    gesture=gesture,
                                    handedness=label,
                                    extended_count=ext_cnt,
                                    pinch_ratio=pinch_r,
                                )
                            )

                # Assign movement hand and casting hand
                move_target: Optional[Tuple[float, float]] = None
                cast_gesture = GESTURE_NONE
                aim_dir = (1.0, 0.0)
                pinch_now = False

                if len(hands_parsed) == 1:
                    h = hands_parsed[0]
                    move_target = h.palm_pos
                    cast_gesture = h.gesture
                    aim_dir = h.aim_dir
                    pinch_now = h.gesture == GESTURE_PINCH
                elif len(hands_parsed) >= 2:
                    hands_sorted = sorted(hands_parsed, key=lambda h: h.palm_pos[0])
                    move_h = hands_sorted[0]
                    cast_h = hands_sorted[-1]
                    move_target = move_h.palm_pos
                    cast_gesture = cast_h.gesture
                    aim_dir = cast_h.aim_dir
                    pinch_now = (cast_h.gesture == GESTURE_PINCH) or (
                        move_h.gesture == GESTURE_PINCH
                    )

                speed = 0.0
                vel_xy = (0.0, 0.0)
                flick_now = False
                now_seen = time.monotonic()
                dt_f = max(0.008, min(0.12, now_seen - self._last_filter_t)) if self._last_filter_t > 0 else 0.033
                self._last_filter_t = now_seen

                if move_target is not None:
                    self._last_seen_hand_t = now_seen
                    # Comfortable active range [0.13..0.87] -> [0..1]
                    mx = max(0.0, min(1.0, (move_target[0] - 0.13) / 0.74))
                    my = max(0.0, min(1.0, (move_target[1] - 0.13) / 0.74))
                    sx = self._filter_x.filter(mx, dt_f)
                    sy = self._filter_y.filter(my, dt_f)
                    self._smooth_pos = (max(0.0, min(1.0, sx)), max(0.0, min(1.0, sy)))

                    if self._prev_pos is not None:
                        vx = (self._smooth_pos[0] - self._prev_pos[0]) / dt_f
                        vy = (self._smooth_pos[1] - self._prev_pos[1]) / dt_f
                        vel_xy = (vx, vy)
                        speed = math.hypot(vx, vy)
                        # Fast deliberate hand flick triggers Arcane Blink Dash (1.0s cooldown)
                        if speed > 3.4 and (now_seen - self._last_flick_t) > 1.0:
                            flick_now = True
                            self._last_flick_t = now_seen
                    self._prev_pos = self._smooth_pos
                else:
                    if (now_seen - self._last_seen_hand_t) > 0.35:
                        self._filter_x.reset()
                        self._filter_y.reset()
                    self._prev_pos = None

                # Low-latency 2-of-3 gesture lock so skill switching feels instant
                self._gesture_history.append(cast_gesture)
                stable_gesture = cast_gesture
                if len(self._gesture_history) >= 2 and self._gesture_history[-1] == self._gesture_history[-2]:
                    stable_gesture = self._gesture_history[-1]
                elif self._gesture_history:
                    counts = collections.Counter(self._gesture_history)
                    stable_gesture = counts.most_common(1)[0][0]

                preview = cv2.resize(rgb_contig, (320, 210), interpolation=cv2.INTER_AREA)

                fps_counter += 1
                now_t = time.monotonic()
                if now_t - fps_timer >= 0.5:
                    measured_fps = fps_counter / (now_t - fps_timer)
                    fps_counter = 0
                    fps_timer = now_t

                # Hold smoothed position briefly (0.22s) on momentary tracking drop
                keep_pos = self._smooth_pos if (hands_parsed or (now_seen - self._last_seen_hand_t) < 0.22) else None
                with self._lock:
                    self._state.camera_open = True
                    self._state.model_path = loaded_model_path
                    self._state.hands = hands_parsed
                    self._state.move_pos = keep_pos
                    self._state.move_vel = vel_xy
                    self._state.aim_dir = aim_dir
                    self._state.gesture = stable_gesture
                    self._state.pinch_active = pinch_now
                    if pinch_now and not self._prev_pinch:
                        self._state.pinch_just_pressed = True
                    if flick_now:
                        self._state.flick_dash = True
                    self._prev_pinch = pinch_now
                    self._state.hand_speed = speed
                    self._state.fps = measured_fps
                    self._state.frame_rgb = preview

        finally:
            if cap is not None:
                try:
                    cap.release()
                except Exception:
                    pass
            if landmarker is not None:
                try:
                    landmarker.close()
                except Exception:
                    pass

    def get_state(self) -> HandTrackerState:
        """Return a snapshot of the tracker state and consume edge-triggered flags."""
        with self._lock:
            snap = HandTrackerState(
                available=self._state.available,
                camera_open=self._state.camera_open,
                active=self._state.active,
                status_text=self._state.status_text,
                model_path=self._state.model_path,
                hands=list(self._state.hands),
                move_pos=self._state.move_pos,
                move_vel=self._state.move_vel,
                aim_dir=self._state.aim_dir,
                gesture=self._state.gesture,
                pinch_active=self._state.pinch_active,
                pinch_just_pressed=self._state.pinch_just_pressed,
                flick_dash=self._state.flick_dash,
                hand_speed=self._state.hand_speed,
                fps=self._state.fps,
                frame_rgb=self._state.frame_rgb,
            )
            self._state.pinch_just_pressed = False
            self._state.flick_dash = False
            return snap

    def render_pip(
        self,
        target: pygame.Surface,
        rect: pygame.Rect,
        font_small: pygame.font.Font,
        state: HandTrackerState,
    ) -> None:
        """Render the always-on live webcam feed with 21 glowing hand landmarks."""
        pygame.draw.rect(target, (12, 11, 22), rect, border_radius=8)
        img_rect = pygame.Rect(rect.x + 2, rect.y + 2, rect.w - 4, rect.h - 24)

        if state.frame_rgb is not None:
            h, w, _ = state.frame_rgb.shape
            surf = pygame.image.frombuffer(state.frame_rgb.tobytes(), (w, h), "RGB")
            if (w, h) != (img_rect.w, img_rect.h):
                surf = pygame.transform.smoothscale(surf, (img_rect.w, img_rect.h))
            target.blit(surf, img_rect.topleft)
            # LIVE camera indicator dot
            pygame.draw.circle(target, (255, 68, 78), (img_rect.x + 12, img_rect.y + 12), 5)
            cam_tag = font_small.render("CAM LIVE", True, (255, 236, 236))
            target.blit(cam_tag, (img_rect.x + 22, img_rect.y + 4))
        else:
            pygame.draw.rect(target, (22, 20, 38), img_rect)
            msg = "ĐANG BẬT CAMERA..." if not state.camera_open else "ĐANG NHẬN HÌNH..."
            txt = font_small.render(msg, True, (182, 174, 214))
            target.blit(txt, (img_rect.centerx - txt.get_width() // 2, img_rect.centery - 8))

        # Draw 21 hand landmarks & arcane skeleton connections
        sorted_hands = sorted(state.hands, key=lambda h: h.palm_pos[0]) if len(state.hands) >= 2 else state.hands
        for hand_idx, hand in enumerate(sorted_hands):
            line_col = (96, 224, 248) if hand_idx == 0 else (246, 206, 104)
            pts_px = [
                (
                    int(img_rect.x + lm[0] * img_rect.w),
                    int(img_rect.y + lm[1] * img_rect.h),
                )
                for lm in hand.landmarks
            ]
            for a, b in HAND_CONNECTIONS:
                pygame.draw.line(target, line_col, pts_px[a], pts_px[b], 2)
            for idx, pt in enumerate(pts_px):
                if idx in FINGERTIP_IDS:
                    pygame.draw.circle(target, (255, 232, 110), pt, 4)
                    pygame.draw.circle(target, (255, 255, 255), pt, 2)
                elif idx == 0:
                    pygame.draw.circle(target, (255, 110, 140), pt, 4)
                else:
                    pygame.draw.circle(target, (150, 230, 255), pt, 2)
            # Clear role tag when using 2 hands (Left=Move, Right=Cast)
            if len(sorted_hands) >= 2:
                role = "DI CHUYỂN" if hand_idx == 0 else "SKILL"
                rt = font_small.render(role, True, line_col)
                wx, wy = pts_px[0]
                target.blit(rt, (max(img_rect.x + 2, min(img_rect.right - rt.get_width() - 2, wx - rt.get_width() // 2)), max(img_rect.y + 18, wy - 18)))

        # Footer bar with detected gesture name
        footer = pygame.Rect(rect.x + 2, rect.bottom - 22, rect.w - 4, 20)
        pygame.draw.rect(target, (16, 14, 28), footer)
        g_label = GESTURE_LABELS_VI.get(state.gesture, state.gesture)
        if state.available and state.hands:
            label_str = f"21pt • {g_label}"
            col = (118, 245, 206)
        elif state.available and state.camera_open:
            label_str = "CAM BẬT • Đưa tay vào..."
            col = (246, 206, 104)
        elif state.camera_open:
            label_str = "CAM BẬT • Chưa thấy .task"
            col = (246, 206, 104)
        else:
            label_str = "Đang dò Webcam..."
            col = (186, 176, 214)

        lbl = font_small.render(label_str, True, col)
        target.blit(lbl, (footer.x + 6, footer.y + 2))

        border_col = (118, 245, 206) if state.hands else ((96, 224, 248) if state.camera_open else (98, 88, 148))
        pygame.draw.rect(target, border_col, rect, 2, border_radius=8)
