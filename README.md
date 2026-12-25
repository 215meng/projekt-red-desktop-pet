# 红（Projekt Red）桌面宠物 v5.0.0

基于 **Python + PySide6 (Qt6)** 构建的轻量级、低内存占用 Windows 桌面宠物（《明日方舟》角色 **红 / Projekt Red**）。支持原生 32 位 RGBA 抗锯齿透明通道、像素皮肤最近邻锐利渲染（`pixel_art`）、全套 17 项无缝过渡动作、多显示器独立跨屏支持、深炭黑暗红极简菜单与防裁切毛玻璃气泡。

---

## 核心特性

- **三肤共存，一键热切换与自动释放纹理缓存**：
  - **`pixel_red`（默认 · 像素经典版）**：高还原 `60×80` 参数化像素风格（`360×480` 整数倍放大画布），全套 **17 动作 / 304 帧 @ 12 FPS**，开启 `pixel_art` 最近邻锐利渲染，通过 `validate_skin.py` **0 Warning** 质检；
  - **`spine_red`（Spine 旗舰版）**：离线高精 Spine 双轨道骨骼预烘焙，全套 **17 动作 / 875 帧 @ 30 FPS**，保留平滑抗锯齿渲染与 120ms 余弦 Crossfade；
  - **`sporty_red`（运动风预览版）**：独立图集驱动的轻量化运动风预览皮肤，配有自定义 `icon.png`。
- **物理与动画精修**：
  - 修复自由下落倍速问题，配备动态步态周期、连续屈膝零穿地缓冲（`land` 全帧底边不穿地、末帧精确回落接地线）、行波大狼尾与向上气流飘带细节；
  - 全套覆盖日常陪伴（`idle`、`walk`、`sit`、`sleep`）、双轨道过渡（`trans_sit`、`trans_sleep`、`fall`、`land`）、招牌特质（`cuddle_tail`、`sharpen_knife`、`alert_scout`、`yawn_stretch`、`edge_peek`、`doze_off`）与互动彩蛋（`drag`、`headpat`、2 秒内连点 >= 5 次触发 `dizzy`）。
- **默认尺寸重塑与缩放档位**：
  - 基准显示比例调整为 `BASE_DISPLAY_RATIO = 0.5`，原 50% 现为新 **100%（`1.00x`）默认尺寸 `180×240`**；
  - 菜单提供 **`0.50x ~ 2.00x`** 全比例缩放档位，自适应任务栏地平线，轻量不遮挡日常办公。
- **UI 升级与架构精简**：
  - 右键与系统托盘菜单升级为深炭黑暗红极简面板，配合防裁切毛玻璃台词气泡；
  - 内置 `QSharedMemory` 单实例防双开守卫；已清理冗余 `tray.py`、`companion_mode`、死代码及 v2/v3 老旧废弃脚本。
- **可扩展皮肤架构（Skin Spec v4.6）与质检门禁**：
  - 支持 `source_type`、`theme`、`native_facing`、`pixel_art`、`ground_line_y`、`context_dialogues` 与自定义 `icon.png`；
  - 内置 `tools/validate_skin.py` 一键检查帧尺寸、零裁切、接地线一致性及头身连通性。

---

## 项目目录结构

```text
projekt-red-desktop-pet/
├── run.py                          # 主启动入口
├── config.json                     # 用户运行时配置（默认 pixel_red / 1.0x）
├── pyproject.toml                  # 项目元数据与依赖定义（v5.0.0）
├── LICENSE                         # MIT 开源许可证
├── CHANGELOG.md                    # 版本演进记录
├── README.md                       # 项目说明文档
├── 运行.bat                        # Windows 静默启动脚本
├── 运行(调试控制台).bat             # Windows 调试控制台启动脚本
├── src/pet/                        # 核心源码包
│   ├── app.py                      # 应用主控与单实例托盘管理
│   ├── config.py                   # 配置读写管理
│   ├── skin_manager.py             # 皮肤管理兼容入口
│   ├── window.py                   # 透明悬浮窗、行为状态机与交互驱动
│   ├── core/                       # 零分配渲染器、物理动力学、状态迁移调度
│   ├── dialogue/                   # 角色台词与气泡组件
│   ├── skin/                       # 皮肤图集加载与帧序列惰性缓存
│   └── ui/                         # 深炭黑暗红右键/托盘菜单与毛玻璃气泡
├── skins/                          # 生产皮肤资源包
│   ├── README.md                   # Skin Spec 皮肤开发契约
│   ├── pixel_red/                  # 默认像素经典版（17 动作 / 304 帧 @ 12 FPS）
│   ├── spine_red/                  # Spine 旗舰版（17 动作 / 875 帧 @ 30 FPS）
│   └── sporty_red/                 # 运动风预览版
├── tools/                          # 资产加工与质检流水线
│   ├── validate_skin.py            # 通用皮肤包质量门禁命令行工具
│   ├── pixel_red_builder/          # 参数化像素皮肤生成管线
│   ├── spine_baker/                # WebGL 无头烘焙器与自制扩展部件流水线
│   └── sprite_atlas_builder/       # 图集切帧与预处理工具
├── docs/                           # 规划与设计说明文档
└── tests/                          # 自动化单元测试与连续性审计套件
```

---

## 快速开始

### 1. 环境准备

需要 **Python 3.9+**（推荐 3.10+）：

```bash
pip install PySide6 Pillow numpy scipy
```

（可选）如需重新运行 `tools/spine_baker/` 离线烘焙流水线，请额外安装 `PySide6-Addons`（QtWebEngine）。

### 2. 启动桌宠

- **命令行启动**：
  ```bash
  python run.py
  ```
- **Windows 一键启动**：双击根目录下的 `运行.bat`（后台无黑框运行）或 `运行(调试控制台).bat`（查看运行日志）。脚本会自动探测当前激活的 Conda 环境、`./.venv` 虚拟环境或系统 PATH 中的 Python。

---

## 交互指引

| 操作 | 响应效果 |
| :--- | :--- |
| **左键单击** | 温柔摸头反应，触发闭眼笑脸与角色台词 |
| **2 秒内连续快速左键点击 >= 5 次** | 触发「戳晕防备」彩蛋动作与吐槽气泡 |
| **左键按住拖拽** | 后颈提溜悬空，小短腿轻蹬并带钟摆惯性倾角 |
| **半空松开左键** | 物理重力自由落体，触及任务栏顶端时屈膝缓冲站稳 |
| **鼠标右键点击** | 唤出深炭黑暗红菜单（动作点播、三肤切换、0.50x~2.00x 缩放、节律、切屏、鼠标穿透等） |

> 开启「鼠标穿透」后鼠标事件将直达下层窗口，可通过桌面右下角**系统托盘图标右键菜单**随时关闭穿透或退出程序。

---

## 自动化测试

运行皮肤质检门禁与核心回归测试套件：

```bash
python tools/validate_skin.py --all
python -m pytest tests/test_v4_6_skin_readiness.py tests/test_v5_1_pixel_red.py tests/test_phase3_physics.py tests/test_multi_screen.py tests/test_fall_land_continuity.py tests/test_v4_clean_architecture.py -v
```

---

## 版权与免责声明

- 本项目程序代码以 **MIT License** 开源。
- 角色原型 **红（Projekt Red）** 及相关原始美术/Spine 骨骼素材版权均归属 **鹰角网络（Hypergryph）** 所有。本项目为纯粹的个人技术学习与非商业同人开源作品，禁止将任何角色素材用于商业用途。
