# -*- coding: utf-8 -*-
"""
companion.py - 明日方舟「红 / Projekt Red」Tier-2 陪伴与姿态过渡像素动画生成器

包含 4 组动作（均为 12 FPS，导出 360x480 RGBA 最近邻放大帧）：
- sit         : 24 帧循环，稳坐地面、柔和呼吸、第 15~17 帧自然眨眼、大狼尾贴地行波轻晃
- sleep       : 24 帧循环，贴地蜷睡、柔和呼吸起伏、睡眠气泡周期缩放
- trans_sit   : 12 帧过渡，由 PoseParams() 基准站立缓入缓出坐下，末帧精准对齐 sit[0]
- trans_sleep : 12 帧过渡，由 sit[0] 平滑俯身蜷卧至贴地睡姿，末帧精准对齐 sleep[0]
"""

import math
from typing import List

from PIL import Image

from ..rig import PoseParams, render_pose_upscaled

SIT_FRAME_COUNT = 24
SLEEP_FRAME_COUNT = 24
TRANS_SIT_FRAME_COUNT = 12
TRANS_SLEEP_FRAME_COUNT = 12

# 坐姿自然眨眼帧索引（0-based，共 3 帧约 0.25s @ 12 FPS）
_SIT_BLINK_FRAMES = frozenset((15, 16, 17))

# 坐姿偶发狼耳轻颤脉冲表（第 0 帧与末帧归零，保证循环平滑）
_SIT_EAR_TWITCH = {
    5: 0.45,
    6: 0.95,
    7: 0.50,
}


def _smoothstep(t: float) -> float:
    """将 [0, 1] 线性进度映射为平滑缓入缓出曲线。"""
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _sit_base_params() -> PoseParams:
    """返回 sit[0] 基准坐姿参数（breath_y=0, tail_phase=0），供过渡动画精准对齐。"""
    return PoseParams(
        breath_y=0.0,
        body_dx=0.0,
        body_dy=0.0,
        eye_mode="normal",
        blush=False,
        ear_offset=0.0,
        coat_flare=0.0,
        arm_pose="pocket",
        leg_phase=0.0,
        leg_mode="stand",
        crouch_amount=0.0,
        tail_phase=0.0,
        tail_droop=0.0,
        tail_lift=0.0,
        posture="sit",
        sit_amount=1.0,
        sleep_amount=0.0,
        tail_front=False,
        head_tilt=0.0,
        prop_effect="none",
        effect_phase=0.0,
    )


def _sleep_base_params() -> PoseParams:
    """返回 sleep[0] 基准睡姿参数，供 trans_sleep 末帧精准对齐。"""
    return PoseParams(
        breath_y=0.0,
        body_dx=0.0,
        body_dy=0.0,
        eye_mode="sleep",
        blush=False,
        ear_offset=0.0,
        coat_flare=0.0,
        arm_pose="pocket",
        leg_phase=0.0,
        leg_mode="stand",
        crouch_amount=0.0,
        tail_phase=0.0,
        tail_droop=0.0,
        tail_lift=0.0,
        posture="sleep",
        sit_amount=1.0,
        sleep_amount=1.0,
        tail_front=False,
        head_tilt=0.0,
        prop_effect="sleep_bubble",
        effect_phase=0.0,
    )


def generate_sit_frames() -> List[Image.Image]:
    """
    生成 24 帧 @ 12 FPS 的红（Projekt Red）陪伴坐姿循环动画（360x480 RGBA）。

    设计要点：
    - 第 0 帧严格使用基准坐姿（breath_y=0.0, tail_phase=0.0）。
    - 全帧保持 posture="sit"、sit_amount=1.0、body_dy=0.0，底边严格锁死 432px。
    - 第 15~17 帧自然眨眼，大狼尾沿 2*pi*(i/24) 贴地行波轻晃。
    """
    frames: List[Image.Image] = []
    for i in range(SIT_FRAME_COUNT):
        if i == 0:
            frames.append(render_pose_upscaled(_sit_base_params()))
            continue

        t = i / SIT_FRAME_COUNT
        angle = 2.0 * math.pi * t

        # 柔和呼吸微动（i=0 时归零）
        breath_y = 0.65 * math.sin(angle)

        # 第 15~17 帧自然眨眼 + 轻微耳尖压低
        is_blink = i in _SIT_BLINK_FRAMES
        eye_mode = "blink" if is_blink else "normal"
        ear_offset = _SIT_EAR_TWITCH.get(i, 0.0)
        if is_blink:
            ear_offset += 0.35

        # 风衣下摆随呼吸轻柔微动
        coat_flare = 0.25 * math.sin(angle)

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
            crouch_amount=0.0,
            tail_phase=angle,
            tail_droop=0.0,
            tail_lift=0.0,
            posture="sit",
            sit_amount=1.0,
            sleep_amount=0.0,
            tail_front=False,
            head_tilt=0.0,
            prop_effect="none",
            effect_phase=0.0,
        )
        frames.append(render_pose_upscaled(params))

    return frames


def generate_sleep_frames() -> List[Image.Image]:
    """
    生成 24 帧 @ 12 FPS 的红（Projekt Red）贴地蜷睡循环动画（360x480 RGBA）。

    设计要点：
    - 第 0 帧为基准睡姿，全帧保持 posture="sleep"、sleep_amount=1.0、eye_mode="sleep"、
      prop_effect="sleep_bubble" 与 body_dy=0.0，底边严格锁死 432px。
    - 呼吸起伏、身前大狼尾轻晃与嘴角睡眠气泡随 2*pi*(i/24) 同频平滑闭环。
    """
    frames: List[Image.Image] = []
    for i in range(SLEEP_FRAME_COUNT):
        if i == 0:
            frames.append(render_pose_upscaled(_sleep_base_params()))
            continue

        t = i / SLEEP_FRAME_COUNT
        angle = 2.0 * math.pi * t

        # 贴地蜷睡柔和呼吸起伏（rig 内部对睡姿呼吸乘以 0.6，此处给足柔和可读幅度）
        breath_y = 0.95 * math.sin(angle)
        head_tilt = 0.35 * math.sin(angle)

        params = PoseParams(
            breath_y=breath_y,
            body_dx=0.0,
            body_dy=0.0,
            eye_mode="sleep",
            blush=False,
            ear_offset=0.0,
            coat_flare=0.0,
            arm_pose="pocket",
            leg_phase=0.0,
            leg_mode="stand",
            crouch_amount=0.0,
            tail_phase=angle,
            tail_droop=0.0,
            tail_lift=0.0,
            posture="sleep",
            sit_amount=1.0,
            sleep_amount=1.0,
            tail_front=False,
            head_tilt=head_tilt,
            prop_effect="sleep_bubble",
            effect_phase=angle,
        )
        frames.append(render_pose_upscaled(params))

    return frames


def generate_trans_sit_frames() -> List[Image.Image]:
    """
    生成 12 帧 @ 12 FPS 的站立 -> 坐姿平滑过渡动画（360x480 RGBA）。

    设计要点：
    - 第 0 帧严格对齐 PoseParams() 默认站立。
    - 中间帧通过 smoothstep 驱动 sit_amount 从 0.0 平滑过渡至 1.0，配合风衣铺展、
      微幅呼吸惯性与狼尾轻摆落位。
    - 末帧精准对齐 sit[0]，全帧底边严格 432px。
    """
    frames: List[Image.Image] = []
    last_idx = TRANS_SIT_FRAME_COUNT - 1

    for i in range(TRANS_SIT_FRAME_COUNT):
        if i == 0:
            frames.append(render_pose_upscaled(PoseParams()))
            continue
        if i == last_idx:
            frames.append(render_pose_upscaled(_sit_base_params()))
            continue

        u = i / last_idx
        sit_amount = _smoothstep(u)
        bell = math.sin(math.pi * u)

        params = PoseParams(
            breath_y=0.35 * bell,
            body_dx=0.0,
            body_dy=0.0,
            eye_mode="normal",
            blush=False,
            ear_offset=0.65 * bell,
            coat_flare=0.90 * bell,
            arm_pose="pocket",
            leg_phase=0.0,
            leg_mode="stand",
            crouch_amount=0.0,
            tail_phase=0.55 * bell,
            tail_droop=0.0,
            tail_lift=0.0,
            posture="stand",
            sit_amount=sit_amount,
            sleep_amount=0.0,
            tail_front=False,
            head_tilt=0.0,
            prop_effect="none",
            effect_phase=0.0,
        )
        frames.append(render_pose_upscaled(params))

    return frames


def generate_trans_sleep_frames() -> List[Image.Image]:
    """
    生成 12 帧 @ 12 FPS 的坐姿 -> 蜷睡平滑过渡动画（360x480 RGBA）。

    设计要点：
    - 第 0 帧严格对齐 sit[0] 基准坐姿。
    - 通过 smoothstep 驱动 sleep_amount 从 0.0 平滑过渡至 1.0：前段保持满坐姿柔和俯身
      闭眼并压低狼耳，后段平滑蜷身侧卧贴地并萌出睡眠气泡。
    - 末帧精准对齐 sleep[0]，全帧底边严格 432px。
    """
    frames: List[Image.Image] = []
    last_idx = TRANS_SLEEP_FRAME_COUNT - 1

    for i in range(TRANS_SLEEP_FRAME_COUNT):
        if i == 0:
            frames.append(render_pose_upscaled(_sit_base_params()))
            continue
        if i == last_idx:
            frames.append(render_pose_upscaled(_sleep_base_params()))
            continue

        u = i / last_idx
        sleep_amount = _smoothstep(u)
        bell = math.sin(math.pi * u)

        # 眼神随困意渐浓：睁眼 -> 轻眨 -> 安详闭眼
        if i <= 2:
            eye_mode = "normal"
        elif i <= 4:
            eye_mode = "blink"
        else:
            eye_mode = "sleep"

        # 0 < sleep_amount < 0.65 为俯身低头段，>= 0.65 为侧卧蜷身段
        if sleep_amount < 0.65:
            stage = sleep_amount / 0.65
            ear_offset = 2.2 * stage
            head_tilt = 1.4 * stage
            prop_effect = "none"
            effect_phase = 0.0
            posture = "sit"
        else:
            stage = (sleep_amount - 0.65) / 0.35
            # 侧卧段保持 ear_offset=0.0 以复用 rig 中一致的 2.2 后折狼耳，避免跳变
            ear_offset = 0.0
            head_tilt = 0.5 * (1.0 - stage)
            if i == last_idx - 1:
                prop_effect = "sleep_bubble"
                effect_phase = -0.35
            else:
                prop_effect = "none"
                effect_phase = 0.0
            posture = "sleep"

        params = PoseParams(
            breath_y=0.35 * bell,
            body_dx=0.0,
            body_dy=0.0,
            eye_mode=eye_mode,
            blush=False,
            ear_offset=ear_offset,
            coat_flare=0.25 * (1.0 - sleep_amount) * bell,
            arm_pose="pocket",
            leg_phase=0.0,
            leg_mode="stand",
            crouch_amount=0.0,
            tail_phase=0.45 * bell,
            tail_droop=0.0,
            tail_lift=0.0,
            posture=posture,
            sit_amount=1.0,
            sleep_amount=sleep_amount,
            tail_front=False,
            head_tilt=head_tilt,
            prop_effect=prop_effect,
            effect_phase=effect_phase,
        )
        frames.append(render_pose_upscaled(params))

    return frames
