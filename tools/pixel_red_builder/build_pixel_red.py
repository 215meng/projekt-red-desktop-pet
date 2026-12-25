# -*- coding: utf-8 -*-
"""
build_pixel_red.py - 明日方舟「红 / Projekt Red」像素经典版皮肤打包与预览生成脚本

用法:
    python tools/pixel_red_builder/build_pixel_red.py
    python tools/pixel_red_builder/build_pixel_red.py --output-dir skins/pixel_red --preview-dir scratch/pixel_red_preview
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.pixel_red_builder.actions import (
    generate_alert_scout_frames,
    generate_cuddle_tail_frames,
    generate_dizzy_frames,
    generate_doze_off_frames,
    generate_drag_frames,
    generate_edge_peek_frames,
    generate_fall_frames,
    generate_headpat_frames,
    generate_icon,
    generate_idle_frames,
    generate_land_frames,
    generate_sharpen_knife_frames,
    generate_sit_frames,
    generate_sleep_frames,
    generate_trans_sit_frames,
    generate_trans_sleep_frames,
    generate_walk_frames,
    generate_yawn_stretch_frames,
)

SKIN_WIDTH = 360
SKIN_HEIGHT = 480
SKIN_FPS = 12
ANCHOR_Y = 466
GROUND_LINE_Y = 432

NEW_11_ACTION_IDS = (
    "sit",
    "sleep",
    "trans_sit",
    "trans_sleep",
    "cuddle_tail",
    "sharpen_knife",
    "dizzy",
    "alert_scout",
    "yawn_stretch",
    "edge_peek",
    "doze_off",
)

# 全量 17 动作有序清单: (action_id, generator, manifest_meta)
ACTION_SPECS: List[Tuple[str, Callable[[], List[Image.Image]], Dict]] = [
    # --- Tier-1 (6 动作，保持原名/类型/帧率/speed) ---
    (
        "idle",
        generate_idle_frames,
        {
            "name": "待机呼吸",
            "type": "loop",
            "duration": 2.0,
            "frames_count": 24,
            "fps": SKIN_FPS,
            "loop": True,
            "desc": "柔和呼吸起伏、自然眨眼、狼耳轻抖与四节大狼尾正弦波浪摇摆",
        },
    ),
    (
        "walk",
        generate_walk_frames,
        {
            "name": "循环漫步",
            "type": "loop",
            "duration": 1.333,
            "frames_count": 16,
            "fps": SKIN_FPS,
            "loop": True,
            "speed": 3,
            "desc": "四拍闭环轻快步态，重心柔和起伏、风衣飘带微扬、狼尾惯性跟随",
        },
    ),
    (
        "drag",
        generate_drag_frames,
        {
            "name": "提溜悬空",
            "type": "loop",
            "duration": 1.0,
            "frames_count": 12,
            "fps": SKIN_FPS,
            "loop": True,
            "desc": "后颈提溜悬空，双耳与大尾自然垂摆，双脚半空轻蹬",
        },
    ),
    (
        "fall",
        generate_fall_frames,
        {
            "name": "半空飘落",
            "type": "loop",
            "duration": 1.0,
            "frames_count": 12,
            "fps": SKIN_FPS,
            "loop": True,
            "desc": "半空自由落体，双臂微张平衡，风衣与尾巴受气流上扬",
        },
    ),
    (
        "land",
        generate_land_frames,
        {
            "name": "触地缓冲",
            "type": "once",
            "duration": 0.833,
            "frames_count": 10,
            "fps": SKIN_FPS,
            "loop": False,
            "desc": "承接落体屈膝受力缓冲，末帧无缝对齐默认站姿接地线",
        },
    ),
    (
        "headpat",
        generate_headpat_frames,
        {
            "name": "摸头反应",
            "type": "once",
            "duration": 1.5,
            "frames_count": 18,
            "fps": SKIN_FPS,
            "loop": False,
            "desc": "月牙笑眼配双颊像素红晕，轻柔迎合抖耳并高频摇尾",
        },
    ),
    # --- Tier-2 (4 动作) ---
    (
        "sit",
        generate_sit_frames,
        {
            "name": "陪伴静坐",
            "type": "loop",
            "duration": 2.0,
            "frames_count": 24,
            "fps": SKIN_FPS,
            "loop": True,
            "desc": "稳坐地面柔和呼吸、自然眨眼与贴地大狼尾行波轻晃",
        },
    ),
    (
        "sleep",
        generate_sleep_frames,
        {
            "name": "蜷睡小憩",
            "type": "loop",
            "duration": 2.0,
            "frames_count": 24,
            "fps": SKIN_FPS,
            "loop": True,
            "desc": "贴地蜷睡呼吸起伏，大狼尾轻晃与嘴角睡眠气泡同频缩放",
        },
    ),
    (
        "trans_sit",
        generate_trans_sit_frames,
        {
            "name": "坐下过渡",
            "type": "transition",
            "duration": 1.0,
            "frames_count": 12,
            "fps": SKIN_FPS,
            "loop": False,
            "desc": "由默认站姿平滑缓入缓出坐下，末帧精准对齐 sit[0]",
        },
    ),
    (
        "trans_sleep",
        generate_trans_sleep_frames,
        {
            "name": "入睡过渡",
            "type": "transition",
            "duration": 1.0,
            "frames_count": 12,
            "fps": SKIN_FPS,
            "loop": False,
            "desc": "由坐姿平滑俯身蜷卧至贴地睡姿，末帧精准对齐 sleep[0]",
        },
    ),
    # --- Tier-3 (7 动作) ---
    (
        "cuddle_tail",
        generate_cuddle_tail_frames,
        {
            "name": "抱尾轻蹭",
            "type": "loop",
            "duration": 2.0,
            "frames_count": 24,
            "fps": SKIN_FPS,
            "loop": True,
            "desc": "坐姿环抱前置蓬松大狼尾，开心笑眼配红晕轻柔蹭尾",
        },
    ),
    (
        "sharpen_knife",
        generate_sharpen_knife_frames,
        {
            "name": "磨刀备战",
            "type": "loop",
            "duration": 1.667,
            "frames_count": 20,
            "fps": SKIN_FPS,
            "loop": True,
            "desc": "磨刀石往复打磨短匕首，中段绽放十字像素寒芒",
        },
    ),
    (
        "dizzy",
        generate_dizzy_frames,
        {
            "name": "晕眩失神",
            "type": "once",
            "duration": 1.167,
            "frames_count": 14,
            "fps": SKIN_FPS,
            "loop": False,
            "desc": "小退半步微晃防备，叉旋眼配头顶旋转金星后渐稳",
        },
    ),
    (
        "alert_scout",
        generate_alert_scout_frames,
        {
            "name": "警戒侦察",
            "type": "once",
            "duration": 1.5,
            "frames_count": 18,
            "fps": SKIN_FPS,
            "loop": False,
            "desc": "下伏警戒闪现红感叹号，双耳直竖左右侦察后起身回稳",
        },
    ),
    (
        "yawn_stretch",
        generate_yawn_stretch_frames,
        {
            "name": "伸懒腰哈欠",
            "type": "once",
            "duration": 1.667,
            "frames_count": 20,
            "fps": SKIN_FPS,
            "loop": False,
            "desc": "站姿抬臂舒展打哈欠并绽放泪珠，翘尾抖耳后平滑归位",
        },
    ),
    (
        "edge_peek",
        generate_edge_peek_frames,
        {
            "name": "好奇探头",
            "type": "once",
            "duration": 1.667,
            "frames_count": 20,
            "fps": SKIN_FPS,
            "loop": False,
            "desc": "站姿前倾探头左右好奇张望，尾巴好奇微翘",
        },
    ),
    (
        "doze_off",
        generate_doze_off_frames,
        {
            "name": "打盹惊醒",
            "type": "once",
            "duration": 2.0,
            "frames_count": 24,
            "fps": SKIN_FPS,
            "loop": False,
            "desc": "坐姿闭眼吹气泡两次点头打盹，猛地惊醒睁眼抖耳后回稳",
        },
    ),
]


def build_manifest() -> Dict:
    """构建 skins/pixel_red/skin.json 元数据字典。"""
    actions_meta = {act_id: dict(meta) for act_id, _, meta in ACTION_SPECS}
    return {
        "name": "pixel_red",
        "title": "红 · 像素经典版 (原皮高还原)",
        "author": "Pixel Red Builder",
        "version": "5.2.0",
        "description": "明日方舟红原皮高还原像素风程序化皮肤：60x80 逻辑像素 6x 最近邻锐利放大，完整覆盖 Tier-1/2/3 共 17 项动画。",
        "source_type": "pixel_procedural",
        "theme": "classic_pixel",
        "pixel_art": True,
        "native_facing": "right",
        "fps": SKIN_FPS,
        "width": SKIN_WIDTH,
        "height": SKIN_HEIGHT,
        "anchor_y": ANCHOR_Y,
        "ground_line_y": GROUND_LINE_Y,
        "default_scale": 1.0,
        "actions": actions_meta,
        "transitions": {
            "idle->sit": "trans_sit",
            "sit->sleep": "trans_sleep",
            "Relax->Sit": "trans_sit",
            "Sit->Sleep": "trans_sleep",
            "fall->land": "land",
            "drag->fall": "fall",
        },
        "context_dialogues": {
            "headpat": [
                "……嗯，博士的手很暖和。",
                "尾巴……别停，红很喜欢。",
                "再摸一下……就一下。",
            ],
            "dizzy": [
                "唔……天在转，别晃红了。",
                "星星……好多星星在绕圈。",
                "等一下……红需要扶着尾巴站稳。",
            ],
            "drag": [
                "唔……别拎后领，风衣会皱。",
                "红自己会走，博士放我下来。",
                "尾巴垂下来了……快放手啦。",
            ],
            "land": [
                "……安全着陆。",
                "站稳了，博士放心。",
                "哒……脚底有点麻，但没事。",
            ],
            "fall": [
                "风好大……尾巴要翘起来了。",
                "高度没关系，红稳得住。",
            ],
            "walk": [
                "巡逻中……附近没有异常气味。",
                "脚步放轻，别被发现。",
            ],
            "idle": [
                "红在这里守着博士。",
                "耳朵动了一下……是风声。",
            ],
            "sit": [
                "坐下来休息一会儿……博士也一起吗？",
                "地板凉凉的，垫着尾巴就暖和了。",
            ],
            "sleep": [
                "呼……Zzz……大尾巴……",
                "唔……别吵醒红，再睡五分钟。",
            ],
            "cuddle_tail": [
                "呼呼……尾巴毛好软。",
                "博士要一起蹭蹭红的尾巴吗？",
            ],
            "sharpen_knife": [
                "嚓、嚓……刀刃要保持锋利。",
                "这是为了保护博士，别怕。",
            ],
            "alert_scout": [
                "！……有动静，红去看看。",
                "周围已排查完毕，暂无威胁。",
            ],
            "yawn_stretch": [
                "呼啊……伸个懒腰，好舒服。",
                "眼角冒泪花了……不是困，是打哈欠。",
            ],
            "edge_peek": [
                "……博士，你在看什么呀？",
                "偷偷瞄一眼……被发现了吗？",
            ],
            "doze_off": [
                "唔……点头……呀！红没睡着！",
                "刚刚只是在闭眼听风声……",
            ],
        },
        "dialogues": [
            "红的尾巴……给博士摸摸。",
            "红会一直在这里，守着博士。",
            "狼的气味……红抓到你了。",
            "红很听话的，不会咬人。",
            "呼呼……大尾巴很暖和。",
            "红的小刀很锋利，不会弄伤博士的。",
            "博士……累了吗？红给你捏捏肩。",
            "耳朵抖了抖……博士刚才在叫红吗？",
            "夜深了，红在这里陪着你。",
            "像素也很暖……只要博士在。",
            "今天也有认真磨刀和巡逻哦。",
            "如果困了，红可以靠着尾巴陪博士打个盹。",
            "……红才没有打瞌睡，只是在警戒！",
            "摸头的话，红的尾巴会自己摇起来。",
        ],
    }


def _composite_on_bg(frame: Image.Image, bg_rgb: Tuple[int, int, int] = (34, 38, 48)) -> Image.Image:
    """将 RGBA 帧合成到纯色背景上，避免 GIF 透明通道锯齿与残影。"""
    canvas = Image.new("RGBA", frame.size, (*bg_rgb, 255))
    canvas.alpha_composite(frame)
    return canvas.convert("RGB")


def _sample_indices(total: int, count: int) -> List[int]:
    """均匀采样指定数量的帧索引，确保包含首帧与末帧。"""
    if count <= 1 or total <= 1:
        return [0]
    if count >= total:
        return list(range(total))
    return [round(i * (total - 1) / (count - 1)) for i in range(count)]


def _save_gif(frames: List[Image.Image], path: Path, fps: int = SKIN_FPS) -> None:
    """保存循环预览 GIF。"""
    duration_ms = max(20, round(1000 / fps))
    rgb_frames = [_composite_on_bg(f) for f in frames]
    paletted = [f.convert("P", palette=Image.ADAPTIVE, colors=256) for f in rgb_frames]
    paletted[0].save(
        path,
        format="GIF",
        save_all=True,
        append_images=paletted[1:],
        duration=duration_ms,
        loop=0,
        optimize=False,
        disposal=2,
    )


def _render_contact_sheet(
    action_frames: Dict[str, List[Image.Image]],
    icon_img: Image.Image,
    output_path: Path,
    specs: Optional[List[Tuple[str, Callable[[], List[Image.Image]], Dict]]] = None,
    title: str = "pixel_red v5.2.0 - Full 17 Actions Contact Sheet (@ 12 FPS)",
    cols: int = 6,
    cell_scale: float = 0.5,
) -> None:
    """生成指定动作集合的关键帧总览 Contact Sheet PNG。"""
    active_specs = specs if specs is not None else ACTION_SPECS
    cell_w = round(SKIN_WIDTH * cell_scale)
    cell_h = round(SKIN_HEIGHT * cell_scale)
    pad = 16
    label_w = 148
    header_h = 84
    row_gap = 12
    ground_scaled_y = round(GROUND_LINE_Y * (cell_h / SKIN_HEIGHT))

    rows = len(active_specs)
    sheet_w = pad + label_w + cols * (cell_w + pad)
    sheet_h = header_h + rows * (cell_h + row_gap) + pad

    sheet = Image.new("RGB", (sheet_w, sheet_h), (24, 27, 35))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()

    # 顶部标题区与头像徽章
    draw.rectangle([0, 0, sheet_w, header_h - 6], fill=(32, 36, 46))
    icon_display = icon_img.resize((64, 64), Image.NEAREST)
    icon_rgb = _composite_on_bg(icon_display, (44, 49, 62))
    sheet.paste(icon_rgb, (pad, 8))
    draw.rectangle([pad - 1, 7, pad + 64, 72], outline=(214, 74, 74), width=1)
    draw.text((pad + 80, 18), title, fill=(242, 244, 248), font=font)
    draw.text(
        (pad + 80, 42),
        f"Canvas: {SKIN_WIDTH}x{SKIN_HEIGHT} | Ground Y: {GROUND_LINE_Y}px (dashed) | Facing: right | Pixel Art: true",
        fill=(170, 180, 198),
        font=font,
    )

    for row_idx, (act_id, _, meta) in enumerate(active_specs):
        frames = action_frames[act_id]
        y0 = header_h + row_idx * (cell_h + row_gap)

        # 左侧动作标签卡
        draw.rectangle([pad, y0, pad + label_w - 8, y0 + cell_h - 1], fill=(34, 39, 50), outline=(58, 66, 82))
        draw.text((pad + 10, y0 + 24), act_id.upper(), fill=(244, 118, 118), font=font)
        draw.text((pad + 10, y0 + 48), f"{len(frames)} frames", fill=(224, 228, 236), font=font)
        draw.text((pad + 10, y0 + 68), f"type: {meta['type']}", fill=(166, 176, 196), font=font)
        draw.text((pad + 10, y0 + 88), f"dur: {meta['duration']}s", fill=(166, 176, 196), font=font)

        indices = _sample_indices(len(frames), cols)
        for col_idx, frame_idx in enumerate(indices):
            x0 = pad + label_w + col_idx * (cell_w + pad)
            cell = Image.new("RGBA", (cell_w, cell_h), (40, 45, 58, 255))
            thumb = frames[frame_idx].resize((cell_w, cell_h), Image.NEAREST)
            cell.alpha_composite(thumb)
            sheet.paste(cell.convert("RGB"), (x0, y0))

            # 绘制虚线接地参考线
            gy = y0 + ground_scaled_y
            for dx in range(0, cell_w, 8):
                draw.line([(x0 + dx, gy), (min(x0 + dx + 4, x0 + cell_w - 1), gy)], fill=(235, 190, 90), width=1)

            draw.rectangle([x0, y0, x0 + cell_w - 1, y0 + cell_h - 1], outline=(66, 74, 92))
            draw.text((x0 + 6, y0 + 6), f"#{frame_idx:02d}", fill=(220, 226, 238), font=font)

    sheet.save(output_path, format="PNG")


def build_skin(output_dir: Path, preview_dir: Optional[Path] = None) -> Dict[str, List[Image.Image]]:
    """生成并导出 pixel_red 完整皮肤包及可选预览产物。"""
    output_dir.mkdir(parents=True, exist_ok=True)
    frames_root = output_dir / "frames"
    frames_root.mkdir(parents=True, exist_ok=True)

    action_frames: Dict[str, List[Image.Image]] = {}

    for act_id, generator, meta in ACTION_SPECS:
        frames = generator()
        expected = meta["frames_count"]
        if len(frames) != expected:
            raise ValueError(f"动作 '{act_id}' 帧数不匹配: 期望 {expected}, 实际 {len(frames)}")

        act_dir = frames_root / act_id
        act_dir.mkdir(parents=True, exist_ok=True)
        for old_png in act_dir.glob("frame_*.png"):
            old_png.unlink()

        for idx, img in enumerate(frames):
            rgba = img.convert("RGBA")
            if rgba.size != (SKIN_WIDTH, SKIN_HEIGHT):
                raise ValueError(
                    f"动作 '{act_id}' 第 {idx} 帧尺寸异常: 期望 {(SKIN_WIDTH, SKIN_HEIGHT)}, 实际 {rgba.size}"
                )
            rgba.save(act_dir / f"frame_{idx:03d}.png", format="PNG")

        action_frames[act_id] = frames
        print(f"[BUILD] {act_id}: 导出 {len(frames)} 帧 -> {act_dir}")

    icon_img = generate_icon().convert("RGBA")
    icon_path = output_dir / "icon.png"
    icon_img.save(icon_path, format="PNG")
    print(f"[BUILD] icon.png: {icon_img.size} -> {icon_path}")

    manifest = build_manifest()
    manifest_path = output_dir / "skin.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"[BUILD] skin.json -> {manifest_path}")

    if preview_dir is not None:
        preview_dir.mkdir(parents=True, exist_ok=True)
        contact_path = preview_dir / "contact_sheet.png"
        _render_contact_sheet(
            action_frames,
            icon_img,
            contact_path,
            specs=ACTION_SPECS,
            title="pixel_red v5.2.0 - Full 17 Actions Contact Sheet (@ 12 FPS)",
            cols=6,
            cell_scale=0.5,
        )
        print(f"[PREVIEW] contact_sheet.png -> {contact_path}")

        new11_specs = [s for s in ACTION_SPECS if s[0] in NEW_11_ACTION_IDS]
        new11_path = preview_dir / "contact_sheet_new11.png"
        _render_contact_sheet(
            action_frames,
            icon_img,
            new11_path,
            specs=new11_specs,
            title="pixel_red v5.2.0 - New 11 Actions (Tier-2 + Tier-3 @ 12 FPS)",
            cols=6,
            cell_scale=0.5,
        )
        print(f"[PREVIEW] contact_sheet_new11.png -> {new11_path}")

        merged: List[Image.Image] = []
        for act_id, _, _ in ACTION_SPECS:
            gif_path = preview_dir / f"{act_id}.gif"
            _save_gif(action_frames[act_id], gif_path, fps=SKIN_FPS)
            merged.extend(action_frames[act_id])
            print(f"[PREVIEW] {act_id}.gif -> {gif_path}")

        merged_path = preview_dir / "all_actions.gif"
        _save_gif(merged, merged_path, fps=SKIN_FPS)
        print(f"[PREVIEW] all_actions.gif ({len(merged)} 帧) -> {merged_path}")

    return action_frames


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Build pixel_red desktop pet skin pack")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=REPO_ROOT / "skins" / "pixel_red",
        help="皮肤导出目录（默认: skins/pixel_red）",
    )
    parser.add_argument(
        "--preview-dir",
        type=Path,
        default=None,
        help="可选：预览 GIF 与 Contact Sheet 输出目录",
    )
    args = parser.parse_args(argv)
    build_skin(args.output_dir, args.preview_dir)
    print("[DONE] pixel_red 打包完成。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
