# -*- coding: utf-8 -*-
"""
cute_extras.py - 明日方舟「红 / Projekt Red」Tier-3 可爱系动作生成器（Phase 2）

动作清单：
- generate_cuddle_tail_frames(): 24 帧 loop @ 12 FPS，坐姿环抱前置大狼尾，轻柔左右/上下蹭尾。
- generate_yawn_stretch_frames(): 20 帧 once @ 12 FPS，站姿抬臂舒展打哈欠，中段绽放泪珠，
  翘尾抖耳后平滑回到默认站姿 PoseParams()。
- generate_doze_off_frames(): 24 帧 once @ 12 FPS，坐姿闭眼吹睡眠气泡，经历两次“小鸡啄米”
  点头打盹，第 18~20 帧猛地惊醒睁眼抖耳，最后回稳乖坐。
- generate_edge_peek_frames(): 20 帧 once @ 12 FPS，站姿前倾探头，借助 head_tilt 与 body_dx
  左右好奇张望微晃，尾巴好奇微翘。
"""

import math
from typing import List

from PIL import Image

from ..rig import PoseParams, render_pose_upscaled

CUDDLE_TAIL_FRAME_COUNT = 24
YAWN_STRETCH_FRAME_COUNT = 20
DOZE_OFF_FRAME_COUNT = 24
EDGE_PEEK_FRAME_COUNT = 20


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def generate_cuddle_tail_frames() -> List[Image.Image]:
    """
    生成 24 帧 @ 12 FPS 的抱尾轻蹭循环动画（360x480 RGBA）。

    设计要点：
    - 满坐姿 posture="sit", sit_amount=1.0, tail_front=True, arm_pose="hug_tail"。
    - 开心笑眼 eye_mode="happy" 与双颊红晕 blush=True。
    - 整体位移 body_dx、呼吸 breath_y、点头 head_tilt 与尾巴相位按 2*pi*(i/24) 天然闭环，
      轻柔左右/上下蹭着身前蓬松大狼尾。
    - 全帧 body_dy=0.0，确保坐姿接地底边稳贴 432px。
    """
    frames: List[Image.Image] = []
    for i in range(CUDDLE_TAIL_FRAME_COUNT):
        t = i / CUDDLE_TAIL_FRAME_COUNT
        angle = 2.0 * math.pi * t

        # 左右轻晃与轻柔上下起伏蹭尾（首尾连续无跳变）
        body_dx = 0.85 * math.sin(angle)
        breath_y = 0.55 * math.sin(2.0 * angle)
        head_tilt = 0.70 * math.sin(angle - 0.35) + 0.35 * (1.0 - math.cos(2.0 * angle))
        ear_offset = 0.45 * math.sin(2.0 * angle)
        coat_flare = 0.25 * math.sin(angle)

        params = PoseParams(
            breath_y=breath_y,
            body_dx=body_dx,
            body_dy=0.0,
            eye_mode="happy",
            blush=True,
            ear_offset=ear_offset,
            coat_flare=coat_flare,
            arm_pose="hug_tail",
            leg_phase=0.0,
            leg_mode="stand",
            tail_phase=angle,
            tail_droop=0.0,
            tail_lift=0.0,
            posture="sit",
            sit_amount=1.0,
            tail_front=True,
            head_tilt=head_tilt,
            prop_effect="none",
            effect_phase=0.0,
        )
        frames.append(render_pose_upscaled(params))

    return frames


def generate_yawn_stretch_frames() -> List[Image.Image]:
    """
    生成 20 帧 @ 12 FPS 的伸懒腰打哈欠动画（360x480 RGBA，once）。

    设计要点：
    - 站姿起势进入 arm_pose="stretch"，舒展吸气微提身体、尾巴高翘。
    - 第 4~14 帧保持 eye_mode="yawn"，其中第 7~13 帧开启 prop_effect="yawn_tear" 绽放泪珠。
    - 第 14~16 帧余韵抖耳，第 17~19 帧平滑回到默认站姿 PoseParams()。
    """
    # 关键抖耳脉冲（余韵阶段俏皮轻抖）
    ear_twitch = {
        14: -0.9,
        15: 1.2,
        16: -0.5,
        17: 0.2,
    }

    frames: List[Image.Image] = []
    for i in range(YAWN_STRETCH_FRAME_COUNT):
        if i == 0 or i == YAWN_STRETCH_FRAME_COUNT - 1:
            frames.append(render_pose_upscaled(PoseParams()))
            continue

        if i <= 4:
            # 起势抬臂舒展
            u = _smoothstep(i / 4.0)
            breath_y = _lerp(0.0, -1.0, u)
            body_dx = _lerp(0.0, -0.4, u)
            tail_lift = _lerp(0.0, 2.2, u)
            coat_flare = _lerp(0.0, 1.1, u)
            head_tilt = _lerp(0.0, -0.6, u)
            ear_offset = _lerp(0.0, -0.7, u)
            arm_pose = "stretch" if i >= 2 else "pocket"
            eye_mode = "yawn" if i >= 4 else "blink" if i == 3 else "normal"
            prop_effect = "none"
            effect_phase = 0.0
            tail_phase = 0.55 * u
        elif i <= 13:
            # 舒展打哈欠高潮段，中段绽放晶莹泪珠
            p = (i - 5) / 8.0
            wave = math.sin(math.pi * p)
            breath_y = -1.0 - 0.55 * wave
            body_dx = -0.4 - 0.25 * wave
            tail_lift = 2.2 + 0.9 * wave
            coat_flare = 1.1 + 0.55 * wave
            head_tilt = -0.6 - 0.35 * wave
            ear_offset = -0.7 + 0.5 * math.sin(2.0 * math.pi * p)
            arm_pose = "stretch"
            eye_mode = "yawn"
            if 7 <= i <= 13:
                prop_effect = "yawn_tear"
                effect_phase = (i - 7) * 0.65
            else:
                prop_effect = "none"
                effect_phase = 0.0
            tail_phase = 0.55 + 1.45 * p
        else:
            # 收臂抖耳，平滑回归默认站姿 PoseParams()
            u = _smoothstep((i - 13) / 6.0)
            breath_y = _lerp(-1.0, 0.0, u)
            body_dx = _lerp(-0.4, 0.0, u)
            tail_lift = _lerp(2.2, 0.0, u)
            coat_flare = _lerp(1.1, 0.0, u)
            head_tilt = _lerp(-0.6, 0.0, u)
            ear_offset = ear_twitch.get(i, 0.0)
            arm_pose = "stretch" if i <= 15 else "pocket"
            eye_mode = "yawn" if i == 14 else "blink" if i == 16 else "normal"
            prop_effect = "none"
            effect_phase = 0.0
            tail_phase = _lerp(2.0, 0.0, u)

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
            leg_mode="stand",
            tail_phase=tail_phase,
            tail_droop=0.0,
            tail_lift=tail_lift,
            head_tilt=head_tilt,
            prop_effect=prop_effect,
            effect_phase=effect_phase,
        )
        frames.append(render_pose_upscaled(params))

    return frames


def generate_doze_off_frames() -> List[Image.Image]:
    """
    生成 24 帧 @ 12 FPS 的坐姿打盹惊醒动画（360x480 RGBA，once）。

    设计要点：
    - 满坐姿 posture="sit", sit_amount=1.0。
    - 第 0~17 帧闭眼吹起 sleep_bubble，并经历两次“小鸡啄米”点头打盹
      （head_tilt 缓降再微抬）。
    - 第 18~20 帧猛地惊醒睁眼（eye_mode="wide", prop_effect="none"）并抖耳翘尾。
    - 第 21~23 帧平滑回稳乖坐，保持全帧接地底边在 432 +/- 6px 内。
    """
    # 两次“小鸡啄米”点头轨迹（head_tilt，正值向下点头）
    # 第一次啄米：frames 2..9；第二次更深啄米：frames 10..17
    head_tilt_curve = [
        0.0, 0.2,            # 0..1 渐入困意
        0.6, 1.1, 1.6, 2.0,  # 2..5 第一次缓降点头
        1.7, 0.8, 0.6, 0.8,  # 6..9 第一次微抬
        1.3, 1.9, 2.4, 2.7,  # 10..13 第二次更深缓降点头
        2.5, 1.3, 1.0, 1.4,  # 14..17 第二次微抬后又沉
        -0.6, -0.3, 0.1,     # 18..20 猛地惊醒仰头
        0.0, 0.0, 0.0,       # 21..23 回稳乖坐
    ]

    ear_curve = [
        0.4, 0.7, 1.0, 1.2, 1.4, 1.5, 1.3, 0.9, 0.8, 1.0,
        1.3, 1.6, 1.8, 2.0, 1.8, 1.2, 1.1, 1.4,
        -1.6, 1.1, -0.7,     # 18..20 惊醒抖耳
        0.3, 0.0, 0.0,       # 21..23 回稳
    ]

    frames: List[Image.Image] = []
    for i in range(DOZE_OFF_FRAME_COUNT):
        tilt = head_tilt_curve[i]
        ear_offset = ear_curve[i]

        if i <= 17:
            eye_mode = "sleep"
            prop_effect = "sleep_bubble"
            effect_phase = (i / 17.0) * 3.0 * math.pi
            breath_y = 0.45 * math.sin(i * 0.45) + 0.18 * max(0.0, tilt)
            body_dx = 0.2 * math.sin(i * 0.35)
            body_dy = 0.0
            tail_droop = 0.9
            tail_lift = 0.0
            tail_phase = 0.35 * math.sin(i * 0.3)
            coat_flare = 0.0
        elif i <= 20:
            # 猛地惊醒睁眼，泡泡破裂消失
            eye_mode = "wide"
            prop_effect = "none"
            effect_phase = 0.0
            pulse = 1.0 - (i - 18) / 3.0
            breath_y = -0.65 * pulse
            body_dx = 0.25 * (1 if i == 18 else -1 if i == 19 else 0)
            body_dy = -0.65 if i == 18 else (-0.25 if i == 19 else 0.0)
            tail_droop = 0.0
            tail_lift = 1.8 * pulse + 0.4
            tail_phase = 0.9 * (i - 17)
            coat_flare = 0.8 * pulse
        else:
            # 回稳乖坐
            u = _smoothstep((i - 20) / 3.0)
            eye_mode = "blink" if i == 21 else "normal"
            prop_effect = "none"
            effect_phase = 0.0
            breath_y = _lerp(-0.15, 0.0, u)
            body_dx = 0.0
            body_dy = 0.0
            tail_droop = 0.0
            tail_lift = _lerp(0.4, 0.0, u)
            tail_phase = _lerp(0.6, 0.0, u)
            coat_flare = _lerp(0.2, 0.0, u)

        params = PoseParams(
            breath_y=breath_y,
            body_dx=body_dx,
            body_dy=body_dy,
            eye_mode=eye_mode,
            blush=False,
            ear_offset=ear_offset,
            coat_flare=coat_flare,
            arm_pose="pocket",
            leg_phase=0.0,
            leg_mode="stand",
            tail_phase=tail_phase,
            tail_droop=tail_droop,
            tail_lift=tail_lift,
            posture="sit",
            sit_amount=1.0,
            tail_front=False,
            head_tilt=tilt,
            prop_effect=prop_effect,
            effect_phase=effect_phase,
        )
        frames.append(render_pose_upscaled(params))

    return frames


def generate_edge_peek_frames() -> List[Image.Image]:
    """
    生成 20 帧 @ 12 FPS 的好奇探头张望动画（360x480 RGBA，once）。

    设计要点：
    - 站姿前倾探头，arm_pose="peek", eye_mode="wide"。
    - 借助 head_tilt 与 body_dx 左右好奇张望微晃，尾巴好奇微翘（tail_lift）。
    - 全帧 body_dy=0.0，确保接地底边严格锁定在 432px。
    """
    frames: List[Image.Image] = []
    for i in range(EDGE_PEEK_FRAME_COUNT):
        t = i / (EDGE_PEEK_FRAME_COUNT - 1)

        # 整体探头包络：第 0 帧起势，中间保持前倾探头张望，末段柔和收稳
        if i <= 2:
            env = _smoothstep(i / 2.0)
        elif i >= 17:
            env = _smoothstep((19 - i) / 2.0)
        else:
            env = 1.0

        # 左右好奇张望微晃（先向右前探，再向左歪头，再回中轻晃确认）
        look_wave = math.sin(2.0 * math.pi * t * 1.5)
        body_dx = (1.6 + 1.15 * look_wave) * env
        head_tilt = (0.45 + 0.85 * math.sin(2.0 * math.pi * t * 1.5 - 0.35)) * env
        breath_y = (0.35 + 0.30 * math.cos(2.0 * math.pi * t * 2.0)) * env
        tail_lift = (1.6 + 0.55 * abs(look_wave)) * env
        tail_phase = 2.0 * math.pi * t
        coat_flare = 0.65 * env

        # 机敏的狼耳轻抖
        ear_offset = -0.75 * env
        if i in (6, 13):
            ear_offset += 0.9
        elif i in (7, 14):
            ear_offset -= 0.45

        params = PoseParams(
            breath_y=breath_y,
            body_dx=body_dx,
            body_dy=0.0,
            eye_mode="wide",
            blush=False,
            ear_offset=ear_offset,
            coat_flare=coat_flare,
            arm_pose="peek",
            leg_phase=0.0,
            leg_mode="stand",
            tail_phase=tail_phase,
            tail_droop=0.0,
            tail_lift=tail_lift,
            head_tilt=head_tilt,
            prop_effect="none",
            effect_phase=0.0,
        )
        frames.append(render_pose_upscaled(params))

    return frames
