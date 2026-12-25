# -*- coding: utf-8 -*-
"""
locomotion.py - 明日方舟「红 / Projekt Red」日常待机、循环步态与头像图标生成器

动作清单：
- generate_idle_frames(): 24 帧 @ 12 FPS（2.0s 天然闭环），柔和呼吸、16~18 帧自然眨眼、
  狼耳轻抖、4 节大狼尾正弦波浪摇摆，第 0 帧严格对齐默认站姿 PoseParams()。
- generate_walk_frames(): 16 帧 @ 12 FPS（1.33s 四拍闭环步态），四肢协同摆动、重心柔和起伏、
  风衣后摆微扬、尾巴惯性跟随摆动。
- generate_icon(): 64x64 RGBA 像素风小红帽头像（突出红兜帽、毛领、狼耳、琥珀瞳与战术面罩）。
"""

import math
from typing import List

from PIL import Image

from ..rig import PoseParams, render_pose, render_pose_upscaled

IDLE_FRAME_COUNT = 24
WALK_FRAME_COUNT = 16
ICON_SIZE = 64

# 眨眼帧索引（0-based，共 3 帧约 0.25s @ 12 FPS）
_IDLE_BLINK_FRAMES = frozenset((16, 17, 18))

# 待机狼耳轻抖脉冲表（单次俏皮轻抖，确保第 0 帧与末帧平滑归零）
_IDLE_EAR_TWITCH = {
    6: 0.7,
    7: 1.5,
    8: 0.9,
    9: 0.2,
}


def generate_idle_frames() -> List[Image.Image]:
    """
    生成 24 帧 @ 12 FPS 的红（Projekt Red）日常待机动画（360x480 RGBA）。

    设计要点：
    - 第 0 帧参数完全对齐默认 PoseParams()，便于 land 动作末帧无缝衔接。
    - 呼吸 breath_y 与尾巴 tail_phase 按 2*pi*(i/24) 天然闭环。
    - 第 16~18 帧执行自然眨眼（eye_mode="blink"）并伴随轻微耳尖下压。
    - 全帧保持 stand 站姿与 body_dy=0.0，确保接地底边稳定在 432px。
    """
    frames: List[Image.Image] = []
    for i in range(IDLE_FRAME_COUNT):
        t = i / IDLE_FRAME_COUNT
        angle = 2.0 * math.pi * t

        # 柔和呼吸微动：t=0 时为 0.0，全周期在 [-0.75, +0.75] 逻辑像素间平滑起伏
        breath_y = 0.75 * math.sin(angle)

        # 自然眨眼与狼耳轻抖
        is_blink = i in _IDLE_BLINK_FRAMES
        eye_mode = "blink" if is_blink else "normal"
        ear_offset = _IDLE_EAR_TWITCH.get(i, 0.0)
        if is_blink:
            ear_offset += 0.4

        # 风衣飘带随呼吸与微风轻拂，t=0 时归零
        coat_flare = 0.35 * math.sin(angle)

        params = PoseParams(
            breath_y=breath_y,
            body_dx=0.0,
            body_dy=0.0,
            eye_mode=eye_mode,
            blush=False,
            ear_offset=ear_offset,
            coat_flare=coat_flare,
            arm_pose="pocket",
            leg_phase=0.0,
            leg_mode="stand",
            tail_phase=angle,
            tail_droop=0.0,
            tail_lift=0.0,
        )
        frames.append(render_pose_upscaled(params))

    return frames


def generate_walk_frames() -> List[Image.Image]:
    """
    生成 16 帧 @ 12 FPS 的红（Projekt Red）四拍循环步态动画（360x480 RGBA）。

    设计要点：
    - 步态进度 t = i / 16 完整走过 [0, 1)，对应 leg_phase = 2*pi*t（弧度）。
    - 每迈出一步伴随双拍重心起伏（4*pi*t），接地脚稳贴地面，底边严格控制在 432 +/- 6px。
    - 风衣后摆与红飘带因行进气流自然外张（coat_flare），狼尾同频带滞后惯性摆动。
    """
    frames: List[Image.Image] = []
    for i in range(WALK_FRAME_COUNT):
        t = i / WALK_FRAME_COUNT
        phase = 2.0 * math.pi * t
        stride_mag = abs(math.sin(phase))

        # 双拍重心柔和起伏：passing（单腿支撑跨过，cos(2*phase)=-1）微抬，
        # contact（双脚落地承重，cos(2*phase)=+1）微沉；支撑脚在 rig 中严格锁死地面
        body_dy = 0.65 * math.cos(2.0 * phase)
        breath_y = 0.35 * math.cos(2.0 * phase - 0.45)

        # 行进中风衣下摆微扬、狼耳随步频轻颤、狼尾微抬并带惯性滞后摆动
        coat_flare = 1.2 + 0.7 * stride_mag
        ear_offset = 0.45 * math.cos(2.0 * phase)
        tail_phase = phase + 0.35

        params = PoseParams(
            breath_y=breath_y,
            body_dx=0.0,
            body_dy=body_dy,
            eye_mode="normal",
            blush=False,
            ear_offset=ear_offset,
            coat_flare=coat_flare,
            arm_pose="walk",
            leg_phase=phase,
            leg_mode="walk",
            tail_phase=tail_phase,
            tail_droop=0.0,
            tail_lift=0.6,
        )
        frames.append(render_pose_upscaled(params))

    return frames


def generate_icon() -> Image.Image:
    """
    生成 64x64 RGBA 像素风小红帽清晰头像图标。

    从默认站姿 60x80 逻辑帧裁切完整头部区域（含红兜帽、白色侧标、暖棕金毛领、
    右侧竖起大狼耳、淡琥珀金瞳与黑色战术呼吸面罩），居中置于正方形逻辑画布并
    留出四周安全透明边，再使用 Image.NEAREST 锐利放大至 64x64。
    """
    logical = render_pose(PoseParams())

    # 逻辑帧头部区域（x: 14..47 涵盖兜帽左缘到狼耳右尖；y: 20..49 涵盖狼耳尖到面罩下沿描边）
    head_crop = logical.crop((14, 20, 47, 49))

    # 居中放入 36x36 正方形透明画布，确保放大后四边零裁切且头部占比饱满清晰
    square_size = 36
    square = Image.new("RGBA", (square_size, square_size), (0, 0, 0, 0))
    paste_x = (square_size - head_crop.width) // 2
    paste_y = (square_size - head_crop.height) // 2
    square.paste(head_crop, (paste_x, paste_y), head_crop)

    return square.resize((ICON_SIZE, ICON_SIZE), Image.NEAREST)
