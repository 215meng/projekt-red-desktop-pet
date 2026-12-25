# -*- coding: utf-8 -*-
"""
palette.py - 明日方舟「红 / Projekt Red」原皮像素艺术色板

所有颜色均以 (R, G, B, A) 四元组表示，按明暗阶梯（light / mid / dark / deep）
组织，提取自原皮立绘与 Spine 帧并针对 60x80 逻辑像素可读性做了轻微对比度强化。
"""

from typing import Dict, Tuple

RGBA = Tuple[int, int, int, int]

# 透明与全局 1px 外轮廓描边（深棕黑，避免纯黑死硬感）
TRANSPARENT: RGBA = (0, 0, 0, 0)
OUTLINE: RGBA = (31, 24, 27, 255)  # #1F181B

# 深红兜帽与风衣主色系
RED_HIGHLIGHT: RGBA = (196, 58, 72, 255)   # #C43A48 亮红高光
RED_MID: RGBA = (161, 43, 58, 255)         # #A12B3A 原皮深红主色
RED_DARK: RGBA = (118, 28, 40, 255)        # #761C28 暗红阴影
RED_DEEP: RGBA = (74, 22, 31, 255)         # #4A161F 兜帽内衬/极暗红

# 兜帽白色侧标
MARK_WHITE: RGBA = (242, 236, 232, 255)    # #F2ECE8 暖白主标
MARK_SHADOW: RGBA = (206, 194, 190, 255)   # #CEC2BE 侧标暗部

# 暖棕金毛领
FUR_HIGHLIGHT: RGBA = (224, 192, 126, 255) # #E0C07E 毛领亮金
FUR_MID: RGBA = (190, 152, 92, 255)        # #BE985C 毛领暖棕金
FUR_DARK: RGBA = (144, 106, 66, 255)       # #906A42 毛领中暗
FUR_DEEP: RGBA = (98, 70, 46, 255)         # #62462E 毛领根部深棕

# 银灰短发与大狼尾
HAIR_HIGHLIGHT: RGBA = (234, 236, 240, 255) # #EAECE0 银白高光
HAIR_LIGHT: RGBA = (204, 206, 212, 255)     # #CCCED4 亮银灰
HAIR_MID: RGBA = (162, 166, 174, 255)       # #A2A6AE 中银灰
HAIR_DARK: RGBA = (116, 120, 128, 255)      # #747880 暗灰阴影
HAIR_DEEP: RGBA = (74, 76, 84, 255)         # #4A4C54 深灰发尾/耳尖

# 狼耳专用
EAR_INNER: RGBA = (212, 204, 206, 255)     # #D4CCCE 耳内浅灰粉
EAR_MID: RGBA = (150, 152, 158, 255)       # #96989E 耳廓中灰
EAR_DARK: RGBA = (78, 78, 84, 255)         # #4E4E54 耳尖与外缘深灰

# 肌肤与红晕
SKIN_LIGHT: RGBA = (255, 238, 218, 255)    # #FFEEDA 亮肤色
SKIN_MID: RGBA = (246, 218, 192, 255)      # #F6DAC0 皮肤阴影
SKIN_SHADOW: RGBA = (218, 182, 156, 255)   # #DAB69C 刘海投影
BLUSH_PINK: RGBA = (242, 148, 150, 255)    # #F29496 腮红

# 淡琥珀金瞳
EYE_LASH: RGBA = (36, 28, 30, 255)         # #241C1E 睫毛与上眼线
EYE_WHITE: RGBA = (250, 248, 244, 255)     # #FAF8F4 眼白与高光
EYE_GOLD_BRIGHT: RGBA = (246, 238, 172, 255) # #F6EEAC 淡琥珀亮金
EYE_GOLD_MID: RGBA = (206, 186, 108, 255)  # #CEBA6C 琥珀中金
EYE_GOLD_DARK: RGBA = (116, 98, 56, 255)   # #746238 瞳孔上部深琥珀

# 黑色战术呼吸面罩与金属件
MASK_DARK: RGBA = (40, 36, 40, 255)        # #282428 面罩主黑
MASK_MID: RGBA = (78, 74, 78, 255)         # #4E4A4E 呼吸阀灰
MASK_METAL: RGBA = (138, 134, 138, 255)    # #8A868A 呼吸阀高光

# 灰褐内搭短裙/上衣
TUNIC_LIGHT: RGBA = (146, 138, 136, 255)   # #928A88 灰褐亮部
TUNIC_MID: RGBA = (114, 106, 106, 255)     # #726A6A 灰褐主色
TUNIC_DARK: RGBA = (78, 72, 74, 255)       # #4E484A 褶皱深灰褐

# 黑短裤、护具与绑带靴
DARK_CLOTH: RGBA = (54, 52, 58, 255)       # #36343A 黑短裤/战术贴片
BOOT_DARK: RGBA = (34, 32, 36, 255)        # #222024 靴身深黑
BOOT_MID: RGBA = (62, 58, 66, 255)         # #3E3A42 靴头高光灰黑
BOOT_LACE: RGBA = (158, 44, 58, 255)       # #9E2C3A 靴面深红绑带
STRAP_TAN: RGBA = (176, 120, 62, 255)      # #B0783E 袖口战术包/扣带棕金
STRAP_DARK: RGBA = (114, 74, 38, 255)      # #724A26 扣带暗部

# 睡眠气泡特效
BUBBLE_FILL: RGBA = (176, 224, 248, 255)      # #B0E0F8 柔和浅蓝气泡底色
BUBBLE_EDGE: RGBA = (92, 148, 198, 255)       # #5C94C6 气泡外缘蓝
BUBBLE_HIGHLIGHT: RGBA = (242, 250, 255, 255) # #F2FAFF 气泡晶莹高光

# 匕首与磨刀石
BLADE_DARK: RGBA = (98, 108, 122, 255)        # #626C7A 刀背冷钢暗灰
BLADE_MID: RGBA = (164, 174, 188, 255)        # #A4AEBC 刀身中银钢
BLADE_LIGHT: RGBA = (224, 232, 240, 255)      # #E0E8F0 刀刃亮银钢
GLINT_WHITE: RGBA = (252, 254, 255, 255)      # #FCFEFF 寒芒纯白闪光
STONE_DARK: RGBA = (78, 76, 82, 255)          # #4E4C52 磨刀石暗面
STONE_MID: RGBA = (122, 118, 124, 255)        # #7A767C 磨刀石主灰

# 晕眩金星、警惕感叹号与哈欠泪珠
STAR_GOLD: RGBA = (244, 198, 66, 255)         # #F4C642 金黄小星
STAR_LIGHT: RGBA = (255, 246, 178, 255)       # #FFF6B2 金星高光
ALERT_RED: RGBA = (232, 46, 58, 255)          # #E82E3A 醒目深红感叹号
TEAR_BLUE: RGBA = (152, 214, 250, 255)        # #98D6FA 眼角浅蓝晶莹泪珠

# 统一色板字典（供外部工具或动画器按名取色）
PALETTE: Dict[str, RGBA] = {
    "transparent": TRANSPARENT,
    "outline": OUTLINE,
    "red_highlight": RED_HIGHLIGHT,
    "red_mid": RED_MID,
    "red_dark": RED_DARK,
    "red_deep": RED_DEEP,
    "mark_white": MARK_WHITE,
    "mark_shadow": MARK_SHADOW,
    "fur_highlight": FUR_HIGHLIGHT,
    "fur_mid": FUR_MID,
    "fur_dark": FUR_DARK,
    "fur_deep": FUR_DEEP,
    "hair_highlight": HAIR_HIGHLIGHT,
    "hair_light": HAIR_LIGHT,
    "hair_mid": HAIR_MID,
    "hair_dark": HAIR_DARK,
    "hair_deep": HAIR_DEEP,
    "ear_inner": EAR_INNER,
    "ear_mid": EAR_MID,
    "ear_dark": EAR_DARK,
    "skin_light": SKIN_LIGHT,
    "skin_mid": SKIN_MID,
    "skin_shadow": SKIN_SHADOW,
    "blush_pink": BLUSH_PINK,
    "eye_lash": EYE_LASH,
    "eye_white": EYE_WHITE,
    "eye_gold_bright": EYE_GOLD_BRIGHT,
    "eye_gold_mid": EYE_GOLD_MID,
    "eye_gold_dark": EYE_GOLD_DARK,
    "mask_dark": MASK_DARK,
    "mask_mid": MASK_MID,
    "mask_metal": MASK_METAL,
    "tunic_light": TUNIC_LIGHT,
    "tunic_mid": TUNIC_MID,
    "tunic_dark": TUNIC_DARK,
    "dark_cloth": DARK_CLOTH,
    "boot_dark": BOOT_DARK,
    "boot_mid": BOOT_MID,
    "boot_lace": BOOT_LACE,
    "strap_tan": STRAP_TAN,
    "strap_dark": STRAP_DARK,
    "bubble_fill": BUBBLE_FILL,
    "bubble_edge": BUBBLE_EDGE,
    "bubble_highlight": BUBBLE_HIGHLIGHT,
    "blade_dark": BLADE_DARK,
    "blade_mid": BLADE_MID,
    "blade_light": BLADE_LIGHT,
    "glint_white": GLINT_WHITE,
    "stone_dark": STONE_DARK,
    "stone_mid": STONE_MID,
    "star_gold": STAR_GOLD,
    "star_light": STAR_LIGHT,
    "alert_red": ALERT_RED,
    "tear_blue": TEAR_BLUE,
}
