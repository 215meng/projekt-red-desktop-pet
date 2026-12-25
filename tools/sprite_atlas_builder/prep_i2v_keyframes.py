# -*- coding: utf-8 -*-
"""
prep_i2v_keyframes.py - 5.X I2V 首尾帧纯绿幕标准垫图封装工具

读取用户定稿的透明高清原画：
  - raw_assets/sporty_red/v2_street/lookdev_final.png
  - raw_assets/sporty_red/v2_street/expr_headpat.png
输出：
  - raw_assets/sporty_red/i2v_inputs/keyframe_normal_green.png (768x1024 纯亮绿幕 #00FF00)
  - raw_assets/sporty_red/i2v_inputs/keyframe_headpat_green.png (768x1024 纯亮绿幕 #00FF00，与 normal 100% 像素对齐)
  - raw_assets/sporty_red/i2v_inputs/manus_i2v_guide.md (Manus 视频生成操作指南与 5 动作 Prompt)
  - raw_assets/sporty_red/videos/ (视频存放目录)
"""

import sys
from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
RAW_LOOKDEV_DIR = PROJECT_ROOT / "raw_assets" / "sporty_red" / "v2_street"
I2V_OUT_DIR = PROJECT_ROOT / "raw_assets" / "sporty_red" / "i2v_inputs"
VIDEOS_DIR = PROJECT_ROOT / "raw_assets" / "sporty_red" / "videos"

CANVAS_W = 768
CANVAS_H = 1024
TARGET_HEIGHT = 696
GROUND_Y = 864
GREEN_BG = (0, 255, 0)


def _clean_rgba(path: Path) -> Image.Image:
    with Image.open(path) as im:
        arr = np.array(im.convert("RGBA"), dtype=np.uint8)
    arr[arr[:, :, 3] < 12, 3] = 0
    return Image.fromarray(arr, mode="RGBA")


def _compose_on_green(
    fg_rgba: Image.Image,
    crop_box: Tuple[int, int, int, int],
    scale: float,
    paste_x: int,
    paste_y: int,
) -> Image.Image:
    cropped = fg_rgba.crop(crop_box)
    nw = max(1, int(round(cropped.width * scale)))
    nh = max(1, int(round(cropped.height * scale)))
    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)

    # 先合成到纯亮绿底（避免半透明抗锯齿边缘直接暴露在绿幕上产生暗灰边时，先用正常 alpha 合成）
    bg = Image.new("RGB", (CANVAS_W, CANVAS_H), GREEN_BG)
    bg.paste(resized, (paste_x, paste_y), resized)
    return bg


def _write_manus_guide(out_path: Path) -> None:
    guide = """# Manus I2V 视频生成操作手册（`sporty_red` · 空洞骑士图集管线）

> **核心原则**：视频只是替代手绘帧的中间生产工具，生成后由本地 `build_video_atlas_skin.py` 自动抽帧、绿幕去溢抠图并对齐打包为空洞骑士同款逐帧 PNG 图集。

---

## Stage 2（当前唯一先做这一步！）：生成待机动作 `idle.mp4`

1. 在 Manus 中上传 **`keyframe_normal_green.png`**，将其**同时指定为首帧（Start Frame）和尾帧（End Frame）**（若所用视频模型仅支持单图首帧，请在结尾加上 `seamlessly loops back to the exact starting pose`）。
2. 发送下方 Prompt：

```markdown
Generate a smooth 2D anime game idle animation loop (2 to 3 seconds, 24 FPS, 3:4 portrait) using the attached image (`keyframe_normal_green.png`) as BOTH the start frame and the end frame for a seamless loop.

- **CRITICAL LOCKS**:
  1. **Static Camera**: 100% locked stationary front camera, zero zoom, zero pan, zero camera shake.
  2. **Pure Chroma-Key Green Background**: Keep the background 100% flat uniform solid bright green (`#00FF00`) throughout every frame — ZERO floor shadow, ZERO drop shadow, ZERO vignette, ZERO lighting change on background.
  3. **Character Consistency**: Preserve the EXACT 2D anime cel-shaded style, crisp outlines, silver-grey wolf-cut hair, wolf ears, pale amber-gold eyes, cream-white cropped hoodie with `LS` chest logo, neck headphones, black shorts, striped socks, chunky sneakers, and fluffy wolf tail.
- **Gentle Natural Idle Motion**:
  - Subtle, rhythmic breathing rise and fall in chest/shoulders and relaxed arms.
  - One soft, natural eye blink midway through the clip, then open back smoothly.
  - Gentle sway of the fluffy silver-grey wolf tail behind her and a tiny subtle ear twitch.
  - Both sneakers remain firmly planted in the exact same position on the ground line.
```

3. 下载生成的视频，保存为：`raw_assets/sporty_red/videos/idle.mp4`
4. 完成后通知我，我会立刻执行抽帧抠图、生成 `idle.gif` 与 `atlas_idle.png` 并让你在桌面实机试跑验收！

---

## Stage 3（待 Stage 2 `idle` 实机验收满意后再生成以下 4 段）

### 1. `walk.mp4`（欢快漫步，首尾锁 `keyframe_normal_green.png`）
```markdown
Generate a smooth 2D anime game walk cycle loop (2 seconds, 24 FPS, 3:4 portrait) starting and ending on `keyframe_normal_green.png`.
- Locked stationary side/3-4 camera (walking in place on a treadmill), 100% flat solid `#00FF00` chroma-key green background, ZERO shadows.
- Energetic cheerful walk in place facing right: alternating left and right legs stepping naturally, arms swinging gently in opposition, hair strands, hood, headphones, and fluffy wolf tail bouncing lightly with each step.
```

### 2. `drag.mp4`（提溜悬空扑腾，首尾锁 `keyframe_normal_green.png`）
```markdown
Generate a 2D anime game "lifted / dangling in mid-air" loop (2 seconds, 24 FPS, 3:4 portrait) based on `keyframe_normal_green.png`.
- Locked stationary camera, 100% flat solid `#00FF00` chroma-key green background, ZERO shadows.
- She is gently lifted upward by the back of her hoodie collar (no external hand shown), feet dangling off the ground doing cute light alternating kicks, arms drooping slightly, wolf ears drooping softly, tail swaying side to side, cute flustered expression.
```

### 3. `fall.mp4`（半空飘落，首尾锁 `keyframe_normal_green.png`）
```markdown
Generate a 2D anime game mid-air falling loop (2 seconds, 24 FPS, 3:4 portrait) based on `keyframe_normal_green.png`.
- Locked stationary camera, 100% flat solid `#00FF00` chroma-key green background, ZERO shadows.
- Floating/falling gracefully in mid-air with arms stretched outward for balance, knees slightly bent, silver-grey hair, hoodie hem, drawstrings, and fluffy wolf tail fluttering upward from wind updraft.
```

### 4. `headpat.mp4`（摸头幸福笑眼反应，双关键帧：`keyframe_normal_green.png` -> `keyframe_headpat_green.png` -> 回到 `keyframe_normal_green.png`）
```markdown
Generate a smooth 2D anime game headpat reaction clip (2 seconds, 24 FPS, 3:4 portrait) transitioning smoothly from `keyframe_normal_green.png` to `keyframe_headpat_green.png` (and gently back if looping).
- Locked stationary camera, 100% flat solid `#00FF00` chroma-key green background, ZERO shadows, NO external hand drawn.
- Her open amber-gold eyes close smoothly into the happy crescent smile with rosy blushing cheeks from `keyframe_headpat_green.png`, tilting her head slightly upward happily while her wolf ears perk/wiggle softly and her fluffy wolf tail wags cheerfully. Feet stay planted in place.
```
"""
    out_path.write_text(guide, encoding="utf-8")


def main() -> int:
    normal_path = RAW_LOOKDEV_DIR / "lookdev_final.png"
    headpat_path = RAW_LOOKDEV_DIR / "expr_headpat.png"
    for p in (normal_path, headpat_path):
        if not p.exists():
            print(f"[ERROR] 缺少定稿原画: {p}")
            return 1

    normal_im = _clean_rgba(normal_path)
    headpat_im = _clean_rgba(headpat_path)

    bbox = normal_im.getbbox()
    if bbox is None:
        print("[ERROR] lookdev_final.png 为空图像")
        return 1

    l, t, r, b = bbox
    scale = TARGET_HEIGHT / float(b - t)
    nw = int(round((r - l) * scale))
    paste_x = (CANVAS_W - nw) // 2
    paste_y = GROUND_Y - TARGET_HEIGHT

    I2V_OUT_DIR.mkdir(parents=True, exist_ok=True)
    VIDEOS_DIR.mkdir(parents=True, exist_ok=True)

    g_normal = _compose_on_green(normal_im, bbox, scale, paste_x, paste_y)
    g_headpat = _compose_on_green(headpat_im, bbox, scale, paste_x, paste_y)

    out_normal = I2V_OUT_DIR / "keyframe_normal_green.png"
    out_headpat = I2V_OUT_DIR / "keyframe_headpat_green.png"
    out_guide = I2V_OUT_DIR / "manus_i2v_guide.md"

    g_normal.save(out_normal)
    g_headpat.save(out_headpat)
    _write_manus_guide(out_guide)

    print(f"[OK] Normal green keyframe : {out_normal}")
    print(f"[OK] Headpat green keyframe: {out_headpat}")
    print(f"[OK] Manus I2V guide       : {out_guide}")
    print(f"[OK] Videos drop folder    : {VIDEOS_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
