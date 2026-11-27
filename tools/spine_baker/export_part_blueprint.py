# -*- coding: utf-8 -*-
"""
export_part_blueprint.py - 5.X Spine 6 大服饰合体组件蓝图导出器

纯工程几何计算（不绘制任何衣服）：
1. 读取原皮 Spine 骨骼 Setup Pose（build_char_144_red.json / .atlas / .png）
2. 将 17 个服装/鞋袜/护腕 mesh 按真实渲染层序合体渲染到 3x2 共 6 个 512x512 高清格子中
3. 导出：
   - assembled_parts_template.png：纯亮绿幕 #00FF00 无文字版（供途径 1 谷歌模型 / 途径 2 外部 AI 垫图重绘）
   - assembled_parts_template_labeled.png：棋盘格 + 部位标注审阅版
   - blueprint_meta.json：每个子 mesh 的单元格坐标与 UV 三角形映射，供 Stage 2 像素级逆向 UV 投影回写
   - external_ai_guide.md：途径 2 外部生图 AI 完整指南与中英文 Prompt
"""

import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
BUILD_PET_DIR = PROJECT_ROOT / "tools" / "spine_baker" / "assets" / "build_pet"
TEMPLATE_OUT_DIR = PROJECT_ROOT / "raw_assets" / "sporty_red" / "templates"

CELL_W = 512
CELL_H = 512
COLS = 3
ROWS = 2

# 6 大完整服饰合体组件规格：(组名, 标注标题, 列, 行, 按渲染层序排列的 Spine slot 列表)
PART_GROUPS: List[Tuple[str, str, int, int, List[str]]] = [
    ("group_torso_skirt", "1. Torso & Skirt (F_Chest + F_Waist)", 0, 0, ["F_Chest", "F_Waist"]),
    ("group_jacket_front", "2. Jacket Front & Collar", 1, 0, ["F_L_Coat", "F_L_Collar", "F_R_Coat", "F_R_Collar", "F_Scarf"]),
    ("group_left_sleeve", "3. Left Sleeve (F_L_Arm + F_L_Forearm)", 2, 0, ["F_L_Arm", "F_L_Forearm"]),
    ("group_right_sleeve", "4. Right Sleeve (F_R_Arm + F_R_Forearm)", 0, 1, ["F_R_Arm", "F_R_Forearm"]),
    ("group_left_leg_shoe", "5. Left Leg & Shoe", 1, 1, ["F_L_Leg", "F_L_Calf", "F_L_Foot"]),
    ("group_right_leg_shoe", "6. Right Leg & Shoe", 2, 1, ["F_R_Leg", "F_R_Calf", "F_R_Foot"]),
]


def _parse_atlas(atlas_path: Path) -> Dict[str, Dict[str, str]]:
    lines = [l.rstrip("\r\n") for l in atlas_path.read_text(encoding="utf-8").splitlines()]
    regions: Dict[str, Dict[str, str]] = {}
    cur = None
    for line in lines:
        if not line.strip() or line.endswith(".png") or line.startswith(("size:", "format:", "filter:", "repeat:")):
            continue
        if not line.startswith("  "):
            cur = line.strip()
            regions[cur] = {}
        elif cur:
            k, v = line.strip().split(":", 1)
            regions[cur][k.strip()] = v.strip()
    return regions


def _compute_setup_world_transforms(bones_list: List[Dict[str, Any]]) -> Dict[str, Tuple[float, ...]]:
    bones = {b["name"]: b for b in bones_list}
    world: Dict[str, Tuple[float, ...]] = {}

    def get_world(name: str) -> Tuple[float, ...]:
        if name in world:
            return world[name]
        b = bones[name]
        lx = float(b.get("x", 0.0))
        ly = float(b.get("y", 0.0))
        rot = math.radians(float(b.get("rotation", 0.0)))
        sx = float(b.get("scaleX", 1.0))
        sy = float(b.get("scaleY", 1.0))
        la, lb = math.cos(rot) * sx, -math.sin(rot) * sy
        lc, ld = math.sin(rot) * sx, math.cos(rot) * sy
        parent = b.get("parent")
        if parent and parent in bones:
            pa, pb, px, pc, pd, py = get_world(parent)
            world[name] = (
                pa * la + pb * lc,
                pa * lb + pb * ld,
                pa * lx + pb * ly + px,
                pc * la + pd * lc,
                pc * lb + pd * ld,
                pc * lx + pd * ly + py,
            )
        else:
            world[name] = (la, lb, lx, lc, ld, ly)
        return world[name]

    for b in bones_list:
        get_world(b["name"])
    return world


def _get_mesh_world_points(
    att: Dict[str, Any],
    slot_bone: str,
    bones_list: List[Dict[str, Any]],
    world: Dict[str, Tuple[float, ...]],
) -> List[Tuple[float, float]]:
    verts = att["vertices"]
    uvs = att["uvs"]
    pts: List[Tuple[float, float]] = []
    if len(verts) == len(uvs):
        a, b, wx, c, d, wy = world[slot_bone]
        for i in range(0, len(verts), 2):
            vx, vy = float(verts[i]), float(verts[i + 1])
            pts.append((a * vx + b * vy + wx, c * vx + d * vy + wy))
    else:
        idx = 0
        while idx < len(verts):
            cnt = int(verts[idx])
            idx += 1
            px_s = 0.0
            py_s = 0.0
            for _ in range(cnt):
                bi = int(verts[idx])
                vx = float(verts[idx + 1])
                vy = float(verts[idx + 2])
                w = float(verts[idx + 3])
                idx += 4
                a, b, wx, c, d, wy = world[bones_list[bi]["name"]]
                px_s += (a * vx + b * vy + wx) * w
                py_s += (c * vx + d * vy + wy) * w
            pts.append((px_s, py_s))
    return pts


def _warp_triangle(
    src_img: np.ndarray,
    src_tri: List[Tuple[float, float]],
    dst_img: np.ndarray,
    dst_tri: List[Tuple[float, float]],
) -> None:
    r1 = cv2.boundingRect(np.float32([src_tri]))
    r2 = cv2.boundingRect(np.float32([dst_tri]))
    if r1[2] <= 0 or r1[3] <= 0 or r2[2] <= 0 or r2[3] <= 0:
        return
    s_rect = [(src_tri[i][0] - r1[0], src_tri[i][1] - r1[1]) for i in range(3)]
    d_rect = [(dst_tri[i][0] - r2[0], dst_tri[i][1] - r2[1]) for i in range(3)]

    sx0, sy0 = max(0, r1[0]), max(0, r1[1])
    sx1, sy1 = min(src_img.shape[1], r1[0] + r1[2]), min(src_img.shape[0], r1[1] + r1[3])
    if sx1 <= sx0 or sy1 <= sy0:
        return
    patch = np.zeros((r1[3], r1[2], 4), dtype=np.uint8)
    patch[sy0 - r1[1] : sy1 - r1[1], sx0 - r1[0] : sx1 - r1[0]] = src_img[sy0:sy1, sx0:sx1]

    mat = cv2.getAffineTransform(np.float32(s_rect), np.float32(d_rect))
    warped = cv2.warpAffine(patch, mat, (r2[2], r2[3]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_TRANSPARENT)

    mask = np.zeros((r2[3], r2[2]), dtype=np.uint8)
    cv2.fillConvexPoly(mask, np.int32(np.round(d_rect)), 255)

    h_dst, w_dst = dst_img.shape[:2]
    dx0, dy0 = max(0, r2[0]), max(0, r2[1])
    dx1, dy1 = min(w_dst, r2[0] + r2[2]), min(h_dst, r2[1] + r2[3])
    if dx1 <= dx0 or dy1 <= dy0:
        return

    wx0, wy0 = dx0 - r2[0], dy0 - r2[1]
    wx1, wy1 = wx0 + (dx1 - dx0), wy0 + (dy1 - dy0)
    w_crop = warped[wy0:wy1, wx0:wx1]
    m_crop = mask[wy0:wy1, wx0:wx1] > 0

    alpha = (w_crop[:, :, 3:4].astype(np.float32) / 255.0) * m_crop[:, :, None]
    dst_slice = dst_img[dy0:dy1, dx0:dx1]
    dst_slice[:, :, :3] = (w_crop[:, :, :3] * alpha + dst_slice[:, :, :3] * (1.0 - alpha)).astype(np.uint8)
    dst_slice[:, :, 3] = np.clip(w_crop[:, :, 3] * m_crop + dst_slice[:, :, 3] * (1.0 - alpha[:, :, 0]), 0, 255).astype(
        np.uint8
    )


def _write_external_ai_guide(out_path: Path) -> None:
    content = """# 途径 2：外部生图 AI 部件替换指南 (`sporty_red`)

若你希望使用外部生图工具（即梦 / 可灵 / Midjourney / Niji / Stable Diffusion / ComfyUI / Photoshop）生成或精修服装部件，只需遵循以下步骤：

## 1. 准备输入文件
- **结构模板图（必传垫图）**：`raw_assets/sporty_red/templates/assembled_parts_template.png`（1536×1024，3×2 格子，纯绿幕 `#00FF00`）
- **风格锚点参考图（推荐）**：`raw_assets/sporty_red/master_anchor.png`（红白运动夹克 + 藏青百褶裙 + 红杠白袜 + 慢跑鞋）
- **部位对照参考图（仅看图对照，勿直接垫图）**：`raw_assets/sporty_red/templates/assembled_parts_template_labeled.png`

## 2. 推荐英文 Prompt（可直接复制用于图生图 / ControlNet）

```text
Redraw ONLY the clothing and footwear in each of the 6 cells of assembled_parts_template.png into a youthful energetic Japanese high-school sporty athletic outfit matching master_anchor.png, in crisp 2D Arknights SD chibi anime cel-shaded game sprite style with clean dark outlines.
- Keep the EXACT position, angle, proportion, and silhouette alignment of every part inside its invisible 3x2 grid cell (do NOT move, resize, or merge cells):
  Top-Left: crisp white athletic t-shirt + dark navy pleated athletic skirt (with dark safety shorts underneath).
  Top-Center: open crimson-red & white cropped track jacket front panels + sporty collar (shorten the long coat hem cleanly into a waist-length cropped jacket).
  Top-Right: left crimson-red track jacket sleeve with double white stripes + white wristband.
  Bottom-Left: right crimson-red track jacket sleeve with double white stripes + white wristband.
  Bottom-Center: left leg with dark navy safety shorts edge, natural anime skin thigh/knee, white crew athletic socks with double red stripes, red-and-white running sneaker.
  Bottom-Right: right leg with dark navy safety shorts edge, natural anime skin thigh/knee, white crew athletic socks with double red stripes, red-and-white running sneaker.
- Background MUST remain completely flat uniform solid bright chroma-key green (#00FF00), NO grid lines, NO borders, NO text, NO shadows, NO head or face.
```

## 3. 放入替换文件
- **整张 6 格替换**：将生成图（建议纯绿幕或透明背景 PNG）保存为 `raw_assets/sporty_red/assembled_parts_override.png`
- **单件精细替换**：也可将任意单独修改好的部件保存至 `raw_assets/sporty_red/parts_override/<PartName>.png`（如 `F_Waist.png`、`F_R_Coat.png`）
"""
    out_path.write_text(content, encoding="utf-8")


def export_blueprint() -> int:
    json_path = BUILD_PET_DIR / "build_char_144_red.json"
    atlas_path = BUILD_PET_DIR / "build_char_144_red.atlas"
    png_path = BUILD_PET_DIR / "build_char_144_red.png"

    j = json.loads(json_path.read_text(encoding="utf-8"))
    regions = _parse_atlas(atlas_path)
    atlas_np = np.array(Image.open(png_path).convert("RGBA"))

    bones_list = j["bones"]
    world = _compute_setup_world_transforms(bones_list)
    slots_by_name = {s["name"]: s for s in j["slots"]}
    skin = j["skins"]["default"]

    TEMPLATE_OUT_DIR.mkdir(parents=True, exist_ok=True)
    sheet_w, sheet_h = COLS * CELL_W, ROWS * CELL_H

    # 纯绿幕 RGBA 与棋盘格审阅图
    green_canvas = Image.new("RGBA", (sheet_w, sheet_h), (0, 255, 0, 255))
    tile = 24
    yy, xx = np.indices((sheet_h, sheet_w))
    checker = ((xx // tile) + (yy // tile)) % 2
    bg_arr = np.where(checker[:, :, None] == 0, 48, 64).astype(np.uint8)
    labeled_canvas = Image.fromarray(np.repeat(bg_arr, 3, axis=2), mode="RGB").convert("RGBA")
    draw = ImageDraw.Draw(labeled_canvas)

    blueprint_meta: Dict[str, Any] = {
        "sheet_size": [sheet_w, sheet_h],
        "cell_size": [CELL_W, CELL_H],
        "cols": COLS,
        "rows": ROWS,
        "groups": {},
    }

    for group_id, title, col, row, slot_names in PART_GROUPS:
        # 1. 汇总该组全部活跃顶点以确定居中缩放
        all_pts: List[Tuple[float, float]] = []
        slot_world_pts: Dict[str, List[Tuple[float, float]]] = {}
        for sn in slot_names:
            slot_obj = slots_by_name[sn]
            att = skin[sn][sn]
            w_pts = _get_mesh_world_points(att, slot_obj["bone"], bones_list, world)
            slot_world_pts[sn] = w_pts
            all_pts.extend(w_pts)

        xs = [p[0] for p in all_pts]
        ys = [p[1] for p in all_pts]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        bw = max(1e-3, max_x - min_x)
        bh = max(1e-3, max_y - min_y)

        # 控制在 380x380 内，四边各留约 66px 充裕净空
        cell_scale = min(380.0 / bw, 380.0 / bh)
        cx_world = (min_x + max_x) / 2.0
        cy_world = (min_y + max_y) / 2.0

        cell_rgba = np.zeros((CELL_H, CELL_W, 4), dtype=np.uint8)
        sub_meshes_meta: Dict[str, Any] = {}

        for sn in slot_names:
            att = skin[sn][sn]
            rinfo = regions[sn]
            rx, ry = [int(v) for v in rinfo["xy"].split(",")]
            rw, rh = [int(v) for v in rinfo["size"].split(",")]
            rot = rinfo.get("rotate", "false").lower() == "true"
            cw, ch = (rh, rw) if rot else (rw, rh)
            part_np = atlas_np[ry : ry + ch, rx : rx + cw]
            if rot:
                part_np = np.rot90(part_np, k=-1)
            ph, pw = part_np.shape[:2]

            uvs = att["uvs"]
            tris = att["triangles"]
            w_pts = slot_world_pts[sn]
            # Spine Y 朝上，图像 Y 朝下
            cell_pts = [
                (
                    CELL_W / 2.0 + (wx - cx_world) * cell_scale,
                    CELL_H / 2.0 - (wy - cy_world) * cell_scale,
                )
                for wx, wy in w_pts
            ]
            uv_pts = [(uvs[i] * pw, uvs[i + 1] * ph) for i in range(0, len(uvs), 2)]

            for t in range(0, len(tris), 3):
                i0, i1, i2 = tris[t], tris[t + 1], tris[t + 2]
                _warp_triangle(part_np, [uv_pts[i0], uv_pts[i1], uv_pts[i2]], cell_rgba, [cell_pts[i0], cell_pts[i1], cell_pts[i2]])

            sub_meshes_meta[sn] = {
                "orig_size": [pw, ph],
                "rotate": rot,
                "cell_pts": [[round(p[0], 3), round(p[1], 3)] for p in cell_pts],
                "uvs": uvs,
                "triangles": tris,
            }

        cell_img = Image.fromarray(cell_rgba, mode="RGBA")
        ox, oy = col * CELL_W, row * CELL_H
        green_canvas.paste(cell_img, (ox, oy), cell_img)
        labeled_canvas.paste(cell_img, (ox, oy), cell_img)

        draw.rectangle([ox, oy, ox + CELL_W - 1, oy + CELL_H - 1], outline=(140, 140, 160, 220), width=2)
        draw.text((ox + 14, oy + 12), title, fill=(255, 235, 130, 255))

        blueprint_meta["groups"][group_id] = {
            "title": title,
            "col": col,
            "row": row,
            "offset": [ox, oy],
            "cell_scale": round(cell_scale, 4),
            "slots": sub_meshes_meta,
        }

    green_path = TEMPLATE_OUT_DIR / "assembled_parts_template.png"
    labeled_path = TEMPLATE_OUT_DIR / "assembled_parts_template_labeled.png"
    meta_path = TEMPLATE_OUT_DIR / "blueprint_meta.json"
    guide_path = TEMPLATE_OUT_DIR / "external_ai_guide.md"

    green_canvas.convert("RGB").save(green_path)
    labeled_canvas.save(labeled_path)
    meta_path.write_text(json.dumps(blueprint_meta, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_external_ai_guide(guide_path)

    print(f"[OK] Pure green template : {green_path}")
    print(f"[OK] Labeled review sheet: {labeled_path}")
    print(f"[OK] Blueprint metadata  : {meta_path}")
    print(f"[OK] External AI guide   : {guide_path}")
    return 0


if __name__ == "__main__":
    sys.exit(export_blueprint())
