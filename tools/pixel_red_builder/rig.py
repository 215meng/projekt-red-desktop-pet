# -*- coding: utf-8 -*-
"""
rig.py - 明日方舟「红 / Projekt Red」60x80 参数化像素底座

原生朝向: right（3/4 朝右前）
接地基准: 逻辑行 y=72（exclusive，即含 1px 描边最底行在 y=71，6x 放大后物理 432px）
安全边界: 逻辑像素严格控制在 x in [2, 57], y in [2, 77]（6x 放大后四周留白 >= 12px）
"""

from dataclasses import dataclass
import math
from typing import Optional

from PIL import Image

from .canvas import LOGICAL_HEIGHT, LOGICAL_WIDTH, UPSCALE_FACTOR, PixelCanvas
from . import palette as P

# 接地逻辑下界（exclusive），6x 放大后正好等于 ground_line_y = 432
GROUND_LOGICAL_Y = 72
BOOT_SOLE_FILL_Y = 70  # 靴底填充最末行；加 1px 外轮廓后落于 y=71，bbox[3]=72


@dataclass
class PoseParams:
    """红（Projekt Red）参数化动作驱动参数，供 Phase 2 动画生成器直接调用。"""

    breath_y: float = 0.0        # 上半身呼吸微动（像素，向下为正）
    body_dx: float = 0.0         # 整体水平位移（像素，向右为正）
    body_dy: float = 0.0         # 整体垂直位移（像素，向下为正）
    eye_mode: str = "normal"     # "normal" | "blink" | "happy" | "wide" | "dizzy" | "sharp" | "sleep" | "yawn"
    blush: bool = False          # 是否显示双颊红晕
    ear_offset: float = 0.0      # 右侧狼耳尖偏移（正值压低/后折，负值竖起）
    coat_flare: float = 0.0      # 风衣下摆与红飘带外张幅度（像素）
    arm_pose: str = "pocket"     # "pocket" | "hang" | "spread" | "walk" | "hug_tail" | "sharpen" | "alert" | "stretch" | "peek"
    leg_phase: float = 0.0       # 腿部步态/悬空摆动相位（弧度）
    leg_mode: str = "stand"      # "stand" | "walk" | "dangle" | "crouch"
    crouch_amount: float = 0.0   # 连续屈膝程度（0.0~1.0，平滑下压躯干/头部且靴底不穿地）
    tail_phase: float = 0.0      # 4 节大狼尾摆动相位（弧度）
    tail_droop: float = 0.0      # 狼尾下垂量（像素）
    tail_lift: float = 0.0       # 狼尾上扬量（像素）
    posture: str = "stand"       # "stand" | "sit" | "sleep"
    sit_amount: float = 0.0      # 0.0~1.0，站立->坐姿连续下坐过渡，稳落地面 y=70 / 物理 432px
    sleep_amount: float = 0.0    # 0.0~1.0，坐姿->侧卧蜷睡连续过渡，贴地 y=70 / 物理 432px
    tail_front: bool = False     # 为 True 时大狼尾绕至身前怀抱，供 cuddle_tail 使用
    head_tilt: float = 0.0       # 小幅点头/低头偏移，供 doze_off / edge_peek / alert_scout 使用
    prop_effect: str = "none"    # "none" | "sleep_bubble" | "dizzy_stars" | "knife_glint" | "yawn_tear" | "alert_mark"
    effect_phase: float = 0.0    # 驱动气泡缩放、星星旋转、磨刀/刀光扫过等特效相位


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def _draw_tail(c: PixelCanvas, cx: float, cy: float, p: PoseParams) -> None:
    """绘制 4 节蓬松银灰大狼尾（行波相位延迟传递，先微拱再蓬松下垂的自然狐狼尾弧线）。"""
    lift_net = p.tail_droop - p.tail_lift

    # 4 节尾巴关节位置：根部先动、尾尖滞后，2~4 节毛簇更蓬松饱满
    segs = [
        # (dx, dy, rx, ry, x_amp, y_amp, lift_w)
        (-8.0, 1.5, 2.9, 2.5, 0.50, 0.90, 0.25),
        (-12.2, 0.3, 4.0, 3.2, 0.80, 1.60, 0.55),
        (-16.4, 1.7, 4.3, 3.4, 1.10, 2.15, 0.85),
        (-19.2, 4.4, 3.0, 2.6, 1.30, 2.55, 1.15),
    ]

    pts = []
    for idx, (dx, dy, rx, ry, x_amp, y_amp, lw) in enumerate(segs):
        # 行波传递：根部先动，每节依次滞后 0.72 rad 形成柔顺 S 型波浪
        seg_swing = math.sin(p.tail_phase - idx * 0.72)
        tx = _clamp(cx + dx + seg_swing * x_amp, 5.5, 53.5)
        # 限制尾巴最下沿不低于靴底填充行 y=70，杜绝影响接地底边
        ty = _clamp(cy + dy + seg_swing * y_amp + lift_net * lw, 14.0, 67.0)
        pts.append((tx, ty, rx, ry, seg_swing))

    # 基底与上缘深灰毛层
    for tx, ty, rx, ry, _ in pts:
        c.ellipse(tx, ty, rx, ry, P.HAIR_DARK)
    for idx, (tx, ty, rx, ry, _) in enumerate(pts):
        if idx < 3:
            c.ellipse(tx + 0.2, ty - ry * 0.42, rx * 0.86, ry * 0.50, P.HAIR_DEEP)

    # 中下层蓬松银灰与亮银毛簇（第 2~4 节叠加柔和毛缕）
    for idx, (tx, ty, rx, ry, seg_swing) in enumerate(pts):
        c.ellipse(tx - 0.3, ty + ry * 0.20, rx * 0.85, ry * 0.65, P.HAIR_MID)
        c.ellipse(tx - 0.5, ty + ry * 0.36, rx * 0.64, ry * 0.48, P.HAIR_LIGHT)
        if idx in (1, 2):
            # 外缘蓬松小毛簇与柔和高光缕
            tuft_y = min(69.0, ty + ry * 0.68)
            c.ellipse(tx - rx * 0.45, tuft_y, 1.6, 1.2, P.HAIR_MID)
            c.set_px(tx - rx * 0.55, tuft_y, P.HAIR_LIGHT)
            c.set_px(tx - 0.4, ty - ry * 0.15 + seg_swing * 0.25, P.HAIR_HIGHLIGHT)

    # 尾尖蓬松收束（还原原皮左下毛茸茸大狼尾）
    tip_x, tip_y, _, _, _ = pts[-1]
    c.polygon(
        [
            (tip_x + 1.2, tip_y - 2.3),
            (tip_x - 2.6, tip_y + 0.8),
            (tip_x - 0.8, min(69.2, tip_y + 2.6)),
            (tip_x + 2.4, min(69.0, tip_y + 1.0)),
        ],
        P.HAIR_LIGHT,
    )
    c.set_px(tip_x - 1, tip_y + 1, P.HAIR_HIGHLIGHT)
    c.set_px(tip_x - 2, tip_y, P.HAIR_HIGHLIGHT)
    # 尾腹下侧蓬松毛缕
    m2x, m2y, _, _, _ = pts[2]
    c.line(int(m2x - 1), int(min(68, m2y + 2)), int(m2x - 2), int(min(69, m2y + 3)), P.HAIR_LIGHT)
    c.set_px(m2x + 1, min(69.0, m2y + 3), P.HAIR_MID)
    m1x, m1y, _, _, _ = pts[1]
    c.set_px(m1x - 1, min(69.0, m1y + 3), P.HAIR_LIGHT)


def _draw_coat_back_and_ribbons(c: PixelCanvas, cx: float, cy: float, p: PoseParams) -> None:
    """绘制风衣后内衬与两侧飘逸深红飘带（支持下落自下而上气流飘扬）。"""
    flare = _clamp(p.coat_flare, -2.0, 5.0)
    sway = math.sin(p.tail_phase) * 0.8
    updraft = 0.0
    if p.coat_flare > 2.0 or p.tail_lift > 1.5:
        updraft = _clamp(
            max((p.coat_flare - 1.5) / 2.2, (p.tail_lift - 1.0) / 2.2),
            0.0,
            1.0,
        )

    # 左侧飘带（从风衣左下出发，强上升气流时尾部明显向上向外飘扬）
    l_top_x = cx - 9.0
    if updraft > 0.0:
        l_mid_x = _clamp(cx - 12.2 - flare * 0.7 + sway * 0.5, 4.5, 54.0)
        l_mid_y = _clamp(cy + 4.5 - updraft * 4.5, 10.0, 68.0)
        l_tip_x = _clamp(cx - 15.2 - flare * 1.1 - updraft * 2.2 + sway, 4.0, 54.0)
        l_tip_y = _clamp(cy + 6.0 - updraft * 11.5 + math.cos(p.tail_phase) * 0.9, 8.0, 68.0)
        c.polygon(
            [
                (l_top_x, cy + 1.0),
                (l_top_x + 1.8, cy + 1.0),
                (l_mid_x + 1.4, l_mid_y + 1.2),
                (l_tip_x + 1.2, l_tip_y + 1.5),
                (l_tip_x, l_tip_y),
                (l_mid_x, l_mid_y),
            ],
            P.RED_MID,
        )
        c.line(int(l_top_x), int(cy + 1), int(l_mid_x), int(l_mid_y), P.RED_DARK)
        c.line(int(l_mid_x), int(l_mid_y), int(l_tip_x), int(l_tip_y), P.RED_HIGHLIGHT)
    else:
        l_bot_x = cx - 11.8 - flare * 0.9 + sway
        l_bot_y = min(68.5, cy + 12.5)
        c.polygon(
            [
                (l_top_x, cy + 1),
                (l_top_x + 1.6, cy + 1),
                (l_bot_x + 1.4, l_bot_y),
                (l_bot_x, l_bot_y),
            ],
            P.RED_MID,
        )
        c.line(int(l_top_x), int(cy + 2), int(l_bot_x), int(l_bot_y - 1), P.RED_DARK)

    # 右侧飘带（强上升气流时同步向上向外扬起）
    r_top_x = cx + 7.2
    if updraft > 0.0:
        r_mid_x = _clamp(cx + 10.5 + flare * 0.65 + sway * 0.4, 5.0, 55.0)
        r_mid_y = _clamp(cy + 4.5 - updraft * 4.2, 10.0, 68.0)
        r_tip_x = _clamp(cx + 13.4 + flare * 1.0 + updraft * 2.0 + sway * 0.6, 5.0, 55.5)
        r_tip_y = _clamp(cy + 6.0 - updraft * 10.8 - math.cos(p.tail_phase) * 0.8, 8.0, 68.0)
        c.polygon(
            [
                (r_top_x, cy + 1.0),
                (r_top_x + 1.6, cy + 1.0),
                (r_mid_x + 1.2, r_mid_y),
                (r_tip_x, r_tip_y),
                (r_tip_x - 1.2, r_tip_y + 1.5),
                (r_mid_x - 0.2, r_mid_y + 1.2),
            ],
            P.RED_DARK,
        )
        c.line(int(r_top_x + 1), int(cy + 1), int(r_mid_x + 1), int(r_mid_y), P.RED_MID)
        c.line(int(r_mid_x), int(r_mid_y), int(r_tip_x), int(r_tip_y), P.RED_MID)
    else:
        r_bot_x = cx + 10.2 + flare * 0.9 + sway * 0.6
        r_bot_y = min(68.5, cy + 12.5)
        c.polygon(
            [
                (r_top_x, cy + 1),
                (r_top_x + 1.4, cy + 1),
                (r_bot_x + 1.4, r_bot_y),
                (r_bot_x, r_bot_y),
            ],
            P.RED_DARK,
        )
        c.line(int(r_top_x + 1), int(cy + 2), int(r_bot_x + 1), int(r_bot_y - 1), P.RED_MID)


def _draw_single_boot(
    c: PixelCanvas,
    bx: float,
    top_y: float,
    sole_y: float,
    facing_extra: int = 1,
) -> None:
    """绘制单只黑红绑带战术靴（sole_y 为靴底填充末行）。"""
    ix = int(round(bx))
    iy_top = int(round(top_y))
    iy_sole = int(round(sole_y))
    if iy_sole < iy_top + 4:
        iy_top = iy_sole - 4

    # 靴筒主体（宽 5px）
    c.rect(ix - 2, iy_top, 5, iy_sole - iy_top - 1, P.BOOT_DARK)
    # 靴口深红滚边
    c.rect(ix - 2, iy_top, 5, 1, P.RED_MID)
    c.set_px(ix - 2, iy_top, P.RED_DARK)
    c.set_px(ix + 2, iy_top, P.RED_HIGHLIGHT)

    # 靴筒正面交叉红绑带
    for ly in range(iy_top + 2, iy_sole - 2, 2):
        c.set_px(ix, ly, P.BOOT_LACE)
        c.set_px(ix + 1, ly, P.BOOT_LACE)
        c.set_px(ix - 1, ly + 1, P.RED_DARK)

    # 厚底靴头与靴底（朝向 right）
    toe_w = 5 + max(0, facing_extra)
    c.rect(ix - 2, iy_sole - 2, toe_w, 3, P.BOOT_DARK)
    # 靴头高光与厚底分隔线
    c.line(ix, iy_sole - 2, ix + toe_w - 4, iy_sole - 2, P.BOOT_MID)
    c.set_px(ix + toe_w - 3, iy_sole - 1, P.BOOT_MID)
    c.line(ix - 2, iy_sole, ix + toe_w - 3, iy_sole, P.DARK_CLOTH)


def _draw_legs(c: PixelCanvas, cx: float, hip_y: float, p: PoseParams) -> None:
    """绘制黑短裤、大腿与分开稳站的黑红绑带靴。"""
    mode = p.leg_mode
    s = math.sin(p.leg_phase)
    c_ph = math.cos(p.leg_phase)
    sole_base = BOOT_SOLE_FILL_Y + p.body_dy
    crouch = _clamp(p.crouch_amount, 0.0, 1.0)
    if mode == "crouch" and crouch <= 0.0:
        crouch = 1.0

    if mode == "walk":
        # 真实物理步态：支撑脚严格锁死在 BOOT_SOLE_FILL_Y（不随 body_dy 漂移），
        # 仅摆动脚抬起并沿弧线前跨，双腿交替跨步不挤撞。
        l_dx = -1.2 - c_ph * 4.2
        r_dx = 1.2 + c_ph * 4.2
        l_lift = max(0.0, s) * 2.4
        r_lift = max(0.0, -s) * 2.4
        l_sole = BOOT_SOLE_FILL_Y - l_lift
        r_sole = BOOT_SOLE_FILL_Y - r_lift
    elif mode == "dangle":
        # 提溜悬空：双腿反向交替轻蹬（交替前后与高低摆动，而非同向横移）
        l_dx = -3.8 + s * 1.8
        r_dx = 3.8 - s * 1.8
        l_sole = min(74.0, sole_base + 1.0 + c_ph * 1.0)
        r_sole = min(74.0, sole_base + 1.0 - c_ph * 1.0)
    elif mode == "crouch" or crouch > 0.0:
        # 连续屈膝：双膝随 crouch_amount 平滑微外张，脚底始终贴住 BOOT_SOLE_FILL_Y + body_dy
        l_dx = -4.4 - 0.8 * crouch
        r_dx = 4.4 + 0.8 * crouch
        l_sole = sole_base
        r_sole = sole_base
    else:
        # stand 基准站姿：双靴之间留出清晰镂空缝隙，稳稳接地
        l_dx = -4.4
        r_dx = 4.4
        l_sole = sole_base
        r_sole = sole_base

    # 黑短裤/骨盆段（上方与内搭裙摆紧密衔接）
    c.rect(int(round(cx - 5)), int(round(hip_y)), 11, 3, P.DARK_CLOTH)
    c.line(int(round(cx)), int(round(hip_y + 1)), int(round(cx)), int(round(hip_y + 2)), P.BOOT_DARK)

    # 左腿大腿 + 靴子
    lx = cx + l_dx
    l_boot_top = max(hip_y + 3.0, l_sole - 7.5)
    c.rect(int(round(lx - 1.5)), int(round(hip_y + 1)), 4, int(round(l_boot_top - hip_y)), P.DARK_CLOTH)
    c.set_px(lx - 1.5, hip_y + 2, P.BOOT_DARK)
    _draw_single_boot(c, lx, l_boot_top, l_sole, facing_extra=1)

    # 右腿大腿 + 靴子
    rx = cx + r_dx
    r_boot_top = max(hip_y + 3.0, r_sole - 7.5)
    c.rect(int(round(rx - 1.5)), int(round(hip_y + 1)), 4, int(round(r_boot_top - hip_y)), P.DARK_CLOTH)
    c.set_px(rx - 1.5, hip_y + 2, P.BOOT_DARK)
    _draw_single_boot(c, rx, r_boot_top, r_sole, facing_extra=1)


def _draw_tail_wrap_back(c: PixelCanvas, cx: float, cy: float, p: PoseParams) -> None:
    """绘制绕至身前大狼尾的左后根部衔接段（仅在 tail_front=True 时调用）。"""
    sway = math.sin(p.tail_phase) * 0.4
    rx = _clamp(cx - 8.5 + sway, 6.0, 52.0)
    ry = _clamp(cy + 2.0, 14.0, 67.5)
    c.ellipse(rx, ry, 3.6, 2.8, P.HAIR_DARK)
    c.ellipse(rx - 0.4, ry - 0.8, 2.6, 1.4, P.HAIR_DEEP)
    c.ellipse(rx + 0.4, ry + 0.7, 2.8, 1.8, P.HAIR_MID)


def _draw_tail_front(c: PixelCanvas, cx: float, ty: float, p: PoseParams) -> None:
    """绘制绕至身前怀抱的蓬松银灰大狼尾（供 cuddle_tail 使用）。"""
    sway_y = math.sin(p.tail_phase) * 0.65
    sway_x = math.cos(p.tail_phase) * 0.45
    base_y = min(66.8, ty + 9.2 + sway_y * 0.5)

    segs = [
        # (dx, dy, rx, ry)
        (-7.0, 0.0, 3.6, 3.3),
        (-2.8, 0.4, 4.5, 4.0),
        (2.0, 0.2, 4.6, 4.1),
        (6.4, -0.5, 3.5, 3.3),
    ]
    pts = []
    for idx, (dx, dy, rx, ry) in enumerate(segs):
        wave = math.sin(p.tail_phase - idx * 0.55)
        px = _clamp(cx + dx + sway_x * (0.3 + idx * 0.2), 6.0, 53.0)
        py = _clamp(base_y + dy + wave * 0.45, 16.0, 65.8)
        pts.append((px, py, rx, ry))

    # 暗灰底层与上缘深灰阴影
    for px, py, rx, ry in pts:
        c.ellipse(px, py, rx, ry, P.HAIR_DARK)
    for idx, (px, py, rx, ry) in enumerate(pts):
        if idx < 3:
            c.ellipse(px, py - ry * 0.45, rx * 0.82, ry * 0.46, P.HAIR_DEEP)

    # 中亮银灰蓬松毛层与柔和毛簇
    for idx, (px, py, rx, ry) in enumerate(pts):
        c.ellipse(px + 0.2, py + ry * 0.16, rx * 0.84, ry * 0.66, P.HAIR_MID)
        c.ellipse(px + 0.3, py + ry * 0.28, rx * 0.64, ry * 0.48, P.HAIR_LIGHT)
        if idx in (1, 2):
            c.set_px(px - 0.5, py - ry * 0.12, P.HAIR_HIGHLIGHT)
            c.set_px(px + 0.8, min(69.0, py + ry * 0.35), P.HAIR_HIGHLIGHT)

    # 右前翘起的蓬松尾尖
    tip_x, tip_y, _, _ = pts[-1]
    c.polygon(
        [
            (tip_x - 1.0, tip_y - 2.4),
            (tip_x + 3.4, tip_y - 1.2),
            (tip_x + 2.2, min(69.2, tip_y + 1.8)),
            (tip_x - 1.6, min(69.2, tip_y + 2.0)),
        ],
        P.HAIR_LIGHT,
    )
    c.set_px(tip_x + 1.5, tip_y - 0.8, P.HAIR_HIGHLIGHT)
    c.set_px(tip_x + 2.5, tip_y - 1.0, P.HAIR_HIGHLIGHT)


def _draw_legs_sit(
    c: PixelCanvas,
    cx: float,
    hip_y: float,
    p: PoseParams,
    eff_sit: float,
) -> None:
    """绘制站立->坐姿连续下坐过渡的双腿与稳贴 y=70 的黑红绑带靴。"""
    sole_base = BOOT_SOLE_FILL_Y + p.body_dy
    s = _clamp(eff_sit, 0.0, 1.0)

    # 臀部黑短裤随下坐贴近地面（最底行不超过 sole_base）
    hip_top = int(round(min(sole_base - 3.0, hip_y)))
    hip_h = max(3, min(5, int(round(sole_base - hip_top + 1))))
    c.rect(int(round(cx - 5.5 - 1.0 * s)), hip_top, int(round(12 + 2 * s)), hip_h, P.DARK_CLOTH)
    c.line(int(round(cx)), hip_top + 1, int(round(cx)), min(int(round(sole_base)), hip_top + hip_h - 1), P.BOOT_DARK)

    # 坐姿贴地深红风衣后垫（s > 0.35 时平滑显现，确保坐姿底边稳贴 y=70）
    if s > 0.35:
        pad_y = int(round(sole_base))
        c.line(int(round(cx - 8.5)), pad_y, int(round(cx + 2.5)), pad_y, P.RED_DARK)
        c.line(int(round(cx - 9.0)), pad_y - 1, int(round(cx + 3.0)), pad_y - 1, P.RED_MID)

    # 左腿（略向中前收拢微曲）与右腿（向前伸出微曲），双靴底严格贴于 sole_base (y=70)
    l_dx = -4.4 + 4.0 * s
    r_dx = 4.4 + 2.4 * s
    lx = cx + l_dx
    rx = cx + r_dx

    # 坐姿大腿前伸衔接段
    thigh_y = min(sole_base - 3.5, hip_y + 1.0)
    c.polygon(
        [
            (cx - 4.5, thigh_y),
            (cx + 0.5, thigh_y),
            (lx + 1.5, sole_base - 2.5),
            (lx - 2.0, sole_base - 2.5),
        ],
        P.DARK_CLOTH,
    )
    c.polygon(
        [
            (cx + 0.5, thigh_y),
            (cx + 5.0, thigh_y),
            (rx + 1.5, sole_base - 2.5),
            (rx - 2.0, sole_base - 2.5),
        ],
        P.DARK_CLOTH,
    )

    # 坐姿靴筒随下坐自然略微缩短以体现屈膝透视，靴底严丝合缝贴住 y=70
    boot_h = 7.5 - 2.2 * s
    l_boot_top = max(hip_y + 1.0, sole_base - boot_h)
    r_boot_top = max(hip_y + 1.0, sole_base - boot_h)
    _draw_single_boot(c, lx, l_boot_top, sole_base, facing_extra=1)
    _draw_single_boot(c, rx, r_boot_top, sole_base, facing_extra=1)


def _draw_torso_and_coat(
    c: PixelCanvas,
    cx: float,
    ty: float,
    p: PoseParams,
    max_y: Optional[float] = None,
) -> None:
    """绘制灰褐 A 字内搭短裙、敞开式深红长风衣前襟、战术肩章与标志性下摆方格纹。"""
    flare = _clamp(p.coat_flare, -2.0, 5.0)
    lim = (lambda y: min(max_y, y)) if max_y is not None else (lambda y: y)

    # 1. 灰褐 A 字内搭（y: ty .. ty+11）
    c.polygon(
        [
            (cx - 3.5, ty),
            (cx + 4.0, ty),
            (cx + 5.8, lim(ty + 10.5)),
            (cx - 4.8, lim(ty + 10.5)),
        ],
        P.TUNIC_MID,
    )
    # 灰褐内搭亮面与竖褶
    c.line(int(cx + 1), int(ty + 1), int(cx + 2), int(lim(ty + 10)), P.TUNIC_LIGHT)
    c.line(int(cx - 1), int(ty + 1), int(cx - 2), int(lim(ty + 10)), P.TUNIC_DARK)
    c.line(int(cx + 3), int(ty + 2), int(cx + 4), int(lim(ty + 10)), P.TUNIC_DARK)
    c.line(int(cx - 4), int(lim(ty + 10)), int(cx + 5), int(lim(ty + 10)), P.TUNIC_DARK)

    # 2. 深红长风衣左侧大前襟（向左下方潇洒斜展）
    l_hem_x = cx - 12.0 - flare
    c.polygon(
        [
            (cx - 6.0, ty - 1.0),
            (cx - 2.0, ty),
            (cx - 3.5, lim(ty + 12.5)),
            (l_hem_x, lim(ty + 10.0)),
            (cx - 9.0 - flare * 0.4, lim(ty + 3.5)),
        ],
        P.RED_MID,
    )
    # 左前襟高光与暗部
    c.line(int(cx - 3), int(ty + 1), int(cx - 4), int(lim(ty + 11)), P.RED_HIGHLIGHT)
    c.line(int(cx - 8 - flare * 0.3), int(lim(ty + 4)), int(l_hem_x + 1), int(lim(ty + 10)), P.RED_DARK)
    # 左下摆灰褐三角翻边（原皮标志细节）
    c.polygon(
        [
            (l_hem_x + 1.0, lim(ty + 10.5)),
            (cx - 4.2, lim(ty + 12.5)),
            (cx - 4.8, lim(ty + 14.2)),
            (l_hem_x + 1.8, lim(ty + 12.0)),
        ],
        P.TUNIC_DARK,
    )
    # 左前襟下摆 3 枚标志性黑底小红点战术方格
    for i in range(3):
        fx = int(round(l_hem_x + 1.6 + i * 2.2))
        fy = int(round(lim(ty + 8.0 + i * 1.1)))
        if max_y is not None and fy + 1 > int(round(max_y)):
            fy = int(round(max_y)) - 1
        c.rect(fx, fy, 2, 2, P.BOOT_DARK)
        c.set_px(fx, fy, P.RED_HIGHLIGHT)

    # 左肩黑红战术肩章
    c.rect(int(round(cx - 7.8)), int(round(ty - 1)), 5, 2, P.DARK_CLOTH)
    c.line(int(round(cx - 7)), int(round(ty + 1)), int(round(cx - 3)), int(round(ty + 1)), P.RED_DARK)

    # 3. 深红长风衣右侧前襟（3/4 透视收窄）
    r_hem_x = cx + 8.8 + flare * 0.8
    c.polygon(
        [
            (cx + 3.5, ty - 1.0),
            (cx + 6.5, ty),
            (r_hem_x, lim(ty + 11.5)),
            (cx + 5.2, lim(ty + 12.0)),
            (cx + 4.2, lim(ty + 4.5)),
        ],
        P.RED_MID,
    )
    c.line(int(cx + 5), int(ty + 1), int(cx + 6), int(lim(ty + 11)), P.RED_DARK)
    c.set_px(cx + 6, ty + 2, P.RED_HIGHLIGHT)
    # 右前襟腰侧暗扣/刀鞘感细节
    c.line(int(cx + 5), int(lim(ty + 6)), int(cx + 6), int(lim(ty + 10)), P.DARK_CLOTH)


def _draw_hood_back(c: PixelCanvas, hx: float, hy: float) -> None:
    """绘制饱满左鼓的深红大兜帽与原皮标志性白色折角侧标。"""
    # 兜帽主轮廓：向左后方饱满鼓起
    c.ellipse(hx - 6.0, hy - 1.2, 11.8, 10.8, P.RED_MID)
    c.polygon(
        [
            (hx - 17.0, hy - 0.5),
            (hx - 14.5, hy + 7.2),
            (hx - 7.5, hy + 10.2),
            (hx + 2.5, hy + 8.0),
            (hx + 3.0, hy - 8.5),
            (hx - 9.0, hy - 11.2),
        ],
        P.RED_MID,
    )
    # 兜帽顶部弧线亮红高光
    c.ellipse(hx - 5.5, hy - 9.0, 6.2, 2.0, P.RED_HIGHLIGHT)
    # 兜帽左下方暗红与内衬深酒红
    c.polygon(
        [
            (hx - 15.8, hy + 2.0),
            (hx - 13.8, hy + 6.8),
            (hx - 7.2, hy + 9.8),
            (hx - 6.5, hy + 3.5),
        ],
        P.RED_DEEP,
    )
    c.line(int(hx - 15), int(hy + 1), int(hx - 10), int(hy + 8), P.RED_DARK)

    # 标志性白色折角侧标（醒目清晰，位于兜帽左外弧面）
    bx = int(round(hx - 15.5))
    by = int(round(hy - 6.0))
    mark_pattern = [
        "...WWW.",
        "..WWWW.",
        ".WW..W.",
        ".WW....",
        "WW...S.",
        "WW..SS.",
        "WWWWW..",
        ".SSSS..",
    ]
    c.draw_pattern(
        bx,
        by,
        mark_pattern,
        {"W": P.MARK_WHITE, "S": P.MARK_SHADOW},
    )


def _draw_fur_collar(c: PixelCanvas, hx: float, hy: float) -> None:
    """绘制环绕兜帽前缘的暖棕金蓬松毛领（明暗成簇，轮廓干净）。"""
    # 沿 C 形弧线排布的毛簇
    puffs = [
        (hx + 1.5, hy - 9.4, 3.8, 2.2),
        (hx - 3.2, hy - 8.8, 3.5, 2.4),
        (hx - 7.2, hy - 6.2, 3.1, 2.6),
        (hx - 9.4, hy - 2.0, 2.8, 2.8),
        (hx - 9.8, hy + 2.4, 2.8, 2.8),
        (hx - 8.2, hy + 6.4, 2.8, 2.4),
        # 右侧脸颊外缘露出的毛领
        (hx + 8.4, hy + 1.8, 2.4, 2.6),
        (hx + 8.0, hy + 5.6, 2.5, 2.4),
        (hx + 5.8, hy + 7.8, 2.3, 1.9),
    ]
    # 先铺深棕暗底
    for px, py, rx, ry in puffs:
        c.ellipse(px, py + 0.3, rx, ry, P.FUR_DARK)
    # 叠加暖棕金主色
    for px, py, rx, ry in puffs:
        c.ellipse(px + 0.2, py - 0.3, rx * 0.78, ry * 0.74, P.FUR_MID)
    # 顶部受光面成块亮金高光（避免零散孤点）
    for px, py, rx, ry in puffs[:4]:
        c.ellipse(px + 0.2, py - ry * 0.38, rx * 0.48, ry * 0.35, P.FUR_HIGHLIGHT)
    # 下缘暗影收口
    c.line(int(hx - 9), int(hy + 7), int(hx - 6), int(hy + 8), P.FUR_DEEP)
    c.line(int(hx + 6), int(hy + 8), int(hx + 8), int(hy + 7), P.FUR_DEEP)


def _draw_face_and_mask(c: PixelCanvas, hx: float, hy: float, p: PoseParams) -> None:
    """绘制圆润可爱脸蛋、淡琥珀金瞳、腮红、颈部连接块与下巴下方黑色战术面罩。"""
    # 1. 颈部与高领连接块（绝对确保头身紧密连通，杜绝水平透明断裂带）
    c.rect(int(round(hx - 4.5)), int(round(hy + 6.5)), 10, 8, P.RED_DARK)
    c.rect(int(round(hx - 3.5)), int(round(hy + 7.5)), 8, 6, P.RED_MID)

    # 2. 圆润脸蛋与小下巴（3/4 朝右，露出清晰下颌线）
    c.ellipse(hx + 1.0, hy + 2.0, 6.6, 6.2, P.SKIN_LIGHT)
    c.ellipse(hx + 1.0, hy + 6.4, 5.0, 1.8, P.SKIN_MID)
    # 额头刘海投影
    c.rect(int(round(hx - 5)), int(round(hy - 2)), 11, 2, P.SKIN_SHADOW)

    # 3. 淡琥珀金瞳（左眼 4x4，右眼 3x4，拉开 1px 眼距显清澈萌感）
    ex_l = int(round(hx - 3.5))
    ex_r = int(round(hx + 3.2))
    ey = int(round(hy + 0.5))

    mode = p.eye_mode
    if mode == "blink":
        c.line(ex_l, ey + 2, ex_l + 3, ey + 2, P.EYE_LASH)
        c.set_px(ex_l + 1, ey + 3, P.EYE_LASH)
        c.set_px(ex_l + 2, ey + 3, P.EYE_LASH)
        c.line(ex_r, ey + 2, ex_r + 2, ey + 2, P.EYE_LASH)
        c.set_px(ex_r + 1, ey + 3, P.EYE_LASH)
    elif mode == "happy":
        c.set_px(ex_l, ey + 2, P.EYE_LASH)
        c.set_px(ex_l + 1, ey + 1, P.EYE_LASH)
        c.set_px(ex_l + 2, ey + 1, P.EYE_LASH)
        c.set_px(ex_l + 3, ey + 2, P.EYE_LASH)
        c.set_px(ex_r, ey + 2, P.EYE_LASH)
        c.set_px(ex_r + 1, ey + 1, P.EYE_LASH)
        c.set_px(ex_r + 2, ey + 2, P.EYE_LASH)
    elif mode == "wide":
        leg = {
            "L": P.EYE_LASH,
            "W": P.EYE_WHITE,
            "D": P.EYE_GOLD_DARK,
            "G": P.EYE_GOLD_MID,
            "B": P.EYE_GOLD_BRIGHT,
        }
        c.draw_pattern(ex_l, ey - 1, ["LLLL", "WDDW", "WGGW", "WBBW"], leg)
        c.draw_pattern(ex_r, ey - 1, ["LLL", "WDD", "WGG", "WBB"], leg)
    elif mode == "dizzy":
        # 清晰可爱的像素晕眩叉旋眼（一眼可读的 X 晕眩感 + 浅白高光衬底）
        leg = {
            "L": P.EYE_LASH,
            "W": P.EYE_WHITE,
        }
        c.draw_pattern(ex_l, ey, ["L..L", "WLLW", "WLLW", "L..L"], leg)
        c.draw_pattern(ex_r, ey, ["L.L", ".L.", "WLW", "L.L"], leg)
    elif mode == "sharp":
        # 警惕锐利半眯琥珀金瞳（压低上眼睑、高光集中）
        leg = {
            "L": P.EYE_LASH,
            "W": P.EYE_WHITE,
            "D": P.EYE_GOLD_DARK,
            "G": P.EYE_GOLD_MID,
            "B": P.EYE_GOLD_BRIGHT,
        }
        c.draw_pattern(ex_l, ey, ["....", "LLLL", "LDWL", ".GB."], leg)
        c.draw_pattern(ex_r, ey, ["...", "LLL", "DWL", "GB."], leg)
    elif mode == "sleep":
        # 安详微弯向下的闭眼弧线
        c.set_px(ex_l, ey + 1, P.EYE_LASH)
        c.set_px(ex_l + 1, ey + 2, P.EYE_LASH)
        c.set_px(ex_l + 2, ey + 2, P.EYE_LASH)
        c.set_px(ex_l + 3, ey + 1, P.EYE_LASH)
        c.set_px(ex_r, ey + 1, P.EYE_LASH)
        c.set_px(ex_r + 1, ey + 2, P.EYE_LASH)
        c.set_px(ex_r + 2, ey + 1, P.EYE_LASH)
    elif mode == "yawn":
        # 闭眼舒展（微挤眯眼弧线，配合 yawn_tear 在眼角绘晶莹泪珠）
        c.set_px(ex_l, ey + 1, P.EYE_LASH)
        c.set_px(ex_l + 1, ey + 2, P.EYE_LASH)
        c.set_px(ex_l + 2, ey + 2, P.EYE_LASH)
        c.set_px(ex_l + 3, ey + 1, P.EYE_LASH)
        c.set_px(ex_l, ey + 3, P.SKIN_SHADOW)
        c.set_px(ex_r, ey + 1, P.EYE_LASH)
        c.set_px(ex_r + 1, ey + 2, P.EYE_LASH)
        c.set_px(ex_r + 2, ey + 1, P.EYE_LASH)
        c.set_px(ex_r + 2, ey + 3, P.SKIN_SHADOW)
    else:
        leg = {
            "L": P.EYE_LASH,
            "W": P.EYE_WHITE,
            "D": P.EYE_GOLD_DARK,
            "G": P.EYE_GOLD_MID,
            "B": P.EYE_GOLD_BRIGHT,
        }
        c.draw_pattern(ex_l, ey, ["LLLL", "LDWL", "LGGL", "WBB."], leg)
        c.draw_pattern(ex_r, ey, ["LLL", "DWL", "GGL", "BB."], leg)

    # 4. 可选双颊腮红（位于眼下脸颊，不被面罩遮挡）
    if p.blush:
        c.rect(ex_l - 1, ey + 4, 2, 1, P.BLUSH_PINK)
        c.rect(ex_r + 1, ey + 4, 2, 1, P.BLUSH_PINK)

    # 5. 黑色战术呼吸面罩（紧贴下巴下方至领口，完整保留圆润小脸蛋）
    mx = int(round(hx + 1.2))
    my = int(round(hy + 10.2))
    # 深红围领托底
    c.ellipse(mx - 0.5, my - 1.6, 5.2, 1.6, P.RED_MID)
    # 黑色面罩主壳
    c.ellipse(mx, my + 0.5, 4.0, 2.8, P.MASK_DARK)
    # 两侧黑色面罩绑带
    c.line(mx - 5, my - 2, mx - 3, my, P.MASK_DARK)
    c.line(mx + 4, my - 2, mx + 3, my, P.MASK_DARK)
    # 中心圆形金属呼吸阀
    c.ellipse(mx + 0.4, my + 0.6, 2.0, 2.0, P.MASK_MID)
    c.set_px(mx, my + 1, P.MASK_DARK)
    c.set_px(mx + 1, my + 1, P.OUTLINE)
    c.set_px(mx, my, P.MASK_METAL)
    c.set_px(mx + 1, my - 1, P.MASK_METAL)
    c.set_px(mx + 2, my + 1, P.MASK_METAL)


def _draw_hair_and_ear(c: PixelCanvas, hx: float, hy: float, p: PoseParams) -> None:
    """绘制银灰蓬松短发、立体尖刘海、两侧长鬓角与右侧竖起深灰大狼耳。"""
    # 1. 右侧竖起深灰大狼耳（受 ear_offset 驱动）
    eo = _clamp(p.ear_offset, -3.0, 4.0)
    tip_x = _clamp(hx + 12.2 + eo * 0.4, 4.0, 55.0)
    tip_y = _clamp(hy - 12.8 + eo, 4.0, 50.0)
    c.polygon(
        [
            (hx + 2.5, hy - 8.0),
            (tip_x, tip_y),
            (hx + 8.5, hy - 3.0),
        ],
        P.EAR_DARK,
    )
    c.polygon(
        [
            (hx + 3.2, hy - 7.3),
            (tip_x - 1.4, tip_y + 1.4),
            (hx + 7.5, hy - 3.6),
        ],
        P.EAR_MID,
    )
    c.polygon(
        [
            (hx + 4.2, hy - 6.6),
            (tip_x - 3.0, tip_y + 2.8),
            (hx + 6.8, hy - 4.2),
        ],
        P.EAR_INNER,
    )
    c.set_px(tip_x, tip_y, P.HAIR_DEEP)
    c.set_px(tip_x - 1, tip_y + 1, P.EAR_DARK)

    # 2. 银灰蓬松短发顶盖（层次明暗对比清晰）
    c.ellipse(hx + 0.6, hy - 4.5, 7.6, 4.5, P.HAIR_MID)
    c.ellipse(hx + 0.6, hy - 5.2, 6.8, 3.3, P.HAIR_LIGHT)
    # 顶部银白高光带与暗灰发缕分隔
    c.line(int(hx - 3), int(hy - 6), int(hx + 4), int(hy - 6), P.HAIR_HIGHLIGHT)
    c.line(int(hx - 2), int(hy - 5), int(hx + 3), int(hy - 5), P.HAIR_HIGHLIGHT)
    c.line(int(hx - 1), int(hy - 7), int(hx - 1), int(hy - 4), P.HAIR_DARK)
    c.line(int(hx + 3), int(hy - 7), int(hx + 3), int(hy - 4), P.HAIR_DARK)

    # 3. 左侧长鬓角（自然垂至锁骨并收尖）
    c.polygon(
        [
            (hx - 7.2, hy - 4.0),
            (hx - 4.4, hy - 3.2),
            (hx - 4.8, hy + 10.2),
            (hx - 6.8, hy + 5.8),
        ],
        P.HAIR_MID,
    )
    c.line(int(hx - 6), int(hy - 3), int(hx - 5), int(hy + 7), P.HAIR_LIGHT)
    c.line(int(hx - 5), int(hy + 6), int(hx - 5), int(hy + 10), P.HAIR_DARK)

    # 4. 右侧长鬓角（垂至面罩右缘并收尖）
    c.polygon(
        [
            (hx + 5.8, hy - 3.8),
            (hx + 8.0, hy - 2.2),
            (hx + 7.2, hy + 5.4),
            (hx + 5.5, hy + 9.8),
        ],
        P.HAIR_MID,
    )
    c.line(int(hx + 7), int(hy - 2), int(hx + 6), int(hy + 6), P.HAIR_LIGHT)
    c.line(int(hx + 6), int(hy + 6), int(hx + 5), int(hy + 10), P.HAIR_DARK)

    # 5. 额前 3 缕利落尖刘海（错落自然，不挡眼睛）
    # 中央主刘海（落于眉心偏右）
    c.polygon(
        [
            (hx - 1.2, hy - 4.4),
            (hx + 2.2, hy - 4.4),
            (hx + 0.6, hy + 2.2),
        ],
        P.HAIR_LIGHT,
    )
    c.line(int(hx + 1), int(hy - 3), int(hx + 1), int(hy + 2), P.HAIR_DARK)
    # 左侧斜刘海
    c.polygon(
        [
            (hx - 4.6, hy - 4.0),
            (hx - 1.8, hy - 4.0),
            (hx - 3.8, hy + 0.5),
        ],
        P.HAIR_LIGHT,
    )
    c.set_px(hx - 4, hy, P.HAIR_DARK)
    # 右侧斜刘海
    c.polygon(
        [
            (hx + 2.4, hy - 4.0),
            (hx + 5.4, hy - 3.6),
            (hx + 4.8, hy + 0.4),
        ],
        P.HAIR_MID,
    )
    c.set_px(hx + 4, hy - 1, P.HAIR_LIGHT)


def _draw_arms(c: PixelCanvas, cx: float, ty: float, p: PoseParams) -> None:
    """绘制前景手臂、暖棕金战术护腕与小手，支持 pocket / hang / spread / walk。"""
    pose = p.arm_pose
    s = math.sin(p.leg_phase)

    if pose == "spread":
        # 双臂斜向两侧张开（下落/拖拽/惊慌用）
        c.polygon(
            [
                (cx - 6.0, ty + 0.5),
                (cx - 12.5, ty + 5.5),
                (cx - 11.0, ty + 7.5),
                (cx - 5.0, ty + 3.5),
            ],
            P.RED_MID,
        )
        c.rect(int(round(cx - 11.5)), int(round(ty + 4.5)), 2, 2, P.STRAP_TAN)
        c.ellipse(cx - 12.8, ty + 6.8, 1.5, 1.3, P.SKIN_LIGHT)
        c.polygon(
            [
                (cx + 5.5, ty + 0.5),
                (cx + 12.0, ty + 5.0),
                (cx + 10.5, ty + 7.0),
                (cx + 4.5, ty + 3.5),
            ],
            P.RED_DARK,
        )
        c.ellipse(cx + 12.2, ty + 6.2, 1.4, 1.2, P.SKIN_LIGHT)
    elif pose == "hang":
        # 悬空自然轻摆：双臂随身体晃动与摆动相位轻柔摆动
        sway = s * 1.1 + p.body_dx * 0.55
        lx_end = cx - 7.2 + sway
        rx_end = cx + 6.8 + sway * 0.85
        c.polygon(
            [
                (cx - 8.2, ty + 1.0),
                (cx - 5.6, ty + 1.0),
                (lx_end + 1.3, ty + 8.5),
                (lx_end - 1.3, ty + 8.5),
            ],
            P.RED_MID,
        )
        c.rect(int(round(lx_end - 1.2)), int(round(ty + 5.0)), 3, 2, P.STRAP_TAN)
        c.rect(int(round(lx_end - 0.8)), int(round(ty + 8.5)), 2, 2, P.SKIN_LIGHT)

        c.polygon(
            [
                (cx + 5.5, ty + 1.0),
                (cx + 8.0, ty + 1.0),
                (rx_end + 1.2, ty + 7.8),
                (rx_end - 1.2, ty + 7.8),
            ],
            P.RED_DARK,
        )
        c.rect(int(round(rx_end - 0.8)), int(round(ty + 7.8)), 2, 2, P.SKIN_LIGHT)
    elif pose == "walk":
        # 左右臂反向交叉摆动：与同侧腿相位相反（cos(leg_phase) 控制前后步幅）
        c_ph = math.cos(p.leg_phase)
        l_swing = c_ph * 2.6
        r_swing = -c_ph * 2.6

        # 右臂（后侧透视，深红袖 + 护腕 + 小手，反向摆动）
        rx = cx + 6.5 + r_swing
        c.polygon(
            [
                (cx + 4.8, ty + 0.5),
                (cx + 6.8, ty + 0.5),
                (rx + 1.3, ty + 7.0),
                (rx - 1.3, ty + 7.0),
            ],
            P.RED_DARK,
        )
        c.rect(int(round(rx - 1.0)), int(round(ty + 4.0)), 2, 2, P.STRAP_DARK)
        c.rect(int(round(rx - 0.5)), int(round(ty + 7.0)), 2, 2, P.SKIN_LIGHT)

        # 左臂（前侧主视，中红袖 + 暖棕护腕 + 小手）
        lx = cx - 7.2 + l_swing
        c.polygon(
            [
                (cx - 6.5, ty + 0.5),
                (cx - 4.5, ty + 0.5),
                (lx + 1.5, ty + 7.5),
                (lx - 1.5, ty + 7.5),
            ],
            P.RED_MID,
        )
        c.rect(int(round(lx - 1.0)), int(round(ty + 4.0)), 3, 2, P.STRAP_TAN)
        c.rect(int(round(lx - 0.5)), int(round(ty + 7.5)), 2, 2, P.SKIN_LIGHT)
    elif pose == "hug_tail":
        # 坐姿双臂温柔环抱前置大狼尾
        hug_y = min(65.5, ty + 7.2)
        # 左臂从左肩斜向胸前抱住尾巴左侧
        c.polygon(
            [
                (cx - 7.5, ty + 0.8),
                (cx - 4.5, ty + 0.8),
                (cx - 1.8, hug_y + 1.4),
                (cx - 4.8, hug_y + 1.8),
            ],
            P.RED_MID,
        )
        c.line(int(cx - 7), int(ty + 2), int(cx - 4), int(hug_y + 1), P.RED_DARK)
        c.rect(int(round(cx - 4.5)), int(round(hug_y - 1.2)), 3, 2, P.STRAP_TAN)
        c.ellipse(cx - 1.4, hug_y + 1.0, 1.6, 1.3, P.SKIN_LIGHT)
        c.set_px(cx - 1.0, hug_y + 1.5, P.SKIN_MID)

        # 右臂从右肩内收轻搭在尾巴右侧
        c.polygon(
            [
                (cx + 4.8, ty + 0.8),
                (cx + 7.2, ty + 1.0),
                (cx + 5.8, hug_y + 1.2),
                (cx + 3.4, hug_y + 0.8),
            ],
            P.RED_DARK,
        )
        c.rect(int(round(cx + 3.8)), int(round(hug_y - 1.2)), 2, 2, P.STRAP_DARK)
        c.ellipse(cx + 3.6, hug_y + 0.9, 1.5, 1.2, P.SKIN_LIGHT)
    elif pose == "sharpen":
        # 左手胸前横持便携战术短匕首，右手持磨刀石随 effect_phase 往复摩擦刀刃
        kn_y = min(63.5, ty + 5.2)
        # 左臂前曲至胸前
        c.polygon(
            [
                (cx - 7.5, ty + 0.8),
                (cx - 4.6, ty + 0.8),
                (cx - 1.8, kn_y + 1.5),
                (cx - 4.6, kn_y + 2.0),
            ],
            P.RED_MID,
        )
        c.rect(int(round(cx - 4.8)), int(round(kn_y - 1.2)), 3, 2, P.STRAP_TAN)

        # 便携战术短匕首（横持于胸前：刀柄 + 护手 + 刀背/刀身/亮刃）
        hx0 = int(round(cx - 3.0))
        hy0 = int(round(kn_y))
        c.rect(hx0, hy0, 3, 2, P.DARK_CLOTH)       # 刀柄
        c.set_px(hx0 + 1, hy0, P.STRAP_TAN)        # 缠柄点缀
        c.rect(hx0 + 3, hy0 - 1, 1, 4, P.BOOT_DARK)  # 护手
        # 刀刃本体（向右延伸 8px，带尖端收锋）
        c.line(hx0 + 4, hy0, hx0 + 10, hy0, P.BLADE_DARK)
        c.line(hx0 + 4, hy0 + 1, hx0 + 11, hy0 + 1, P.BLADE_MID)
        c.line(hx0 + 4, hy0 + 2, hx0 + 9, hy0 + 2, P.BLADE_LIGHT)
        c.set_px(hx0 + 11, hy0 + 1, P.BLADE_LIGHT)
        # 左手稳握刀柄
        c.rect(hx0 - 1, hy0, 3, 2, P.SKIN_LIGHT)
        c.set_px(hx0 + 1, hy0 + 1, P.SKIN_MID)

        # 右臂持磨刀石沿刀刃上方往复摩擦（清晰露出深灰磨刀石块）
        rub = math.sin(p.effect_phase) * 2.2
        sx = cx + 4.8 + rub
        sy = kn_y - 1.4 + math.cos(p.effect_phase) * 0.35
        c.polygon(
            [
                (cx + 5.2, ty + 0.8),
                (cx + 7.6, ty + 1.0),
                (sx + 2.6, sy + 1.2),
                (sx + 0.6, sy + 1.6),
            ],
            P.RED_DARK,
        )
        c.rect(int(round(sx - 1.5)), int(round(sy - 1.0)), 4, 2, P.STONE_MID)
        c.line(int(round(sx - 1.5)), int(round(sy)), int(round(sx + 1.5)), int(round(sy)), P.STONE_DARK)
        c.rect(int(round(sx + 1.2)), int(round(sy - 0.5)), 2, 2, P.SKIN_LIGHT)
    elif pose == "alert":
        # 屈膝下伏、左手护腰后刀柄、右手前稳蓄势
        # 左腰后暗色战术刀柄
        c.line(int(round(cx - 10.5)), int(round(ty + 6.5)), int(round(cx - 7.5)), int(round(ty + 4.5)), P.BOOT_DARK)
        c.set_px(cx - 9.5, ty + 5.8, P.STRAP_TAN)
        # 左臂微后收护在刀柄上
        c.polygon(
            [
                (cx - 7.4, ty + 0.6),
                (cx - 4.8, ty + 0.8),
                (cx - 6.8, ty + 6.2),
                (cx - 9.4, ty + 5.4),
            ],
            P.RED_MID,
        )
        c.rect(int(round(cx - 9.0)), int(round(ty + 2.6)), 3, 2, P.STRAP_TAN)
        c.rect(int(round(cx - 8.6)), int(round(ty + 5.2)), 2, 2, P.SKIN_LIGHT)

        # 右臂向前平伸蓄势稳重心
        c.polygon(
            [
                (cx + 4.8, ty + 0.6),
                (cx + 7.2, ty + 1.0),
                (cx + 12.2, ty + 3.6),
                (cx + 11.2, ty + 5.6),
                (cx + 4.8, ty + 3.2),
            ],
            P.RED_DARK,
        )
        c.rect(int(round(cx + 9.2)), int(round(ty + 2.8)), 2, 2, P.STRAP_TAN)
        c.ellipse(cx + 12.4, ty + 4.4, 1.5, 1.3, P.SKIN_LIGHT)
    elif pose == "stretch":
        # 一手掩嘴打哈欠、另一臂向斜上方舒展伸懒腰
        # 左臂向左上斜上方高高舒展
        c.polygon(
            [
                (cx - 7.0, ty + 1.2),
                (cx - 4.6, ty + 0.5),
                (cx - 10.6, max(12.0, ty - 7.8)),
                (cx - 12.6, max(13.5, ty - 6.0)),
            ],
            P.RED_MID,
        )
        c.rect(int(round(cx - 11.2)), int(round(max(13.0, ty - 6.2))), 2, 2, P.STRAP_TAN)
        c.ellipse(cx - 12.2, max(11.5, ty - 7.6), 1.5, 1.3, P.SKIN_LIGHT)

        # 右臂向上弯曲，小手轻掩在面罩/嘴部前方
        c.polygon(
            [
                (cx + 4.6, ty + 1.0),
                (cx + 7.2, ty + 1.2),
                (cx + 5.4, ty - 3.6),
                (cx + 3.0, ty - 3.2),
            ],
            P.RED_DARK,
        )
        c.ellipse(cx + 3.4, ty - 4.2, 1.6, 1.3, P.SKIN_LIGHT)
        c.set_px(cx + 2.8, ty - 4.2, P.SKIN_MID)
    elif pose == "peek":
        # 身体略前倾、双小手前伸扒住前方边界好奇张望
        # 右臂前伸扒住边界上方
        c.polygon(
            [
                (cx + 4.6, ty + 0.4),
                (cx + 7.0, ty + 0.6),
                (cx + 11.6, ty + 1.4),
                (cx + 11.0, ty + 3.4),
                (cx + 4.8, ty + 2.8),
            ],
            P.RED_DARK,
        )
        c.ellipse(cx + 12.2, ty + 2.2, 1.5, 1.3, P.SKIN_LIGHT)
        # 左臂前伸扒住边界中下侧
        c.polygon(
            [
                (cx - 6.2, ty + 1.2),
                (cx - 3.6, ty + 1.0),
                (cx + 9.2, ty + 4.4),
                (cx + 8.6, ty + 6.4),
                (cx - 4.8, ty + 4.0),
            ],
            P.RED_MID,
        )
        c.rect(int(round(cx + 5.2)), int(round(ty + 3.8)), 3, 2, P.STRAP_TAN)
        c.ellipse(cx + 10.2, ty + 5.2, 1.5, 1.3, P.SKIN_LIGHT)
    else:
        # pocket（原皮经典站姿：左臂微曲护在风衣前侧，带暖棕金战术小包与露出小手）
        c.polygon(
            [
                (cx - 7.8, ty + 0.5),
                (cx - 4.8, ty + 0.5),
                (cx - 5.4, ty + 6.8),
                (cx - 8.8, ty + 6.2),
            ],
            P.RED_MID,
        )
        c.line(int(cx - 8), int(ty + 1), int(cx - 8), int(ty + 6), P.RED_DARK)
        # 袖口暖棕金战术小包
        c.rect(int(round(cx - 9.0)), int(round(ty + 2.0)), 3, 3, P.STRAP_TAN)
        c.line(int(cx - 9.0), int(ty + 4.0), int(cx - 7.0), int(ty + 4.0), P.STRAP_DARK)
        # 露出的小手与饰带
        c.rect(int(round(cx - 8.2)), int(round(ty + 6.6)), 3, 2, P.SKIN_LIGHT)
        c.set_px(cx - 6, ty + 7, P.SKIN_MID)
        c.line(int(cx - 8.5), int(ty + 8.5), int(cx - 5.5), int(ty + 7.5), P.STRAP_TAN)


def _draw_sleep_pose(
    c: PixelCanvas,
    cx: float,
    p: PoseParams,
    eff_sleep: float,
) -> tuple:
    """
    绘制侧卧蜷睡的红（eff_sleep >= 0.65）：
    风衣裹身蜷成一团、侧靠安详小脸、蓬松大狼尾绕前盖在身前当被子，底边严格贴于 y=70。
    返回 (head_x, head_y, torso_y) 供独立像素特效层定位。
    """
    sole_y = BOOT_SOLE_FILL_Y + p.body_dy
    t = _clamp((eff_sleep - 0.65) / 0.35, 0.0, 1.0)
    breath = p.breath_y * 0.6

    # 1. 蜷缩的深红风衣团身（底边严格贴在 sole_y = 70）
    bx = _clamp(cx - 4.2, 18.0, 36.0)
    by = sole_y - 7.4 + (1.0 - t) * 0.6
    c.ellipse(bx, by + breath * 0.45, 14.2, 7.2, P.RED_MID)
    # 压平贴地底边，保证含描边严格落在 y=71 (bbox[3]=72 -> 432px)
    c.rect(int(round(bx - 12.0)), int(round(sole_y - 2.0)), 25, 3, P.RED_DARK)
    # 顶部弧面亮红高光与暗红褶皱
    c.ellipse(bx - 1.8, by - 4.2 + breath * 0.45, 9.2, 2.2, P.RED_HIGHLIGHT)
    c.line(int(bx - 10), int(by + 1), int(bx + 2), int(by + 3), P.RED_DARK)
    # 风衣下摆 2 枚标志性黑底小红点方格
    for i in range(2):
        fx = int(round(bx - 9.0 + i * 3.0))
        fy = int(round(sole_y - 4.0))
        c.rect(fx, fy, 2, 2, P.BOOT_DARK)
        c.set_px(fx, fy, P.RED_HIGHLIGHT)

    # 左下角微露的一截黑红绑带小靴尖（贴地 sole_y = 70）
    boot_x = int(round(bx - 13.5))
    c.rect(boot_x, int(round(sole_y - 3.0)), 4, 4, P.BOOT_DARK)
    c.set_px(boot_x + 1, int(round(sole_y - 2.0)), P.BOOT_LACE)
    c.set_px(boot_x + 2, int(round(sole_y - 3.0)), P.RED_MID)
    c.line(boot_x, int(round(sole_y)), boot_x + 3, int(round(sole_y)), P.DARK_CLOTH)

    # 2. 侧靠在右侧的头部（兜帽 + 毛领 + 安详小脸 + 银灰短发与后折狼耳）
    hx = _clamp(cx + 6.8, 26.0, 42.0)
    hy = sole_y - 13.4 + breath * 0.5 + (1.0 - t) * (-1.4) + _clamp(p.head_tilt, -2.0, 2.0) * 0.4
    _draw_hood_back(c, hx, hy)
    _draw_fur_collar(c, hx, hy)

    # 侧睡态若未显式指定其他眼型，默认以安详闭眼 "sleep" 呈现
    sleep_face_p = p
    if p.eye_mode == "normal":
        sleep_face_p = PoseParams(
            breath_y=p.breath_y,
            body_dx=p.body_dx,
            body_dy=p.body_dy,
            eye_mode="sleep",
            blush=p.blush,
            ear_offset=p.ear_offset + 2.2,
            coat_flare=p.coat_flare,
            arm_pose=p.arm_pose,
            leg_phase=p.leg_phase,
            leg_mode=p.leg_mode,
            crouch_amount=p.crouch_amount,
            tail_phase=p.tail_phase,
            tail_droop=p.tail_droop,
            tail_lift=p.tail_lift,
            posture=p.posture,
            sit_amount=p.sit_amount,
            sleep_amount=p.sleep_amount,
            tail_front=p.tail_front,
            head_tilt=p.head_tilt,
            prop_effect=p.prop_effect,
            effect_phase=p.effect_phase,
        )
    elif p.ear_offset == 0.0:
        sleep_face_p = PoseParams(
            breath_y=p.breath_y,
            body_dx=p.body_dx,
            body_dy=p.body_dy,
            eye_mode=p.eye_mode,
            blush=p.blush,
            ear_offset=2.2,
            coat_flare=p.coat_flare,
            arm_pose=p.arm_pose,
            leg_phase=p.leg_phase,
            leg_mode=p.leg_mode,
            crouch_amount=p.crouch_amount,
            tail_phase=p.tail_phase,
            tail_droop=p.tail_droop,
            tail_lift=p.tail_lift,
            posture=p.posture,
            sit_amount=p.sit_amount,
            sleep_amount=p.sleep_amount,
            tail_front=p.tail_front,
            head_tilt=p.head_tilt,
            prop_effect=p.prop_effect,
            effect_phase=p.effect_phase,
        )
    _draw_face_and_mask(c, hx, hy, sleep_face_p)
    _draw_hair_and_ear(c, hx, hy, sleep_face_p)

    # 3. 蓬松银灰大狼尾绕前盖在身前当被子（严格贴地 <= sole_y）
    tail_sway = math.sin(p.tail_phase) * 0.45
    tail_segs = [
        (bx - 8.5, sole_y - 2.6, 3.6, 2.4),
        (bx - 3.6, sole_y - 2.9, 4.4, 2.7),
        (bx + 1.8, sole_y - 2.8, 4.3, 2.6),
        (bx + 6.6, sole_y - 2.4, 3.2, 2.2),
    ]
    for idx, (tx, ty_s, rx, ry) in enumerate(tail_segs):
        py_s = min(sole_y - ry + 0.1, ty_s + tail_sway * (0.25 + idx * 0.12))
        c.ellipse(tx, py_s, rx, ry, P.HAIR_DARK)
        c.ellipse(tx + 0.2, py_s - ry * 0.35, rx * 0.78, ry * 0.44, P.HAIR_DEEP)
        c.ellipse(tx + 0.2, py_s + ry * 0.15, rx * 0.82, ry * 0.62, P.HAIR_MID)
        c.ellipse(tx + 0.3, py_s + ry * 0.28, rx * 0.62, ry * 0.44, P.HAIR_LIGHT)
    # 尾尖轻卷在脸前下方
    tip_x = bx + 9.4
    tip_y = sole_y - 2.2
    c.polygon(
        [
            (tip_x - 1.6, tip_y - 1.8),
            (tip_x + 2.4, tip_y - 0.8),
            (tip_x + 1.6, sole_y),
            (tip_x - 1.8, sole_y),
        ],
        P.HAIR_LIGHT,
    )
    c.set_px(tip_x + 0.8, tip_y - 0.5, P.HAIR_HIGHLIGHT)

    # 4. 侧睡轻搭在尾巴上的温暖小红袖与小手
    c.ellipse(bx + 5.2, sole_y - 5.2 + breath * 0.3, 2.6, 1.8, P.RED_MID)
    c.rect(int(round(bx + 6.2)), int(round(sole_y - 5.8)), 2, 2, P.STRAP_TAN)
    c.ellipse(bx + 8.0, sole_y - 4.8 + breath * 0.3, 1.5, 1.2, P.SKIN_LIGHT)

    # 清除可能因面罩/毛领向下逸出 sole_y 的极少数像素，严格锁死接地底边
    for py_clr in range(int(round(sole_y)) + 1, c.height):
        for px_clr in range(c.width):
            c.clear_px(px_clr, py_clr)

    return (hx, hy, by)


def _draw_prop_effect(
    c: PixelCanvas,
    head_x: float,
    head_y: float,
    torso_y: float,
    p: PoseParams,
) -> None:
    """绘制独立像素特效层（严格位于安全区 x in [3, 56], y in [3, 69] 内）。"""
    eff = p.prop_effect
    if not eff or eff == "none":
        return

    phase = p.effect_phase

    if eff == "sleep_bubble":
        # 嘴角旁随 effect_phase 柔和缩放的浅蓝高光睡眠气泡
        pulse = 0.5 + 0.5 * math.sin(phase)
        r = 1.9 + 1.2 * pulse
        bx = _clamp(head_x + 9.4 + pulse * 0.7, 6.0, 53.0)
        by = _clamp(head_y + 3.6 - pulse * 0.6, 6.0, 66.0)
        # 嘴角连丝
        c.set_px(_clamp(head_x + 6.8, 3.0, 56.0), _clamp(head_y + 5.2, 3.0, 68.0), P.BUBBLE_EDGE)
        # 气泡外缘与内部填充
        c.ellipse(bx, by, r + 0.45, r + 0.45, P.BUBBLE_EDGE)
        c.ellipse(bx, by, max(0.8, r - 0.35), max(0.8, r - 0.35), P.BUBBLE_FILL)
        # 左上晶莹高光
        c.set_px(bx - max(0.8, r * 0.35), by - max(0.8, r * 0.35), P.BUBBLE_HIGHLIGHT)
        if r >= 2.5:
            c.set_px(bx - r * 0.15, by - r * 0.45, P.BUBBLE_HIGHLIGHT)

    elif eff == "dizzy_stars":
        # 头顶沿椭圆轨道旋转的 3 颗金黄像素小星星
        ox = _clamp(head_x + 0.5, 14.0, 46.0)
        oy = _clamp(head_y - 13.8, 7.0, 45.0)
        rx, ry = 9.2, 2.4
        for i in range(3):
            ang = phase + i * (2.0 * math.pi / 3.0)
            sx = _clamp(ox + math.cos(ang) * rx, 4.0, 55.0)
            sy = _clamp(oy + math.sin(ang) * ry, 4.0, 67.0)
            front = math.sin(ang) >= -0.2
            ix, iy = int(round(sx)), int(round(sy))
            c.set_px(ix, iy, P.STAR_LIGHT)
            if front:
                # 前景 3x3 清晰像素十字小星
                c.set_px(ix - 1, iy, P.STAR_GOLD)
                c.set_px(ix + 1, iy, P.STAR_GOLD)
                c.set_px(ix, iy - 1, P.STAR_GOLD)
                c.set_px(ix, iy + 1, P.STAR_GOLD)
            else:
                # 后景略小，体现轨道纵深
                c.set_px(ix + 1, iy, P.STAR_GOLD)
                c.set_px(ix, iy + 1, P.STAR_GOLD)

    elif eff == "knife_glint":
        # 匕首刃上扫过的银白十字寒芒闪光（干脆利落，不遮挡磨刀石）
        sweep = math.sin(phase)
        gx = _clamp(head_x + 3.6 + sweep * 3.0, 5.0, 54.0)
        gy = _clamp(torso_y + 6.4, 6.0, 67.0)
        ix, iy = int(round(gx)), int(round(gy))
        c.line(ix - 2, iy, ix + 2, iy, P.GLINT_WHITE)
        c.line(ix, iy - 2, ix, iy + 2, P.GLINT_WHITE)
        c.set_px(ix - 1, iy - 1, P.BLADE_LIGHT)
        c.set_px(ix + 1, iy + 1, P.BLADE_LIGHT)

    elif eff == "yawn_tear":
        # 眼角 1~2px 浅蓝晶莹泪珠
        ex_l = int(round(head_x - 3.5))
        ex_r = int(round(head_x + 3.2))
        ey = int(round(head_y + 0.5))
        drop = 1 if math.sin(phase) > 0.35 else 0
        c.set_px(ex_l - 1, ey + 2 + drop, P.TEAR_BLUE)
        c.set_px(ex_l - 1, ey + 3 + drop, P.BUBBLE_HIGHLIGHT)
        c.set_px(ex_r + 3, ey + 2 + drop, P.TEAR_BLUE)
        c.set_px(ex_r + 3, ey + 3 + drop, P.BUBBLE_HIGHLIGHT)

    elif eff == "alert_mark":
        # 头顶上方醒目的深红像素感叹号 "!"
        hop = -1.0 if math.sin(phase * 2.0) > 0.2 else 0.0
        mx = int(round(_clamp(head_x + 1.0, 6.0, 53.0)))
        my = int(round(_clamp(head_y - 19.5 + hop, 4.0, 42.0)))
        # 感叹号竖干（2x5）+ 间隔 1px + 底部圆点（2x2）
        c.rect(mx, my, 2, 5, P.ALERT_RED)
        c.set_px(mx, my, P.GLINT_WHITE)
        c.rect(mx, my + 6, 2, 2, P.ALERT_RED)
        c.set_px(mx, my + 6, P.RED_HIGHLIGHT)


def render_pose(params: Optional[PoseParams] = None) -> Image.Image:
    """
    渲染 60x80 含 1px 深棕黑外轮廓描边 (#1F181B) 的红（Projekt Red）RGBA 像素帧。
    """
    p = params if params is not None else PoseParams()
    c = PixelCanvas(LOGICAL_WIDTH, LOGICAL_HEIGHT)

    # 解析站立/坐姿/侧卧蜷睡连续过渡权重（默认全为 0.0，100% 保持原版逐像素输出）
    eff_sit = _clamp(p.sit_amount, 0.0, 1.0)
    if p.posture == "sit" and eff_sit <= 0.0:
        eff_sit = 1.0
    eff_sleep = _clamp(p.sleep_amount, 0.0, 1.0)
    if p.posture == "sleep" and eff_sleep <= 0.0:
        eff_sleep = 1.0

    # 躯干与头部核心锚点（与原皮 1:1 比例对齐，连续屈膝不引起硬跳变）
    crouch = _clamp(p.crouch_amount, 0.0, 1.0)
    if p.leg_mode == "crouch" and crouch <= 0.0:
        crouch = 1.0
    crouch_drop = 2.6 * crouch
    cx = _clamp(31.5 + p.body_dx, 22.0, 39.0)

    if eff_sleep >= 0.65:
        head_x, head_y, torso_y = _draw_sleep_pose(c, cx, p, eff_sleep)
        _draw_prop_effect(c, head_x, head_y, torso_y, p)
        c.clamp_to_safe_bounds()
        c.apply_outline(P.OUTLINE, clamp_safe_bounds=True)
        return c.to_image()

    # 若处于坐姿->蜷睡过渡中段 (0 < eff_sleep < 0.65)，保持满坐姿并柔和俯身低头
    if eff_sleep > 0.0:
        eff_sit = max(eff_sit, min(1.0, 0.5 + eff_sleep))
        sleep_blend = eff_sleep / 0.65
    else:
        sleep_blend = 0.0

    by = p.body_dy + crouch_drop
    upper_y = by + p.breath_y

    if eff_sit > 0.0 or sleep_blend > 0.0:
        sit_drop = 8.0 * eff_sit
        sleep_torso_drop = 2.6 * sleep_blend
        hip_y = 56.5 + by + sit_drop
        torso_y = 46.5 + upper_y + sit_drop + sleep_torso_drop
        head_x = cx + 1.0 + 2.2 * sleep_blend
        head_y = 33.8 + upper_y + sit_drop + 4.4 * sleep_blend
    else:
        hip_y = 56.5 + by
        torso_y = 46.5 + upper_y
        head_x = cx + 1.0
        head_y = 33.8 + upper_y

    if p.head_tilt != 0.0:
        tilt = _clamp(p.head_tilt, -3.0, 4.0)
        head_x = _clamp(head_x + tilt * 0.35, 16.0, 44.0)
        head_y += tilt * 0.75

    # 严格由后向前分层绘制
    if p.tail_front:
        _draw_tail_wrap_back(c, cx, hip_y - 1.5, p)
    else:
        _draw_tail(c, cx, hip_y - 1.5, p)

    _draw_coat_back_and_ribbons(c, cx, hip_y - 1.0, p)

    if eff_sit > 0.0:
        _draw_legs_sit(c, cx, hip_y, p, eff_sit)
        _draw_torso_and_coat(c, cx, torso_y, p, max_y=BOOT_SOLE_FILL_Y + p.body_dy)
    else:
        _draw_legs(c, cx, hip_y, p)
        _draw_torso_and_coat(c, cx, torso_y, p)

    _draw_hood_back(c, head_x, head_y)
    _draw_fur_collar(c, head_x, head_y)
    _draw_face_and_mask(c, head_x, head_y, p)
    _draw_hair_and_ear(c, head_x, head_y, p)

    if p.tail_front:
        _draw_tail_front(c, cx, torso_y, p)

    _draw_arms(c, cx, torso_y, p)
    _draw_prop_effect(c, head_x, head_y, torso_y, p)

    # 清理安全边界外误画像素，再施加 1px 深棕黑外轮廓描边
    c.clamp_to_safe_bounds()
    c.apply_outline(P.OUTLINE, clamp_safe_bounds=True)
    return c.to_image()


def render_pose_upscaled(
    params: Optional[PoseParams] = None,
    scale: int = UPSCALE_FACTOR,
) -> Image.Image:
    """
    渲染并精确整数倍最近邻放大（默认 6x -> 360x480）的红（Projekt Red）RGBA 像素帧。
    """
    logical = render_pose(params)
    return logical.resize(
        (logical.width * scale, logical.height * scale),
        Image.NEAREST,
    )
