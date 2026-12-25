# -*- coding: utf-8 -*-
"""
test_v5_1_pixel_red.py - pixel_red 像素经典版皮肤专项验收测试
验证：
1. __version__ == "4.6.0"（不破坏主工程版本契约）
2. pixel_red.pixel_art is True 且 spine_red.pixel_art is False
3. pixel_red Tier-1 六动作齐全、帧尺寸 360x480、自定义 icon.png 存在、ground_line_y == 432
4. tools/validate_skin.py pixel_red 返回退出码 0
5. PetWindow 在 spine_red <-> pixel_red <-> sporty_red（若存在）间热切换与缓存清理正常
6. 缺失 Tier-2/3 动作时 _decide_behavior() 多分支优雅降级零崩溃
"""

import os
import subprocess
import sys
from pathlib import Path

from PIL import Image

pet_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(pet_root / "src"))

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication
from pet import __version__
from pet.skin import SkinManager
from pet.window import PetWindow

EXPECTED_ACTIONS = {
    "idle": 24,
    "walk": 16,
    "drag": 12,
    "fall": 12,
    "land": 10,
    "headpat": 18,
}


def test_version_preserved():
    assert __version__ == "4.6.0", f"Expected __version__ == '4.6.0', got {__version__!r}"


def test_pixel_red_manifest_and_assets():
    mgr = SkinManager(pet_root / "skins")
    pixel_skin = mgr.get_skin("pixel_red")
    spine_skin = mgr.get_skin("spine_red")

    assert pixel_skin is not None, "skins/pixel_red 未被 SkinManager 发现"
    assert spine_skin is not None, "skins/spine_red 未被 SkinManager 发现"

    assert pixel_skin.pixel_art is True
    assert spine_skin.pixel_art is False
    assert pixel_skin.source_type == "pixel_procedural"
    assert pixel_skin.theme == "classic_pixel"
    assert pixel_skin.native_facing == "right"
    assert pixel_skin.fps == 12
    assert pixel_skin.base_size == (360, 480)
    assert pixel_skin.anchor_y == 466
    assert pixel_skin.ground_line_y == 432

    icon_path = pixel_skin.get_icon_path()
    assert icon_path is not None and icon_path.exists()
    with Image.open(icon_path) as icon_im:
        assert icon_im.size == (64, 64)

    for act_name, expected_count in EXPECTED_ACTIONS.items():
        assert pixel_skin.has_action(act_name), f"pixel_red 缺少动作: {act_name}"
        action = pixel_skin.actions[act_name]
        assert len(action.frames) == expected_count, (
            f"动作 '{act_name}' 帧数不匹配: 期望 {expected_count}, 实际 {len(action.frames)}"
        )
        act_dir = pet_root / "skins" / "pixel_red" / "frames" / act_name
        pngs = sorted(act_dir.glob("frame_*.png"))
        assert len(pngs) == expected_count
        with Image.open(pngs[0]) as first_im, Image.open(pngs[-1]) as last_im:
            assert first_im.size == (360, 480)
            assert last_im.size == (360, 480)


def test_validate_skin_cli_pixel_red():
    res = subprocess.run(
        [sys.executable, str(pet_root / "tools" / "validate_skin.py"), "pixel_red"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"validate_skin failed for pixel_red:\n{res.stdout}\n{res.stderr}"


def test_hot_switch_and_cache_cleanup():
    app = QApplication.instance() or QApplication(sys.argv)
    mgr = SkinManager(pet_root / "skins")

    win = PetWindow(mgr, initial_skin_id="spine_red")
    assert win.current_skin.skin_id == "spine_red"
    _ = win.current_skin.actions["idle"].frames[0]
    assert len(win.current_skin.actions["idle"].frames._cache) >= 1

    # spine_red -> pixel_red
    win.set_skin("pixel_red")
    assert win.current_skin.skin_id == "pixel_red"
    assert len(mgr.get_skin("spine_red").actions["idle"].frames._cache) == 0

    _ = win.current_skin.actions["idle"].frames[0]
    assert len(mgr.get_skin("pixel_red").actions["idle"].frames._cache) >= 1

    # 可选：若存在 sporty_red 则继续验证 pixel_red -> sporty_red -> pixel_red
    if mgr.get_skin("sporty_red") is not None:
        win.set_skin("sporty_red")
        assert win.current_skin.skin_id == "sporty_red"
        assert len(mgr.get_skin("pixel_red").actions["idle"].frames._cache) == 0
        win.set_skin("pixel_red")
        assert win.current_skin.skin_id == "pixel_red"

    # pixel_red -> spine_red
    win.set_skin("spine_red")
    assert win.current_skin.skin_id == "spine_red"
    assert len(mgr.get_skin("pixel_red").actions["idle"].frames._cache) == 0
    app.processEvents()


def test_tier1_graceful_degradation():
    QApplication.instance() or QApplication(sys.argv)
    mgr = SkinManager(pet_root / "skins")
    win = PetWindow(mgr, initial_skin_id="pixel_red")
    win.locked_action = None

    for _ in range(50):
        win.state = "idle"
        win._decide_behavior()
        assert win.current_skin.has_action(win.state) or win.state == "idle"

    for missing_state in ("sit", "sleep", "cuddle_tail", "sharpen_knife", "alert_scout", "yawn_stretch", "doze_off"):
        win.state = missing_state
        win._decide_behavior()


if __name__ == "__main__":
    test_version_preserved()
    test_pixel_red_manifest_and_assets()
    test_validate_skin_cli_pixel_red()
    test_hot_switch_and_cache_cleanup()
    test_tier1_graceful_degradation()
    print("\nALL V5.1 PIXEL_RED TESTS PASSED!")
