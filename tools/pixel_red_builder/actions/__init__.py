# -*- coding: utf-8 -*-
"""
actions - 红（Projekt Red）像素动画动作包

完整导出 Tier-1、Tier-2、Tier-3 共 17 个动作生成器与头像图标生成器。
"""

from .companion import (
    generate_sit_frames,
    generate_sleep_frames,
    generate_trans_sit_frames,
    generate_trans_sleep_frames,
)
from .cute_extras import (
    generate_cuddle_tail_frames,
    generate_doze_off_frames,
    generate_edge_peek_frames,
    generate_yawn_stretch_frames,
)
from .interactions import (
    generate_drag_frames,
    generate_fall_frames,
    generate_headpat_frames,
    generate_land_frames,
)
from .locomotion import (
    generate_icon,
    generate_idle_frames,
    generate_walk_frames,
)
from .tactical_extras import (
    generate_alert_scout_frames,
    generate_dizzy_frames,
    generate_sharpen_knife_frames,
)

__all__ = [
    # Tier-1 (6)
    "generate_idle_frames",
    "generate_walk_frames",
    "generate_drag_frames",
    "generate_fall_frames",
    "generate_land_frames",
    "generate_headpat_frames",
    # Tier-2 (4)
    "generate_sit_frames",
    "generate_sleep_frames",
    "generate_trans_sit_frames",
    "generate_trans_sleep_frames",
    # Tier-3 (7)
    "generate_cuddle_tail_frames",
    "generate_sharpen_knife_frames",
    "generate_dizzy_frames",
    "generate_alert_scout_frames",
    "generate_yawn_stretch_frames",
    "generate_edge_peek_frames",
    "generate_doze_off_frames",
    # Icon
    "generate_icon",
]
