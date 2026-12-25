# -*- coding: utf-8 -*-
"""
pixel_red_builder - 明日方舟「红 / Projekt Red」60x80 参数化像素底座包
"""

from .canvas import LOGICAL_HEIGHT, LOGICAL_WIDTH, SAFE_MARGIN, UPSCALE_FACTOR, PixelCanvas
from .palette import OUTLINE, PALETTE
from .rig import GROUND_LOGICAL_Y, PoseParams, render_pose, render_pose_upscaled

__all__ = [
    "GROUND_LOGICAL_Y",
    "LOGICAL_HEIGHT",
    "LOGICAL_WIDTH",
    "OUTLINE",
    "PALETTE",
    "PixelCanvas",
    "PoseParams",
    "SAFE_MARGIN",
    "UPSCALE_FACTOR",
    "render_pose",
    "render_pose_upscaled",
]
