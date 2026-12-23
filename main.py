"""Entry point for THE LAST MAGE – 21-Point Hand-Controlled Pixel-Art RPG.

Automatically loads the pre-downloaded `hand_landmarker.task` model from the
project directory, enables the Deep-Night UX/UI & multi-frame pixel-art asset
pack (`Deep-Night-character-uxui`), and always keeps the webcam active.
"""

from __future__ import annotations

import argparse
import os
import tempfile

# Prevent MediaPipe/TensorFlow from hitting read-only ~/.keras on restricted systems
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
os.environ.setdefault("KERAS_HOME", os.path.join(tempfile.gettempdir(), "last_mage_keras"))

from game.config import BASE_DIR, RESOURCE_DIR
from game.engine import LastMageGame
from game.hand_tracker import resolve_model_path
from game.uxui_assets import DEEP_NIGHT_DIR, UI_KIT_DIR


DEFAULT_LOCAL_MODEL = (
    os.path.join(BASE_DIR, "hand_landmarker.task")
    if os.path.isfile(os.path.join(BASE_DIR, "hand_landmarker.task"))
    else os.path.join(RESOURCE_DIR, "hand_landmarker.task")
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="THE LAST MAGE – Hand-Controlled Pygame RPG (21-Point Hand Landmarker + Deep-Night UX/UI)"
    )
    parser.add_argument(
        "--model",
        type=str,
        default=DEFAULT_LOCAL_MODEL,
        help="Đường dẫn tới file hand_landmarker.task (mặc định: F:\\Nguyen_Lo\\hand_landmarker.task)",
    )
    parser.add_argument(
        "--camera",
        type=int,
        default=0,
        help="Chỉ số webcam (mặc định: 0, camera luôn bật)",
    )
    parser.add_argument(
        "--mute",
        action="store_true",
        help="Tắt âm thanh",
    )
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="Kiểm tra nhanh model & đồ họa rồi thoát (dùng kiểm thử bản build)",
    )
    args = parser.parse_args()

    resolved_model = resolve_model_path(args.model)
    if resolved_model:
        size_mb = os.path.getsize(resolved_model) / (1024 * 1024)
        print(f"[THE LAST MAGE] Model 21 diem anh: {resolved_model} ({size_mb:.2f} MB)")
    else:
        print(f"[THE LAST MAGE] Canh bao: Khong tim thay file model tai {args.model}")

    if os.path.isdir(UI_KIT_DIR):
        print(f"[THE LAST MAGE] Deep-Night UX/UI Pack: DA KICH HOAT ({DEEP_NIGHT_DIR})")
    else:
        print("[THE LAST MAGE] Deep-Night UX/UI Pack: Khong tim thay, dung do hoa du phong.")

    if args.smoke_test:
        log_path = os.path.join(tempfile.gettempdir(), "the_last_mage_smoke.log")
        try:
            import pygame
            from mediapipe.tasks import python as mp_python
            from mediapipe.tasks.python import vision

            assert resolved_model and os.path.isfile(resolved_model), f"Missing hand_landmarker.task ({resolved_model})"
            lm = vision.HandLandmarker.create_from_options(
                vision.HandLandmarkerOptions(
                    base_options=mp_python.BaseOptions(model_asset_path=resolved_model),
                    running_mode=vision.RunningMode.VIDEO,
                    num_hands=2,
                )
            )
            lm.close()
            game = LastMageGame(
                model_path=resolved_model,
                camera_index=args.camera,
                enable_camera=False,
                enable_audio=False,
            )
            assert game.uxui.available and len(game.uxui.char_anims) == 6, (
                f"Missing UX/UI sprites: avail={game.uxui.available}, anims={list(game.uxui.char_anims.keys())}"
            )
            game._render(game.tracker.get_state())
            pygame.quit()
            with open(log_path, "w", encoding="utf-8") as fh:
                fh.write(f"PASS\nmodel={resolved_model}\nanims={list(game.uxui.char_anims.keys())}\n")
            print("[SMOKE TEST PASSED]")
            return
        except Exception:
            import traceback
            with open(log_path, "w", encoding="utf-8") as fh:
                fh.write("FAIL\n" + traceback.format_exc())
            raise

    game = LastMageGame(
        model_path=resolved_model or args.model,
        camera_index=args.camera,
        enable_camera=True,
        enable_audio=not args.mute,
    )
    game.run()


if __name__ == "__main__":
    main()
