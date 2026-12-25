# -*- coding: utf-8 -*-
"""
interactions.py - 明日方舟「红 / Projekt Red」交互与物理像素动画生成器

包含 4 组动作（均为 12 FPS，导出 360x480 RGBA 最近邻放大帧）：
- drag    : 12 帧，后颈提溜悬空（底边约 390px），耳垂尾垂、双腿半空轻蹬
- fall    : 12 帧，半空自由落体（底边约 390px），风衣与尾巴受风上扬、双臂张开
- land    : 10 帧，屈膝缓冲落地并平滑恢复至 PoseParams() 默认站姿（末帧底边 = 432px）
- headpat : 18 帧，月牙笑眼、双颊红晕、轻柔迎合、狼耳轻抖、大狼尾高频摇摆
"""

import math
from typing import List

from PIL import Image

from ..rig import PoseParams, render_pose_upscaled


def _smoothstep(t: float) -> float:
    """将 [0, 1] 线性进度映射为平滑缓入缓出曲线。"""
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def generate_drag_frames() -> List[Image.Image]:
    """生成 12 帧 @ 12 FPS 的提溜悬空动画（循环）。"""
    frame_count = 12
    frames: List[Image.Image] = []

    for i in range(frame_count):
        theta = 2.0 * math.pi * i / frame_count
        leg_s = math.sin(theta * 2.0)

        # dangle 模式下靴底会额外 +1.0 ± 0.8，因此 body_dy 取 -8.2 左右使底边稳在 ~390px
        body_dy = -8.2 + math.sin(theta) * 0.45
        body_dx = math.sin(theta) * 0.8
        breath_y = 0.35 + math.sin(theta) * 0.25

        # 狼耳受重力微垂，随轻晃产生细微弹性
        ear_offset = 2.1 + math.sin(theta - 0.5) * 0.4
        # 尾巴自然垂摆
        tail_droop = 2.6 + math.cos(theta) * 0.35
        tail_phase = math.sin(theta) * 0.65
        coat_flare = -0.35 + math.sin(theta) * 0.25

        # 偶有微微睁大的无辜眼神，保持自然循环
        eye_mode = "wide" if i in (4, 5, 6) else "normal"

        params = PoseParams(
            breath_y=breath_y,
            body_dx=body_dx,
            body_dy=body_dy,
            eye_mode=eye_mode,
            blush=False,
            ear_offset=ear_offset,
            coat_flare=coat_flare,
            arm_pose="hang",
            leg_phase=theta + 0.35 * leg_s,
            leg_mode="dangle",
            tail_phase=tail_phase,
            tail_droop=tail_droop,
            tail_lift=0.0,
        )
        frames.append(render_pose_upscaled(params))

    return frames


def generate_fall_frames() -> List[Image.Image]:
    """生成 12 帧 @ 12 FPS 的半空自由落体动画（循环）。"""
    frame_count = 12
    frames: List[Image.Image] = []

    for i in range(frame_count):
        theta = 2.0 * math.pi * i / frame_count

        # 悬空高度约 390px，伴随气流轻颤
        body_dy = -8.3 + math.sin(theta * 2.0) * 0.4
        body_dx = math.cos(theta) * 0.55
        breath_y = -0.4 + math.sin(theta * 2.0) * 0.2

        # 气流自下而上：狼耳略向后上吹拂（负值上扬）、风衣飘带与大狼尾明显上扬
        ear_offset = -1.1 + math.sin(theta * 2.0 + 0.4) * 0.45
        coat_flare = 3.2 + math.sin(theta * 2.0) * 0.65
        tail_lift = 3.2 + math.sin(theta * 2.0 - 0.6) * 0.6
        tail_phase = theta * 2.0

        params = PoseParams(
            breath_y=breath_y,
            body_dx=body_dx,
            body_dy=body_dy,
            eye_mode="wide",
            blush=False,
            ear_offset=ear_offset,
            coat_flare=coat_flare,
            arm_pose="spread",
            leg_phase=theta,
            leg_mode="dangle",
            tail_phase=tail_phase,
            tail_droop=0.0,
            tail_lift=tail_lift,
        )
        frames.append(render_pose_upscaled(params))

    return frames


def generate_land_frames() -> List[Image.Image]:
    """生成 10 帧 @ 12 FPS 的零穿地连续屈膝缓冲落地动画，末帧严格对齐 PoseParams()。"""
    # (crouch_amount, breath_y, arm_pose, eye_mode, ear_offset, coat_flare, tail_lift, tail_droop, tail_phase)
    keyframes = [
        # 0: 刚触地瞬间，风衣与尾巴仍带下落余势上扬
        (0.20, 0.10, "spread", "wide", -0.4, 2.6, 2.0, 0.0, 0.5),
        # 1: 受力快速下压缓冲
        (0.75, 0.45, "spread", "blink", 1.5, 2.8, 1.0, 0.0, 1.1),
        # 2: 压缩缓冲最低点（靴底严格锁死 432px，零穿地）
        (1.00, 0.75, "hang", "blink", 2.2, 2.1, 0.2, 0.3, 1.6),
        # 3: 开始弹性回弹
        (0.82, 0.55, "hang", "normal", 1.7, 1.4, 0.0, 0.6, 1.3),
        # 4: 弹性回弹中段
        (0.60, 0.35, "hang", "normal", 1.1, 0.9, 0.0, 0.5, 0.9),
        # 5: 顺滑起身，收手入袋
        (0.35, 0.15, "pocket", "normal", 0.65, 0.5, 0.0, 0.3, 0.5),
        # 6: 轻屈膝回稳
        (0.15, 0.00, "pocket", "normal", 0.3, 0.22, 0.0, 0.15, 0.22),
        # 7: 轻微弹性过冲舒展
        (0.05, -0.15, "pocket", "normal", 0.1, 0.08, 0.0, 0.05, 0.08),
        # 8: 近乎静止归位
        (0.00, -0.05, "pocket", "normal", 0.02, 0.0, 0.0, 0.0, 0.0),
    ]

    frames: List[Image.Image] = []
    for (
        crouch_amount,
        breath_y,
        arm_pose,
        eye_mode,
        ear_offset,
        coat_flare,
        tail_lift,
        tail_droop,
        tail_phase,
    ) in keyframes:
        params = PoseParams(
            breath_y=breath_y,
            body_dx=0.0,
            body_dy=0.0,
            eye_mode=eye_mode,
            blush=False,
            ear_offset=ear_offset,
            coat_flare=coat_flare,
            arm_pose=arm_pose,
            leg_phase=0.0,
            leg_mode="crouch" if crouch_amount > 0.0 else "stand",
            crouch_amount=crouch_amount,
            tail_phase=tail_phase,
            tail_droop=tail_droop,
            tail_lift=tail_lift,
        )
        frames.append(render_pose_upscaled(params))

    # 末帧（第 9 帧）严格使用默认站姿 PoseParams()，确保物理底边 = 432px 且无缝衔接 idle
    frames.append(render_pose_upscaled(PoseParams()))
    return frames


def generate_headpat_frames() -> List[Image.Image]:
    """生成 18 帧 @ 12 FPS 的摸头互动动画（柔和迎合下压再微仰 + 扑扇狼耳 + 高频行波摇尾）。"""
    frame_count = 18
    frames: List[Image.Image] = []

    for i in range(frame_count):
        t = i / frame_count
        theta = 2.0 * math.pi * t

        # 受手掌轻抚柔力：先柔和下压迎合（前段 breath_y > 0），再惬意微仰（中后段轻柔上扬），
        # 叠加细腻惬意小起伏，末段柔和回归
        press_curve = math.sin(theta) * 0.95 - math.sin(theta * 2.0) * 0.35
        nuzzle = 0.25 * math.sin(theta * 3.0)
        breath_y = 0.35 + press_curve + nuzzle

        # 脚底稳稳接地（全帧严格 432px）
        body_dy = 0.0
        body_dx = math.sin(theta * 2.0) * 0.35

        # 狼耳开心扑扇（柔和压低并伴随欢快扑扇律动）
        ear_offset = 0.85 + math.sin(theta * 5.0) * 1.05

        # 4 节大狼尾高频行波开心摇摆（3 个完整来回周期）
        tail_phase = theta * 3.0
        tail_lift = 0.8 + abs(math.sin(theta * 3.0)) * 0.75
        coat_flare = 0.2 + abs(math.sin(theta * 2.0)) * 0.35

        params = PoseParams(
            breath_y=breath_y,
            body_dx=body_dx,
            body_dy=body_dy,
            eye_mode="happy",
            blush=True,
            ear_offset=ear_offset,
            coat_flare=coat_flare,
            arm_pose="pocket",
            leg_phase=0.0,
            leg_mode="stand",
            crouch_amount=0.0,
            tail_phase=tail_phase,
            tail_droop=0.0,
            tail_lift=tail_lift,
        )
        frames.append(render_pose_upscaled(params))

    return frames
