# 桌宠皮肤开发与扩展契约规范（Skin Spec v5.0）

面向 **5.0+ 参数化像素、Spine 预烘焙与自制图集皮肤** 的标准目录结构、分级动作契约、元数据字段及自动化质检门禁说明。

---

## 1. 内置皮肤概览

| 皮肤 ID | 展示名称 | 风格 / 管线 | 动作与帧数 | 渲染模式 |
| :--- | :--- | :--- | :--- | :--- |
| **`pixel_red`**（默认） | 红 · 像素经典版 (原皮高还原) | `60×80` 参数化像素引擎（6× 放大） | 17 动作 / 304 帧 @ 12 FPS | `pixel_art: true`（最近邻锐利） |
| **`spine_red`** | 明日方舟·红 (Spine 工业级骨骼版) | 离线 WebGL Spine 双轨道烘焙 | 17 动作 / 875 帧 @ 30 FPS | `pixel_art: false`（平滑抗锯齿） |
| **`sporty_red`** | 红 · 青春跃动 (运动风预览版) | 视频图集切帧预览 | 1 动作 / 118 帧 @ 24 FPS | `pixel_art: false`（平滑抗锯齿） |

> **缩放基准说明（v5.0）**：运行时内置 `PetWindow.BASE_DISPLAY_RATIO = 0.5`。源画布 `360×480` 的皮肤在默认 `scale = 1.0`（菜单显示 `100%（默认）`）时实际显示窗口为 **`180×240`**，可选缩放档位为 `0.50x ~ 2.00x`。

---

## 2. 标准目录结构

每个皮肤包独立存放在 `skins/<skin_id>/` 下：

```text
skins/
└── <skin_id>/
    ├── skin.json              # 皮肤元数据配置文件（必须）
    ├── transition_matrix.json # 跨姿态过渡表（可选，也可写在 skin.json 的 transitions 中）
    ├── icon.png               # 自定义系统托盘图标（可选，缺省时回退 idle 首帧）
    └── frames/                # 动作序列帧目录（必须，兼容 actions/）
        ├── idle/
        │   ├── frame_000.png
        │   └── ...
        ├── walk/
        ├── drag/
        ├── fall/
        ├── land/
        └── headpat/
```

---

## 3. 分级动作契约（支持渐进式开发）

运行时 `_decide_behavior()` 会自动探测 `current_skin.has_action(...)` 并优雅降级，开发新主题皮肤时可按以下三级逐步完善：

| 等级 | 包含动作 Key | 适用阶段 |
| :--- | :--- | :--- |
| **Tier-1（最小可运行，6 项）** | `idle`（强制必选）、`walk`、`drag`、`fall`、`land`、`headpat` | 新主题皮肤快速验证与基础桌面互动 |
| **Tier-2（标准陪伴，4 项）** | `sit`、`sleep`、`trans_sit`、`trans_sleep` | 完整静坐陪伴、深夜小憩与丝滑姿态切换 |
| **Tier-3（进阶特质，7 项）** | `cuddle_tail`、`sharpen_knife`、`alert_scout`、`yawn_stretch`、`edge_peek`、`doze_off`、`dizzy` | 高丰富度招牌动作、边缘彩蛋与狂戳防备彩蛋 |

---

## 4. `skin.json` 元数据契约（Skin Spec v5.0 完整字段）

```json
{
  "name": "pixel_red",
  "title": "红 · 像素经典版 (原皮高还原)",
  "author": "215meng",
  "version": "5.2.0",
  "description": "60x80 参数化像素风皮肤，6x 最近邻放大至 360x480。",
  "source_type": "pixel_procedural",
  "theme": "classic_pixel",
  "pixel_art": true,
  "native_facing": "right",
  "fps": 12,
  "width": 360,
  "height": 480,
  "anchor_y": 466,
  "ground_line_y": 432,
  "default_scale": 1.0,
  "actions": {
    "idle": {
      "name": "待机呼吸",
      "type": "loop",
      "duration": 2.0,
      "frames_count": 24,
      "fps": 12,
      "loop": true
    }
  },
  "transitions": {
    "idle->sit": "trans_sit",
    "sit->sleep": "trans_sleep",
    "fall->land": "land",
    "drag->fall": "fall"
  },
  "context_dialogues": {
    "headpat": ["……嗯，摸头的话，红很喜欢。"],
    "dizzy": ["呜……别一直戳红的头，会晕的。"],
    "drag": ["……别拎红的后领啦。"],
    "land": ["稳稳落地了。"]
  },
  "dialogues": [
    "红会一直在这里，守着博士。"
  ]
}
```

### 关键扩展字段说明

1. **`pixel_art`（布尔值，默认 `false`）**：
   - 设为 `true` 时，`ZeroAllocRenderer` 会关闭 `Antialiasing` 与 `SmoothPixmapTransform`，确保像素皮肤在任意缩放倍率下都保持清晰锐利、无糊边。
2. **`native_facing`（`"right"` | `"left"`，默认 `"right"`）**：
   - 运行时规定 `facing_left=False` 表示朝右移动。若序列帧原生人物**朝左**，只需填写 `"native_facing": "left"`，渲染器会自动翻转镜像，避免“倒退太空步”。
3. **`fps`（`6 ~ 60`，默认 `30`）**：
   - 像素动画常用 `12 FPS`，Spine 常用 `30 FPS`；可在皮肤级或单个 `actions.<key>.fps` 中指定真实帧率。
4. **`ground_line_y`（整数，可选）**：
   - 显式指定脚底接触地面线的参考 Y 像素（不填时质检工具默认读取 `idle[0]` 的底边 Y 像素）。
5. **`context_dialogues`（字典，可选）**：
   - 按 `headpat`、`dizzy`、`drag`、`land` 等语境覆盖默认台词，未配置时自动回退默认台词池。
6. **`source_type` / `theme` / `generation_meta`（可选）**：
   - 标识皮肤生成管线与主题分类（请勿写入个人路径或密钥）。

---

## 5. 参数化像素皮肤微调与通用质检

### 重生成 `pixel_red`

所有色板、造型参数与动作曲线均位于 `tools/pixel_red_builder/`，修改后一条命令即可全量重新导出：

```bash
python tools/pixel_red_builder/build_pixel_red.py --preview-dir scratch/pixel_red_preview
```

### 自动化质检门禁

```bash
# 校验指定皮肤包
python tools/validate_skin.py pixel_red

# 批量校验 skins/ 下全部皮肤
python tools/validate_skin.py --all
```
