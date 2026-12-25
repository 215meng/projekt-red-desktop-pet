# -*- coding: utf-8 -*-
"""
tactical_extras.py - 明日方舟「红 / Projekt Red」Tier-3 战术与彩蛋像素动画生成器

包含 3 组动作（均为 12 FPS，导出 360x480 RGBA 最近邻放大帧，接地底边 432 ± 6px）：
- dizzy         : 14 帧 once，小退半步微晃防备、晕眩叉旋眼、头顶金星旋转、末帧渐稳
- sharpen_knife : 20 帧 loop，磨刀石往复打磨短匕首、中段绽放十字寒芒、专注微晃闭环
- alert_scout   : 18 帧 once，下伏警戒、红感叹号闪现、耳直竖、左右侦察后缓慢起身回稳
"""

import math
from typing import List

from PIL import Image

from ..rig import PoseParams, render_pose_upscaled


def _smoothstep(t: float) -> float:
    """将 [0, 1] 线性进度映射为平滑缓入缓出曲线。"""
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def generate_dizzy_frames() -> List[Image.Image]:
    """生成 14 帧 @ 12 FPS 的晕眩失神动画（once，末帧渐稳）。"""
    frame_count = 14
    frames: List[Image.Image] = []

    for i in range(frame_count):
        if i == frame_count - 1:
            # 末帧渐稳回正，与默认站姿无缝衔接
            frames.append(render_pose_upscaled(PoseParams()))
            continue

        t = i / (frame_count - 1)
        # 阻尼衰减因子：前中段晃动明显，后段快速收稳
        damp = max(0.0, 1.0 - _smoothstep(max(0.0, (t - 0.18) / 0.82)))
        step_back = math.sin(min(1.0, t / 0.45) * math.pi * 0.5) if t < 0.45 else 1.0
        recover = _smoothstep(max(0.0, (t - 0.45) / 0.55))
        back_amount = step_back * (1.0 - recover)

        # 小退半步（向左偏移）叠加阻尼左右微晃
        sway = math.sin(i * 1.15) * 1.15 * damp
        body_dx = -2.2 * back_amount + sway
        breath_y = 0.55 * back_amount + math.sin(i * 1.2) * 0.35 * damp
        crouch_amount = 0.28 * back_amount * (1.0 - 0.5 * recover)

        # 前中段头顶金星旋转，末段收起渐稳
        effect_phase = i * (2.6 * math.pi / frame_count)
        prop_effect = "dizzy_stars" if i <= 11 else "none"

        # 晕眩叉旋眼 -> 眨眼缓冲 -> 恢复正常
        if i <= 10:
            eye_mode = "dizzy"
        elif i == 11:
            eye_mode = "blink"
        else:
            eye_mode = "normal"

        # 手臂先张开维持平衡，后段收回垂落再插兜
        if i <= 5:
            arm_pose = "spread"
        elif i <= 10:
            arm_pose = "hang"
        else:
            arm_pose = "pocket"

        ear_offset = 2.0 * damp + math.sin(i * 1.3) * 0.45 * damp
        coat_flare = 0.9 * damp
        tail_droop = 1.6 * damp
        tail_phase = math.sin(i * 0.95) * 0.85 * damp
        head_tilt = 0.7 * damp + math.cos(i * 1.15) * 0.45 * damp

        params = PoseParams(
            breath_y=breath_y,
            body_dx=body_dx,
            body_dy=0.0,
            eye_mode=eye_mode,
            blush=False,
            ear_offset=ear_offset,
            coat_flare=coat_flare,
            arm_pose=arm_pose,
            leg_phase=0.0,
            leg_mode="crouch" if crouch_amount > 0.05 else "stand",
            crouch_amount=crouch_amount,
            tail_phase=tail_phase,
            tail_droop=tail_droop,
            tail_lift=0.0,
            head_tilt=head_tilt,
            prop_effect=prop_effect,
            effect_phase=effect_phase,
        )
        frames.append(render_pose_upscaled(params))

    return frames


def generate_sharpen_knife_frames() -> List[Image.Image]:
    """生成 20 帧 @ 12 FPS 的磨刀备战动画（loop，完整闭环）。"""
    frame_count = 20
    frames: List[Image.Image] = []

    for i in range(frame_count):
        theta = 2.0 * math.pi * i / frame_count
        # 磨刀石在 20 帧内完成 2 个完整往复打磨周期，首尾丝滑闭合
        effect_phase = theta * 2.0

        # 中段（第 7~12 帧）绽放锐利像素寒芒，其余帧保持干净磨刀动作
        prop_effect = "knife_glint" if 7 <= i <= 12 else "none"

        # 轻微专注俯首与随打磨节奏同步的柔和肩身微动
        breath_y = 0.35 + math.sin(theta * 2.0) * 0.25
        body_dx = math.sin(theta * 2.0 - 0.3) * 0.28
        head_tilt = 0.95 + math.sin(theta * 2.0) * 0.25

        # 狼耳专注微竖并随节奏轻颤
        ear_offset = -0.65 + math.sin(theta) * 0.25
        # 大狼尾随专注节奏低缓微晃（单周期闭环）
        tail_phase = theta
        tail_lift = 0.35 + abs(math.sin(theta)) * 0.35
        coat_flare = 0.15 + abs(math.sin(theta * 2.0)) * 0.2

        params = PoseParams(
            breath_y=breath_y,
            body_dx=body_dx,
            body_dy=0.0,
            eye_mode="sharp",
            blush=False,
            ear_offset=ear_offset,
            coat_flare=coat_flare,
            arm_pose="sharpen",
            leg_phase=0.0,
            leg_mode="stand",
            crouch_amount=0.0,
            tail_phase=tail_phase,
            tail_droop=0.0,
            tail_lift=tail_lift,
            head_tilt=head_tilt,
            prop_effect=prop_effect,
            effect_phase=effect_phase,
        )
        frames.append(render_pose_upscaled(params))

    return frames


def generate_alert_scout_frames() -> List[Image.Image]:
    """生成 18 帧 @ 12 FPS 的警戒侦察动画（once，下伏左右扫视后缓慢起身回稳）。"""
    # (crouch_amount, body_dx, breath_y, head_tilt, ear_offset, arm_pose, eye_mode, prop_effect, effect_phase, tail_phase, tail_lift, coat_flare)
    keyframes = [
        # 0: 察觉异动，微沉准备
        (0.22, 0.2, 0.15, -0.2, -1.6, "alert", "sharp", "none", 0.0, 0.2, 0.8, 0.4),
        # 1: 快速下伏警戒，红感叹号弹出
        (0.68, 0.6, 0.35, -0.35, -2.5, "alert", "sharp", "alert_mark", 0.3, 0.4, 1.4, 0.9),
        # 2: 低重心警戒峰值，红感叹号跃动
        (0.88, 0.9, 0.45, -0.45, -2.6, "alert", "sharp", "alert_mark", 0.9, 0.5, 1.6, 1.1),
        # 3: 向右警惕侦察，红感叹号持续
        (0.90, 1.5, 0.45, -0.35, -2.6, "alert", "sharp", "alert_mark", 1.5, 0.6, 1.6, 1.1),
        # 4: 向右侦察凝视
        (0.88, 1.9, 0.40, -0.25, -2.5, "alert", "sharp", "alert_mark", 2.1, 0.7, 1.5, 1.0),
        # 5: 右侧停留锁定，红感叹号末帧闪烁
        (0.85, 1.7, 0.35, -0.20, -2.4, "alert", "sharp", "alert_mark", 2.7, 0.8, 1.4, 0.9),
        # 6: 收回红感叹号，平滑扫向中央
        (0.84, 0.6, 0.35, 0.05, -2.4, "alert", "sharp", "none", 0.0, 0.9, 1.3, 0.8),
        # 7: 扫向左侧警惕侦察
        (0.86, -0.9, 0.40, 0.25, -2.5, "alert", "sharp", "none", 0.0, 1.0, 1.3, 0.8),
        # 8: 左侧侦察凝视
        (0.88, -1.8, 0.40, 0.35, -2.5, "alert", "sharp", "none", 0.0, 1.1, 1.4, 0.9),
        # 9: 左侧停留确认安全
        (0.84, -1.5, 0.35, 0.25, -2.3, "alert", "sharp", "none", 0.0, 1.2, 1.2, 0.7),
        # 10: 转回正前方再次复核
        (0.76, -0.4, 0.30, 0.05, -2.0, "alert", "sharp", "none", 0.0, 1.0, 1.0, 0.6),
        # 11: 确认无异常，微向右前舒气
        (0.64, 0.3, 0.22, -0.05, -1.6, "alert", "sharp", "none", 0.0, 0.8, 0.8, 0.45),
        # 12: 缓慢起身，保持半警戒姿态
        (0.48, 0.2, 0.15, 0.0, -1.2, "alert", "sharp", "none", 0.0, 0.6, 0.6, 0.35),
        # 13: 继续起身，准备收手
        (0.32, 0.1, 0.08, 0.0, -0.8, "pocket", "sharp", "none", 0.0, 0.4, 0.4, 0.22),
        # 14: 接近站直，眼神微柔
        (0.18, 0.0, 0.02, 0.0, -0.45, "pocket", "normal", "none", 0.0, 0.25, 0.2, 0.12),
        # 15: 轻缓收稳
        (0.08, 0.0, -0.04, 0.0, -0.2, "pocket", "normal", "none", 0.0, 0.12, 0.08, 0.05),
        # 16: 近乎归位
        (0.02, 0.0, -0.02, 0.0, -0.05, "pocket", "normal", "none", 0.0, 0.04, 0.02, 0.0),
    ]

    frames: List[Image.Image] = []
    for (
        crouch_amount,
        body_dx,
        breath_y,
        head_tilt,
        ear_offset,
        arm_pose,
        eye_mode,
        prop_effect,
        effect_phase,
        tail_phase,
        tail_lift,
        coat_flare,
    ) in keyframes:
        params = PoseParams(
            breath_y=breath_y,
            body_dx=body_dx,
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
            tail_droop=0.0,
            tail_lift=tail_lift,
            head_tilt=head_tilt,
            prop_effect=prop_effect,
            effect_phase=effect_phase,
        )
        frames.append(render_pose_upscaled(params))

    # 末帧（第 17 帧）严格对齐默认站姿 PoseParams()，确保无缝衔接 idle
    frames.append(render_pose_upscaled(PoseParams()))
    return frames
