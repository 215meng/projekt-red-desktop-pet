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
    eye_mode: str = "normal"     # "normal" | "blink" | "happy" | "wide"
    blush: bool = False          # 是否显示双颊红晕
    ear_offset: float = 0.0      # 右侧狼耳尖偏移（正值压低/后折，负值竖起）
    coat_flare: float = 0.0      # 风衣下摆与红飘带外张幅度（像素）
    arm_pose: str = "pocket"     # "pocket" | "hang" | "spread" | "walk"
    leg_phase: float = 0.0       # 腿部步态/悬空摆动相位（弧度）
    leg_mode: str = "stand"      # "stand" | "walk" | "dangle" | "crouch"
    crouch_amount: float = 0.0   # 连续屈膝程度（0.0~1.0，平滑下压躯干/头部且靴底不穿地）
    tail_phase: float = 0.0      # 4 节大狼尾摆动相位（弧度）
    tail_droop: float = 0.0      # 狼尾下垂量（像素）
    tail_lift: float = 0.0       # 狼尾上扬量（像素）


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


def _draw_torso_and_coat(c: PixelCanvas, cx: float, ty: float, p: PoseParams) -> None:
    """绘制灰褐 A 字内搭短裙、敞开式深红长风衣前襟、战术肩章与标志性下摆方格纹。"""
    flare = _clamp(p.coat_flare, -2.0, 5.0)

    # 1. 灰褐 A 字内搭（y: ty .. ty+11）
    c.polygon(
        [
            (cx - 3.5, ty),
            (cx + 4.0, ty),
            (cx + 5.8, ty + 10.5),
            (cx - 4.8, ty + 10.5),
        ],
        P.TUNIC_MID,
    )
    # 灰褐内搭亮面与竖褶
    c.line(int(cx + 1), int(ty + 1), int(cx + 2), int(ty + 10), P.TUNIC_LIGHT)
    c.line(int(cx - 1), int(ty + 1), int(cx - 2), int(ty + 10), P.TUNIC_DARK)
    c.line(int(cx + 3), int(ty + 2), int(cx + 4), int(ty + 10), P.TUNIC_DARK)
    c.line(int(cx - 4), int(ty + 10), int(cx + 5), int(ty + 10), P.TUNIC_DARK)

    # 2. 深红长风衣左侧大前襟（向左下方潇洒斜展）
    l_hem_x = cx - 12.0 - flare
    c.polygon(
        [
            (cx - 6.0, ty - 1.0),
            (cx - 2.0, ty),
            (cx - 3.5, ty + 12.5),
            (l_hem_x, ty + 10.0),
            (cx - 9.0 - flare * 0.4, ty + 3.5),
        ],
        P.RED_MID,
    )
    # 左前襟高光与暗部
    c.line(int(cx - 3), int(ty + 1), int(cx - 4), int(ty + 11), P.RED_HIGHLIGHT)
    c.line(int(cx - 8 - flare * 0.3), int(ty + 4), int(l_hem_x + 1), int(ty + 10), P.RED_DARK)
    # 左下摆灰褐三角翻边（原皮标志细节）
    c.polygon(
        [
            (l_hem_x + 1.0, ty + 10.5),
            (cx - 4.2, ty + 12.5),
            (cx - 4.8, ty + 14.2),
            (l_hem_x + 1.8, ty + 12.0),
        ],
        P.TUNIC_DARK,
    )
    # 左前襟下摆 3 枚标志性黑底小红点战术方格
    for i in range(3):
        fx = int(round(l_hem_x + 1.6 + i * 2.2))
        fy = int(round(ty + 8.0 + i * 1.1))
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
            (r_hem_x, ty + 11.5),
            (cx + 5.2, ty + 12.0),
            (cx + 4.2, ty + 4.5),
        ],
        P.RED_MID,
    )
    c.line(int(cx + 5), int(ty + 1), int(cx + 6), int(ty + 11), P.RED_DARK)
    c.set_px(cx + 6, ty + 2, P.RED_HIGHLIGHT)
    # 右前襟腰侧暗扣/刀鞘感细节
    c.line(int(cx + 5), int(ty + 6), int(cx + 6), int(ty + 10), P.DARK_CLOTH)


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


def render_pose(params: Optional[PoseParams] = None) -> Image.Image:
    """
    渲染 60x80 含 1px 深棕黑外轮廓描边 (#1F181B) 的红（Projekt Red）RGBA 像素帧。
    """
    p = params if params is not None else PoseParams()
    c = PixelCanvas(LOGICAL_WIDTH, LOGICAL_HEIGHT)

    # 躯干与头部核心锚点（与原皮 1:1 比例对齐，连续屈膝不引起硬跳变）
    crouch = _clamp(p.crouch_amount, 0.0, 1.0)
    if p.leg_mode == "crouch" and crouch <= 0.0:
        crouch = 1.0
    crouch_drop = 2.6 * crouch
    cx = _clamp(31.5 + p.body_dx, 22.0, 39.0)
    by = p.body_dy + crouch_drop
    upper_y = by + p.breath_y

    hip_y = 56.5 + by
    torso_y = 46.5 + upper_y
    head_x = cx + 1.0
    head_y = 33.8 + upper_y

    # 严格由后向前分层绘制
    _draw_tail(c, cx, hip_y - 1.5, p)
    _draw_coat_back_and_ribbons(c, cx, hip_y - 1.0, p)
    _draw_legs(c, cx, hip_y, p)
    _draw_torso_and_coat(c, cx, torso_y, p)
    _draw_hood_back(c, head_x, head_y)
    _draw_fur_collar(c, head_x, head_y)
    _draw_face_and_mask(c, head_x, head_y, p)
    _draw_hair_and_ear(c, head_x, head_y, p)
    _draw_arms(c, cx, torso_y, p)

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
