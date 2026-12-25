# -*- coding: utf-8 -*-
"""
actions - 红（Projekt Red）像素动画动作包

导出日常待机、循环步态与头像图标生成器；保持模块独立，不强依赖其他并行动作文件。
"""

from .locomotion import (
    generate_icon,
    generate_idle_frames,
    generate_walk_frames,
)

__all__ = [
    "generate_idle_frames",
    "generate_walk_frames",
    "generate_icon",
]
