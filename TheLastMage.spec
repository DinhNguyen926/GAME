# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for THE LAST MAGE (standalone one-file Windows .exe)."""

import os
import sys
import tempfile

# Ensure collect_all("mediapipe") collects all submodules cleanly without touching TensorFlow/Keras
os.environ["KERAS_HOME"] = os.path.join(tempfile.gettempdir(), "last_mage_keras")
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
sys.modules.setdefault("tensorflow", None)

from PyInstaller.utils.hooks import collect_all

ROOT = os.path.abspath(".")
DN_BASE = os.path.join(ROOT, "Deep-Night-character-uxui", "output", "deep-night")

# Bundle ONLY the exact Deep-Night UX/UI & animated boss sprites used by the game
USED_UXUI_FILES = [
    "ui_kit/assets/panels/manasoul_panel_obsidian.png",
    "ui_kit/assets/panels/manasoul_panel_violet.png",
    "ui_kit/assets/panels/dragon_panel_b_ornate.png",
    "ui_kit/assets/panels/dragon_panel_a_arcane.png",
    "ui_kit/assets/panels/dragon_panel_c_ice.png",
    "ui_kit/assets/panels/dragon_panel_d_gold.png",
    "ui_kit/assets/panels/dragon_panel_e_crimson.png",
    "ui_kit/assets/buttons/dragon_btn_a_sheet.png",
    "ui_kit/assets/buttons/manasoul_header_a.png",
    "ui_kit/assets/bars/dragon_bar_boss_frame.png",
    "ui_kit/assets/bars/dragon_bar_boss_fill.png",
    "ui_kit/assets/bars/dragon_bar_gold_frame.png",
    "ui_kit/assets/bars/dragon_bar_gold_fill_hp.png",
    "ui_kit/assets/bars/dragon_bar_arcane_frame.png",
    "ui_kit/assets/bars/dragon_bar_arcane_fill.png",
    "ui_kit/assets/icons/skill_vortex.png",
    "ui_kit/assets/icons/skill_meteor.png",
    "ui_kit/assets/icons/skill_frost.png",
    "ui_kit/assets/icons/skill_lightning.png",
    "ui_kit/assets/icons/skill_barrier.png",
    "ui_kit/assets/icons/kyrise_potion_01a.png",
    "ui_kit/assets/icons/kyrise_potion_01b.png",
    "ui_kit/assets/icons/manasoul_cursor_target.png",
    "ui_kit/assets/slots/rarity_rare.png",
    "ui_kit/assets/slots/rarity_legendary.png",
    "ui_kit/assets/slots/rarity_uncommon.png",
    "ui_kit/assets/slots/rarity_epic.png",
    "ui_kit/assets/slots/rarity_mythic.png",
    "ui_kit/assets/slots/rarity_common.png",
    "ui_kit/assets/slots/manasoul_portrait_frame.png",
    "ashen_knight/animations/idle.png",
    "ashen_knight/animations/walk.png",
    "ashen_knight/animations/slash.png",
    "monsters_group2/assets/pixel_bosses/shadow_pyromancer/wizard.png",
    "monsters_group2/assets/pixel_bosses/fallen_angel/idle.png",
    "monsters_group2/assets/pixel_bosses/fallen_angel/attack.png",
    "monsters_group2/assets/pixel_bosses/hell_beast/idle.png",
    "monsters_group2/assets/pixel_bosses/hell_beast/attack.png",
    "monsters_group2/assets/pixel_bosses/frost_golem/walk.png",
    "monsters_group2/assets/pixel_bosses/frost_golem/attack.png",
    "monsters_group2/assets/pixel_bosses/demon_overlord/idle.png",
    "monsters_group2/assets/pixel_bosses/demon_overlord/attack.png",
    "monsters_group2/assets/pixel_bosses/fire_skull/idle.png",
    "monsters_group2/assets/imp2/red/walk__sword.png",
    "monsters_group2/assets/imp2/green/walk__pitchfork.png",
    "monsters_group2/assets/imp2/blue/walk__pitchfork.png",
]

datas = [
    (os.path.join(ROOT, "hand_landmarker.task"), "."),
]
for rel in USED_UXUI_FILES:
    src = os.path.join(DN_BASE, *rel.split("/"))
    if os.path.isfile(src):
        dst_dir = os.path.join("Deep-Night-character-uxui", "output", "deep-night", os.path.dirname(rel))
        datas.append((src, dst_dir))

mp_datas, mp_binaries, mp_hidden = collect_all("mediapipe")
datas += mp_datas
binaries = list(mp_binaries)
hiddenimports = list(mp_hidden) + [
    "cv2",
    "pygame",
    "numpy",
    "mediapipe.tasks.python.vision.hand_landmarker",
]

a = Analysis(
    ["main.py"],
    pathex=[ROOT],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tensorflow",
        "keras",
        "tensorboard",
        "torch",
        "torchvision",
        "scipy",
        "pandas",
        "IPython",
        "jupyter",
        "pytest",
        "tkinter",
        "PyQt5",
        "PyQt6",
        "PySide6",
        "wx",
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="TheLastMage",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=True,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
