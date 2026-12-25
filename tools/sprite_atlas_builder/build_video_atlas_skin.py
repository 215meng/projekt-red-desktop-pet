# -*- coding: utf-8 -*-
"""
build_video_atlas_skin.py - 5.X I2V 视频抽帧、绿幕抠图与空洞骑士风格逐帧图集打包管线

工作流：
1. 扫描 raw_assets/sporty_red/videos/ 下存在的动作视频（idle, walk, drag, fall, headpat）
2. 均匀重采样至目标 FPS（默认 20 FPS），并对循环动作自动搜索最佳首尾闭环切点
3. 自适应四角绿幕采样 + Flood-Fill 抠图 + 内部强绿洞剔除 + 强力边缘 Despill 去溢
4. 以 idle 中位高度为全局唯一尺标，跨动作锁死身高 (294px) 与接地线 (Y=427px)，
   并用躯干加权质心平滑消除横向漂移
5. 输出：
   - 标准桌宠皮肤包 skins/sporty_red/ (frames/<act>/frame_*.png, skin.json, icon.png)
   - 类空洞骑士透明 RGBA 精灵总览图集 scratch/sporty_red_atlas_<act>.png
   - 实时预览动图 scratch/sporty_red_preview_<act>.gif
"""

import argparse
import json
import math
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
VIDEOS_DIR = PROJECT_ROOT / "raw_assets" / "sporty_red" / "videos"
SKIN_OUT_DIR = PROJECT_ROOT / "skins" / "sporty_red"
SCRATCH_DIR = PROJECT_ROOT / "scratch"

ACTION_META: Dict[str, Dict] = {
    "idle": {"name": "元气待机呼吸", "type": "loop", "loop": True, "speed": 2, "desc": "20 FPS 平滑待机呼吸、眨眼与摇尾"},
    "walk": {"name": "校园轻快漫步", "type": "loop", "loop": True, "speed": 3, "desc": "20 FPS 欢快迈步与耳机轻晃"},
    "drag": {"name": "提溜悬空扑腾", "type": "loop", "loop": True, "speed": 2, "desc": "20 FPS 悬空轻蹬扑腾"},
    "fall": {"name": "半空跃落", "type": "loop", "loop": True, "speed": 2, "desc": "20 FPS 半空平衡飘落"},
    "headpat": {"name": "摸头幸福笑眼", "type": "once", "loop": False, "next": "idle", "speed": 2, "desc": "20 FPS 幸福笑眼与害羞红晕"},
}

VIDEO_EXTS = (".mp4", ".mov", ".webm", ".mkv", ".avi")


def _find_video(action_id: str) -> Optional[Path]:
    for ext in VIDEO_EXTS:
        p = VIDEOS_DIR / f"{action_id}{ext}"
        if p.exists():
            return p
    return None


def _extract_video_frames(video_path: Path, target_fps: int) -> List[np.ndarray]:
    """读取视频并按目标 FPS 原速抽帧，返回 RGB uint8 列表（不强行加速截断）。"""
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"无法打开视频文件: {video_path}")

    src_fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    raw_frames: List[np.ndarray] = []
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        raw_frames.append(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    cap.release()

    if not raw_frames:
        raise RuntimeError(f"视频为空: {video_path}")

    if abs(src_fps - target_fps) < 0.5:
        return raw_frames[:120]

    duration = len(raw_frames) / float(src_fps)
    out_count = max(4, min(120, int(round(duration * target_fps))))
    indices = np.linspace(0, len(raw_frames) - 1, out_count)
    return [raw_frames[int(round(i))] for i in indices]


def _find_best_loop_segment(frames: List[np.ndarray], target_fps: int) -> Tuple[int, int]:
    """
    若视频首尾天然闭环（L1 差 <= 7.0），保留完整周期 [0, n-1]（去重最后 1 帧）；
    否则在区间内搜索最佳闭环切点。
    """
    n = len(frames)
    min_len = int(round(target_fps * 2.0))
    if n <= min_len + 2:
        return 0, n

    grays = [cv2.resize(cv2.cvtColor(fr, cv2.COLOR_RGB2GRAY), (96, 128)).astype(np.float32) for fr in frames]
    natural_err = float(np.mean(np.abs(grays[0] - grays[-1])))
    if natural_err <= 7.0:
        return 0, n - 1

    best_s, best_e, best_err = 0, n, natural_err
    for s in range(0, n - min_len):
        for e in range(s + min_len, n):
            err = float(np.mean(np.abs(grays[s] - grays[e])))
            if err < best_err:
                best_err = err
                best_s, best_e = s, e
    return best_s, best_e


def _apply_loop_seam_blend(frames: List[Image.Image], blend_len: int = 2) -> List[Image.Image]:
    """对循环动作最后 blend_len 帧做极轻柔收口；若首尾原本已极度吻合则跳过保持原画锐利。"""
    n = len(frames)
    if n < blend_len * 4:
        return frames
    head_arr = np.array(frames[0], dtype=np.float32)
    tail_arr = np.array(frames[-1], dtype=np.float32)
    if float(np.mean(np.abs(head_arr - tail_arr))) <= 2.2:
        return frames
    out = [f.copy() for f in frames]
    for k in range(blend_len):
        idx = n - blend_len + k
        p = (k + 1) / float(blend_len + 1)
        w = 0.5 * (1.0 - math.cos(math.pi * p)) * 0.55
        cur = np.array(out[idx], dtype=np.float32)
        blended = np.clip(cur * (1.0 - w) + head_arr * w, 0, 255).astype(np.uint8)
        out[idx] = Image.fromarray(blended, mode="RGBA")
    return out


def _key_green_frame(rgb: np.ndarray) -> Image.Image:
    """对视频单帧执行自适应纯绿幕抠图与边缘 Despill 去溢，返回紧裁 RGBA。"""
    h, w = rgb.shape[:2]
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    hh, ss, vv = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]

    r = rgb[:, :, 0].astype(np.int16)
    g = rgb[:, :, 1].astype(np.int16)
    b = rgb[:, :, 2].astype(np.int16)
    green_dom = g - np.maximum(r, b)

    # 兼容视频编码压缩带来的轻微色偏
    outer_cand = ((hh >= 32) & (hh <= 90) & (ss >= 45) & (vv >= 45) & (green_dom > 18)).astype(np.uint8)
    strong_inner = ((hh >= 38) & (hh <= 84) & (ss >= 110) & (vv >= 90) & (green_dom > 55)).astype(np.uint8)

    bg_mask = np.zeros((h, w), dtype=np.uint8)
    n_lbl, labels = cv2.connectedComponents(outer_cand, connectivity=4)
    if n_lbl > 1:
        border = (
            set(labels[0, :].tolist())
            | set(labels[-1, :].tolist())
            | set(labels[:, 0].tolist())
            | set(labels[:, -1].tolist())
        )
        border.discard(0)
        if border:
            bg_mask = np.isin(labels, list(border)).astype(np.uint8)

    inner_clean = np.zeros_like(strong_inner)
    n_in, in_lbl, in_stats, _ = cv2.connectedComponentsWithStats(strong_inner, connectivity=8)
    for lbl in range(1, n_in):
        if int(in_stats[lbl, cv2.CC_STAT_AREA]) >= 6:
            inner_clean[in_lbl == lbl] = 1

    fg_mask = (~((bg_mask > 0) | (inner_clean > 0))).astype(np.uint8) * 255

    # 填补角色内部 < 20px 误穿孔
    inv_fg = (fg_mask == 0).astype(np.uint8)
    n_h, h_lbl, h_stats, _ = cv2.connectedComponentsWithStats(inv_fg, connectivity=4)
    for lbl in range(1, n_h):
        if int(h_stats[lbl, cv2.CC_STAT_AREA]) < 20:
            fg_mask[h_lbl == lbl] = 255

    # 仅保留面积 >= 35px 的前景主体连通域，清除视频边角杂点
    n_fg, fg_lbl, fg_stats, _ = cv2.connectedComponentsWithStats(fg_mask, connectivity=8)
    if n_fg > 1:
        clean_fg = np.zeros_like(fg_mask)
        for lbl in range(1, n_fg):
            if int(fg_stats[lbl, cv2.CC_STAT_AREA]) >= 35:
                clean_fg[fg_lbl == lbl] = 255
        fg_mask = clean_fg

    # 对边缘 3px 前景执行强力 Despill 压绿
    kernel = np.ones((3, 3), np.uint8)
    eroded = cv2.erode(fg_mask, kernel, iterations=2)
    edge_band = (fg_mask > 0) & (eroded == 0)
    out_rgb = rgb.copy()
    if np.any(edge_band):
        max_rb = np.maximum(r, b)
        out_rgb[:, :, 1] = np.where(edge_band, np.clip(np.minimum(g, max_rb + 3), 0, 255), g).astype(np.uint8)

    alpha_f = fg_mask.astype(np.float32) / 255.0
    blurred = cv2.GaussianBlur(alpha_f, (3, 3), sigmaX=0.55)
    final_alpha = np.where(eroded > 0, 1.0, np.where(fg_mask > 0, blurred, 0.0))
    alpha_u8 = np.clip(np.round(final_alpha * 255.0), 0, 255).astype(np.uint8)
    alpha_u8[alpha_u8 < 18] = 0

    rgba = Image.fromarray(np.dstack([out_rgb, alpha_u8]), mode="RGBA")
    return rgba


def _stable_anchor_x(rgba: Image.Image, bbox: Tuple[int, int, int, int]) -> float:
    """用角色底部 18% 双脚区域（不受甩尾影响）计算稳定水平锚点 X。"""
    l, t, r, b = bbox
    alpha = np.array(rgba.getchannel("A"), dtype=np.float32)
    y0 = max(t, b - max(10, int((b - t) * 0.18)))
    sub = alpha[y0:b, l:r]
    tot = float(np.sum(sub))
    if tot <= 1e-3:
        return (l + r) / 2.0
    xs = np.arange(l, r, dtype=np.float32)[None, :]
    return float(np.sum(sub * xs) / tot)


def _normalize_actions(
    raw_actions: Dict[str, List[Image.Image]],
    canvas_size: Tuple[int, int] = (360, 480),
    target_height: int = 294,
    ground_line_y: int = 427,
) -> Dict[str, List[Image.Image]]:
    """
    固定机位全局恒定坐标映射：
    整段动作共用唯一一套 (scale, offset_x, offset_y)，绝不逐帧裁切平移，
    彻底消除甩尾或眨眼引发的人物左右/上下抽搐。
    """
    cw, ch = canvas_size
    margin_x = 12
    margin_top = 12
    max_w = cw - 2 * margin_x
    max_h = ground_line_y - margin_top

    # 以 idle 中位身高作为全局唯一基准高度尺标
    idle_bboxes = [f.getbbox() for f in raw_actions["idle"] if f.getbbox() is not None]
    ref_h = float(np.median([b[3] - b[1] for b in idle_bboxes])) if idle_bboxes else float(target_height)

    placed: Dict[str, List[Image.Image]] = {}
    for act_name, full_frames in raw_actions.items():
        bboxes = [f.getbbox() for f in full_frames]
        valid = [(f, b) for f, b in zip(full_frames, bboxes) if b is not None]
        if not valid:
            placed[act_name] = [Image.new("RGBA", canvas_size, (0, 0, 0, 0)) for _ in full_frames]
            continue

        hs = [b[3] - b[1] for _, b in valid]
        bs = [b[3] for _, b in valid]
        med_h = float(np.median(hs))
        med_b = float(np.median(bs))
        anchor_cxs = [_stable_anchor_x(f, b) for f, b in valid]
        med_cx = float(np.median(anchor_cxs))

        # 联合包围盒（覆盖整段视频所有帧的最大活动范围）
        u_l = min(b[0] for _, b in valid)
        u_t = min(b[1] for _, b in valid)
        u_r = max(b[2] for _, b in valid)
        u_b = max(b[3] for _, b in valid)
        uw = max(1, u_r - u_l)
        uh = max(1, u_b - u_t)

        # 若跨动作视频分辨率不同（如 720p vs 1080p），按本动作中位身高归一化至 target_height=294px
        scale = target_height / (med_h if abs(med_h - ref_h) / max(1.0, ref_h) > 0.06 else ref_h)
        # 确保联合大框缩放到 360x480 后全帧四边绝对留白 >= 12px
        if uw * scale > max_w or uh * scale > max_h:
            scale = min(scale, max_w / uw, max_h / uh)

        # 计算该动作唯一恒定的画布摆放偏移 (ox, oy)
        ox = int(round(cw / 2.0 - med_cx * scale))
        ox = max(margin_x - int(math.floor(u_l * scale)), min(cw - margin_x - int(math.ceil(u_r * scale)), ox))
        target_bottom = 392 if act_name in ("drag", "fall") else ground_line_y
        oy = int(round(target_bottom - med_b * scale))
        oy = max(margin_top - int(math.floor(u_t * scale)), min(ch - 10 - int(math.ceil(u_b * scale)), oy))

        # 使用联合框一次裁出统一视口再缩放贴合，保证零像素相对漂移
        crop_w = int(round(uw * scale))
        crop_h = int(round(uh * scale))
        paste_x = ox + int(round(u_l * scale))
        paste_y = oy + int(round(u_t * scale))

        out_frames: List[Image.Image] = []
        for f in full_frames:
            sub = f.crop((u_l, u_t, u_r, u_b)).resize((crop_w, crop_h), Image.Resampling.LANCZOS)
            can = Image.new("RGBA", canvas_size, (0, 0, 0, 0))
            can.paste(sub, (paste_x, paste_y), sub)
            out_frames.append(can)
        placed[act_name] = out_frames

    return placed


def _export_hollow_knight_atlas_and_gif(act_name: str, frames: List[Image.Image], fps: int) -> None:
    """导出空洞骑士风格透明 RGBA 精灵总览图集 + 实时预览 GIF。"""
    if not frames:
        return
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    cw, ch = frames[0].size
    cols = min(8, len(frames))
    rows = int(math.ceil(len(frames) / float(cols)))

    # 1. 透明 RGBA 精灵总览图集 (类 CustomKnight Sheet)
    atlas = Image.new("RGBA", (cols * cw, rows * ch), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        ox = (i % cols) * cw
        oy = (i // cols) * ch
        atlas.paste(fr, (ox, oy), fr)
    atlas_path = SCRATCH_DIR / f"sporty_red_atlas_{act_name}.png"
    atlas.save(atlas_path)

    # 2. 深灰棋盘格带接地线预览 GIF（按真实 FPS 播放）
    gif_frames: List[Image.Image] = []
    tile = 20
    yy, xx = np.indices((ch, cw))
    checker = ((xx // tile) + (yy // tile)) % 2
    bg_arr = np.where(checker[:, :, None] == 0, 46, 62).astype(np.uint8)
    base_bg = Image.fromarray(np.repeat(bg_arr, 3, axis=2), mode="RGB").convert("RGBA")
    draw_line_bg = base_bg.copy()
    ImageDraw.Draw(draw_line_bg).line([(0, 427), (cw, 427)], fill=(255, 70, 70, 180), width=1)

    for fr in frames:
        comp = draw_line_bg.copy()
        comp.paste(fr, (0, 0), fr)
        gif_frames.append(comp.convert("P", palette=Image.Palette.ADAPTIVE))

    gif_path = SCRATCH_DIR / f"sporty_red_preview_{act_name}.gif"
    duration_ms = max(20, int(round(1000.0 / max(1, fps))))
    gif_frames[0].save(
        gif_path,
        save_all=True,
        append_images=gif_frames[1:],
        duration=duration_ms,
        loop=0,
        optimize=False,
    )
    print(f"  [Atlas & GIF] {atlas_path.name} | {gif_path.name} ({len(frames)}f @ {fps}FPS)")


def _make_tray_icon(idle_frame: Image.Image, out_path: Path) -> None:
    bbox = idle_frame.getbbox()
    if not bbox:
        idle_frame.resize((128, 128), Image.Resampling.LANCZOS).save(out_path)
        return
    l, t, r, b = bbox
    h, w = b - t, r - l
    head_h = int(round(h * 0.56))
    side = max(head_h, int(round(w * 0.92)))
    cx, cy = (l + r) // 2, t + head_h // 2
    half = int(round(side * 1.08)) // 2
    x0, y0 = max(0, cx - half), max(0, cy - half)
    x1, y1 = min(idle_frame.width, x0 + 2 * half), min(idle_frame.height, y0 + 2 * half)
    crop = idle_frame.crop((x0, y0, x1, y1))
    sq_s = max(crop.width, crop.height)
    sq = Image.new("RGBA", (sq_s, sq_s), (0, 0, 0, 0))
    sq.paste(crop, ((sq_s - crop.width) // 2, (sq_s - crop.height) // 2), crop)
    sq.resize((128, 128), Image.Resampling.LANCZOS).save(out_path)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Build sporty_red desktop pet skin from I2V green-screen videos")
    parser.add_argument("--fps", type=int, default=24, help="Target output FPS (6~30, default 24)")
    parser.add_argument("--action", type=str, default="", help="Optional single action filter for debugging")
    args = parser.parse_args(argv)

    fps = max(6, min(30, args.fps))
    idle_video = _find_video("idle")
    if idle_video is None:
        print(f"[ERROR] 未找到核心待机视频: {VIDEOS_DIR / 'idle.mp4'} (请先放置视频)")
        return 1

    raw_actions: Dict[str, List[Image.Image]] = {}
    targets = [args.action] if args.action else list(ACTION_META.keys())
    if "idle" not in targets:
        targets = ["idle"] + targets

    for act_id in targets:
        vpath = _find_video(act_id)
        if vpath is None:
            print(f"[SKIP] 暂未提供 {act_id} 视频，将由桌宠运行时优雅降级")
            continue
        print(f"[Extract & Key] {act_id} <- {vpath.name}")
        rgb_frames = _extract_video_frames(vpath, fps)
        if ACTION_META[act_id]["loop"]:
            s_idx, e_idx = _find_best_loop_segment(rgb_frames, fps)
            rgb_frames = rgb_frames[s_idx:e_idx]
            print(f"  [Loop Segment] [{s_idx}:{e_idx}] ({len(rgb_frames)} frames)")
        raw_actions[act_id] = [_key_green_frame(fr) for fr in rgb_frames]

    print("[Normalize] 全局身高锁死 (294px) 与接地线对齐 (Y=427px)...")
    placed_actions = _normalize_actions(raw_actions, canvas_size=(360, 480), target_height=294, ground_line_y=427)

    frames_root = SKIN_OUT_DIR / "frames"
    if frames_root.exists():
        shutil.rmtree(frames_root)
    frames_root.mkdir(parents=True, exist_ok=True)

    actions_manifest = {}
    for act_id, frames in placed_actions.items():
        if args.action and act_id != args.action:
            continue
        if ACTION_META[act_id]["loop"]:
            frames = _apply_loop_seam_blend(frames, blend_len=2)
        act_dir = frames_root / act_id
        act_dir.mkdir(parents=True, exist_ok=True)
        for idx, fr in enumerate(frames):
            fr.save(act_dir / f"frame_{idx:03d}.png")

        _export_hollow_knight_atlas_and_gif(act_id, frames, fps)

        meta = dict(ACTION_META[act_id])
        meta["frames_count"] = len(frames)
        meta["fps"] = fps
        meta["duration"] = round(len(frames) / float(fps), 3)
        actions_manifest[act_id] = meta

    _make_tray_icon(placed_actions["idle"][0], SKIN_OUT_DIR / "icon.png")

    manifest = {
        "name": "sporty_red",
        "title": "红 · 青春跃动 (潮流运动风)",
        "author": "215meng",
        "version": "5.0.0",
        "description": "5.0 首套全新皮肤：基于高清潮流运动风原画与 I2V 逐帧图集管线构建。",
        "source_type": "custom",
        "theme": "campus_street_sport",
        "native_facing": "right",
        "fps": fps,
        "width": 360,
        "height": 480,
        "anchor_y": 466,
        "ground_line_y": 427,
        "default_scale": 1.0,
        "actions": actions_manifest,
        "transitions": {},
        "context_dialogues": {
            "headpat": [
                "嗯……刚戴上耳机听歌，就被博士摸头了。",
                "摸摸头当作今天运动打卡的奖励吗？尾巴在摇了……",
            ],
            "dizzy": [
                "哇、连耳机都要被戳歪了，博士别一直戳啦！",
            ],
            "drag": [
                "哇！卫衣帽子后面被拎起来了——先放红下来！",
            ],
            "land": [
                "新运动鞋的缓震不错，稳稳落地。",
            ],
        },
        "dialogues": [
            "这套奶白卫衣很轻便，跑起来完全不束缚。",
            "耳机里正放着轻快的节奏，博士要一起散步吗？",
            "没有兜帽和面罩，吹风的时候耳朵凉凉的很舒服。",
            "尾巴今天也很蓬松，随时可以给博士摸摸。",
            "红的体能状态满分，陪博士熬夜也没问题。",
        ],
        "generation_meta": {
            "pipeline": "i2v_sprite_atlas_v5",
            "notes": "Hollow-Knight-style sprite atlas extracted from chroma-key I2V clips",
        },
    }

    (SKIN_OUT_DIR / "skin.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[DONE] 皮肤包已输出至: {SKIN_OUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
