# -*- coding: utf-8 -*-
"""
canvas.py - 60x80 逻辑像素画布、基础像素图元、自动 1px 描边与 6x 最近邻放大
"""

from typing import Iterable, List, Optional, Sequence, Tuple

from PIL import Image

from .palette import OUTLINE, RGBA, TRANSPARENT

LOGICAL_WIDTH = 60
LOGICAL_HEIGHT = 80
UPSCALE_FACTOR = 6
SAFE_MARGIN = 2  # 逻辑像素安全留白：x in [2, 57], y in [2, 77]


class PixelCanvas:
    """60x80 RGBA 逻辑像素画布，提供像素精确绘制、1px 外轮廓描边与整数倍放大。"""

    def __init__(
        self,
        width: int = LOGICAL_WIDTH,
        height: int = LOGICAL_HEIGHT,
        safe_margin: int = SAFE_MARGIN,
    ) -> None:
        self.width = width
        self.height = height
        self.safe_margin = safe_margin
        self._pixels: List[List[RGBA]] = [
            [TRANSPARENT for _ in range(width)] for _ in range(height)
        ]

    def _in_bounds(self, x: int, y: int, respect_margin: bool = False) -> bool:
        if respect_margin:
            m = self.safe_margin
            return m <= x < self.width - m and m <= y < self.height - m
        return 0 <= x < self.width and 0 <= y < self.height

    def set_px(self, x: int, y: int, color: RGBA, respect_margin: bool = False) -> None:
        """写入单个像素（支持透明度忽略，alpha==0 时不覆盖已有像素）。"""
        ix = int(round(x))
        iy = int(round(y))
        if color[3] == 0:
            return
        if self._in_bounds(ix, iy, respect_margin=respect_margin):
            self._pixels[iy][ix] = color

    def clear_px(self, x: int, y: int) -> None:
        """清除单个像素为全透明。"""
        ix = int(round(x))
        iy = int(round(y))
        if self._in_bounds(ix, iy):
            self._pixels[iy][ix] = TRANSPARENT

    def get_px(self, x: int, y: int) -> RGBA:
        ix = int(round(x))
        iy = int(round(y))
        if self._in_bounds(ix, iy):
            return self._pixels[iy][ix]
        return TRANSPARENT

    def line(
        self,
        x0: int,
        y0: int,
        x1: int,
        y1: int,
        color: RGBA,
        thickness: int = 1,
    ) -> None:
        """Bresenham 整数像素直线。"""
        ix0, iy0 = int(round(x0)), int(round(y0))
        ix1, iy1 = int(round(x1)), int(round(y1))
        dx = abs(ix1 - ix0)
        dy = -abs(iy1 - iy0)
        sx = 1 if ix0 < ix1 else -1
        sy = 1 if iy0 < iy1 else -1
        err = dx + dy
        half = max(0, thickness // 2)
        while True:
            if thickness <= 1:
                self.set_px(ix0, iy0, color)
            else:
                for oy in range(-half, half + 1):
                    for ox in range(-half, half + 1):
                        if ox * ox + oy * oy <= half * half + 1:
                            self.set_px(ix0 + ox, iy0 + oy, color)
            if ix0 == ix1 and iy0 == iy1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                ix0 += sx
            if e2 <= dx:
                err += dx
                iy0 += sy

    def rect(
        self,
        x: int,
        y: int,
        w: int,
        h: int,
        color: RGBA,
        filled: bool = True,
    ) -> None:
        """绘制像素矩形（x, y 为左上角，w, h 为宽高）。"""
        ix, iy = int(round(x)), int(round(y))
        iw, ih = int(round(w)), int(round(h))
        if iw <= 0 or ih <= 0:
            return
        if filled:
            for py in range(iy, iy + ih):
                for px in range(ix, ix + iw):
                    self.set_px(px, py, color)
        else:
            for px in range(ix, ix + iw):
                self.set_px(px, iy, color)
                self.set_px(px, iy + ih - 1, color)
            for py in range(iy, iy + ih):
                self.set_px(ix, py, color)
                self.set_px(ix + iw - 1, py, color)

    def ellipse(
        self,
        cx: float,
        cy: float,
        rx: float,
        ry: float,
        color: RGBA,
        filled: bool = True,
    ) -> None:
        """绘制实心或空心像素椭圆。"""
        if rx <= 0 or ry <= 0:
            self.set_px(int(round(cx)), int(round(cy)), color)
            return
        x_min = int(cx - rx - 1)
        x_max = int(cx + rx + 1)
        y_min = int(cy - ry - 1)
        y_max = int(cy + ry + 1)
        rx2 = rx * rx
        ry2 = ry * ry
        for py in range(y_min, y_max + 1):
            dy = py - cy
            dy_term = (dy * dy) / ry2
            for px in range(x_min, x_max + 1):
                dx = px - cx
                val = (dx * dx) / rx2 + dy_term
                if filled:
                    if val <= 1.05:
                        self.set_px(px, py, color)
                else:
                    if 0.72 <= val <= 1.12:
                        self.set_px(px, py, color)

    def polygon(
        self,
        points: Sequence[Tuple[float, float]],
        color: RGBA,
        filled: bool = True,
    ) -> None:
        """绘制多边形（扫描线填充或边线）。"""
        n = len(points)
        if n < 2:
            return
        if not filled or n == 2:
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                self.line(int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1)), color)
            return

        ys = [p[1] for p in points]
        y_min = int(min(ys)) - 1
        y_max = int(max(ys)) + 1
        for py in range(y_min, y_max + 1):
            scan_y = py + 0.05
            nodes: List[float] = []
            j = n - 1
            for i in range(n):
                xi, yi = points[i]
                xj, yj = points[j]
                if (yi < scan_y <= yj) or (yj < scan_y <= yi):
                    if yj != yi:
                        nodes.append(xi + (scan_y - yi) * (xj - xi) / (yj - yi))
                j = i
            nodes.sort()
            for k in range(0, len(nodes) - 1, 2):
                x_start = int(round(nodes[k]))
                x_end = int(round(nodes[k + 1]))
                for px in range(x_start, x_end + 1):
                    self.set_px(px, py, color)
        # 补画边界确保尖角清晰不缺像素
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            self.line(int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1)), color)

    def draw_pattern(
        self,
        x: int,
        y: int,
        rows: Iterable[str],
        legend: dict,
    ) -> None:
        """按字符矩阵绘制局部像素图案，空格或 '.' 表示跳过。"""
        ix, iy = int(round(x)), int(round(y))
        for r_idx, row in enumerate(rows):
            for c_idx, ch in enumerate(row):
                if ch in (" ", "."):
                    continue
                color = legend.get(ch)
                if color is not None:
                    self.set_px(ix + c_idx, iy + r_idx, color)

    def blit_offset(self, other: "PixelCanvas", dx: int = 0, dy: int = 0) -> None:
        """将另一画布的非透明像素按偏移量 (dx, dy) 叠加到当前画布。"""
        idx, idy = int(round(dx)), int(round(dy))
        for y in range(other.height):
            row = other._pixels[y]
            ny = y + idy
            if not (0 <= ny < self.height):
                continue
            for x in range(other.width):
                px = row[x]
                if px[3] > 0:
                    nx = x + idx
                    if 0 <= nx < self.width:
                        self._pixels[ny][nx] = px

    def apply_outline(
        self,
        color: RGBA = OUTLINE,
        clamp_safe_bounds: bool = True,
    ) -> None:
        """为所有非透明像素的 4 邻域透明格自动添加 1px 外轮廓描边。"""
        m = self.safe_margin if clamp_safe_bounds else 0
        x_lo, x_hi = m, self.width - m
        y_lo, y_hi = m, self.height - m

        outline_coords: List[Tuple[int, int]] = []
        for y in range(y_lo, y_hi):
            for x in range(x_lo, x_hi):
                if self._pixels[y][x][3] > 0:
                    continue
                has_neighbor = False
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < self.width and 0 <= ny < self.height:
                        if self._pixels[ny][nx][3] > 0:
                            has_neighbor = True
                            break
                if has_neighbor:
                    outline_coords.append((x, y))

        for x, y in outline_coords:
            self._pixels[y][x] = color

    def clamp_to_safe_bounds(self) -> None:
        """清除越出安全留白区 [margin, W-margin-1] x [margin, H-margin-1] 的像素。"""
        m = self.safe_margin
        for y in range(self.height):
            for x in range(self.width):
                if x < m or x >= self.width - m or y < m or y >= self.height - m:
                    self._pixels[y][x] = TRANSPARENT

    def get_bbox(self) -> Optional[Tuple[int, int, int, int]]:
        """返回逻辑画布非透明像素包围盒 (left, top, right_exclusive, bottom_exclusive)。"""
        min_x, min_y = self.width, self.height
        max_x, max_y = -1, -1
        for y in range(self.height):
            row = self._pixels[y]
            for x in range(self.width):
                if row[x][3] > 0:
                    if x < min_x:
                        min_x = x
                    if x > max_x:
                        max_x = x
                    if y < min_y:
                        min_y = y
                    if y > max_y:
                        max_y = y
        if max_x < min_x:
            return None
        return (min_x, min_y, max_x + 1, max_y + 1)

    def to_image(self) -> Image.Image:
        """导出逻辑分辨率 RGBA Image（默认 60x80）。"""
        img = Image.new("RGBA", (self.width, self.height), TRANSPARENT)
        flat: List[RGBA] = []
        for row in self._pixels:
            flat.extend(row)
        img.putdata(flat)
        return img

    def upscale(self, scale: int = UPSCALE_FACTOR) -> Image.Image:
        """使用 Image.NEAREST 进行整数倍无损放大（默认 6x -> 360x480）。"""
        base = self.to_image()
        return base.resize((self.width * scale, self.height * scale), Image.NEAREST)
