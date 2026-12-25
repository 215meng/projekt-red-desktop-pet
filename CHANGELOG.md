# 项目变更日志 (Changelog)

本项目遵循语义化版本规范 (Semantic Versioning)。

## [v5.0.0] - 2026-12-25 (Tag: v5.0.0)

### 像素经典原皮正式版、尺寸基准重塑、UI 精简与三肤共存
- **原皮高还原 `60×80` 参数化像素皮肤 (`skins/pixel_red`)**：
  - 采用独立 `tools/pixel_red_builder/` 参数化骨架管线生成全套 **17 套动作 / 304 帧 @ 12 FPS**，输出 `360×480` 整数倍放大画布与 `64×64` 自定义 `icon.png`，通过 `tools/validate_skin.py pixel_red` **0 Warning** 质检；
  - 完整覆盖 Tier-1/2/3 全部动作、过渡矩阵（`trans_sit` / `trans_sleep` / `fall->land` / `drag->fall`）与角色语境台词。
- **像素锐利渲染开关 (`pixel_art`)**：
  - 运行时向后兼容 `skin.json` 的 `pixel_art` 字段，开启后使用最近邻采样（Nearest Neighbor）保持像素边缘锐利清晰，默认 `false` 不影响 `spine_red` 等平滑渲染皮肤。
- **默认显示尺寸重塑 (`BASE_DISPLAY_RATIO = 0.5`)**：
  - 将原 50% 缩放设为新的 `100%`（`1.00x`）默认尺寸（`360×480` 素材默认窗口为 `180×240`），右键与托盘菜单缩放档位更新为 `0.50x ~ 2.00x`。
- **物理与动画精修**：
  - 修复自由下落倍速 Bug，优化动态步态周期与连续屈膝零穿地缓冲（`land` 全帧 `bottom <= ground_line_y=432` 且末帧精确回落），增加行波大狼尾摆动与向上气流飘带细节。
- **UI 升级与架构精简重构**：
  - 右键与系统托盘菜单升级为深炭黑暗红配色极简面板；气泡提示升级为防裁切毛玻璃样式；
  - 清理冗余 `tray.py`、`companion_mode`、死代码、重复 `raw_assets/spine_red/`、旧版草稿 `docs/`、一次性调试脚本、v2/v3 老旧废弃脚本与临时预览文件（含 `scratch/`）；升级 `skins/README.md` 与 `README.md` 至 **Skin Spec v5.0**。
- **三肤共存**：
  - 默认搭载 `pixel_red`（17 动作像素经典版），同时保留 `sporty_red`（运动风预览版）与 `spine_red`（17 动作 Spine 旗舰版），支持热切换与缓存自动释放。

---

## [v4.6.0-4x-final] - 2026-11-27 (Tag: `v4.6.0`)

### 4.X 终章收尾与 5.X 多皮肤 / AI 生图主题皮肤基座
- **多皮肤运行时解耦与 AI 皮肤扩展支持 (`PetSkin` / `PetWindow`)**：
  - `skin.json` 新增 `source_type`、`theme`、`native_facing`（原生朝左素材自动镜像防太空步）、`ground_line_y`、`context_dialogues`（按动作语境覆写台词）及 `generation_meta` 可选元数据；
  - `_decide_behavior()` 对所有非核心动作接入 `has_action()` 动态检测与优雅降级，5.X 新皮肤仅提供 Tier-1 基础动作即可流畅运行；
  - 切肤时自动调用 `clear_all_caches()` 释放旧皮肤纹理缓存并重置 Crossfade 残影。
- **生命周期与体验打磨 (`app.py` / `menu.py`)**：
  - 增加基于 `QSharedMemory` 的轻量单实例防双开守卫；
  - 托盘图标支持优先读取皮肤目录下的 `icon.png`；
  - 持久化 `dialogues_enabled` 台词气泡开关状态，并修复刷新皮肤列表与托盘菜单不同步的问题；统一版本号常量 `pet.__version__ = "4.6.0"`。
- **Skin Spec v4.6 规范与通用质量门禁 (`tools/validate_skin.py`)**：
  - 升级 `skins/README.md` 定义 Tier-1/2/3 分级契约；
  - 新增 `tools/validate_skin.py` 一键校验任意皮肤包的 `skin.json`、`6~60 FPS`、全帧零裁切、接地线一致性及竖直动作零头身分离；新增 `tests/test_v4_6_skin_readiness.py`（全仓库 12/12 测试 100% PASS）。

---

## [v4.5.1-ergonomics-and-minimal-ui] - 2026-11-26 (Tag: `v4.5.1`)

### 人体工学精修与极简纯文字面板
- **手掌比例校准与姿势优化**：缩小 `yawn_stretch` / `edge_peek` / `cuddle_tail` 中的过大手掌并隐藏多余握刀叠层；`edge_peek` 重塑为自然屈肘扶窗框姿态；`doze_off` 推迟合眼消除首帧闪眨；`headpat`/`cuddle_tail` 红晕透明度柔化。
- **物理动作链回归自然**：参考 `v4.2.0-stable` 重塑 `drag` / `fall` / `land`（恢复自然插兜、垂直轻盈下落与立定微屈膝缓冲，消灭跪坐感；`fall[0] -> land[0]` 头顶偏差 0px、中心偏差 1px、下沉深度 20px、`land[-1] -> idle[0]` 偏差 0px）。
- **极简纯文字右键与托盘菜单**：全面移除 Emoji 迷你图标与冗余括号，更换为 Fluent Dark 深灰细描边样式（`#1e2024`）。
- **竞态修复**：`baker.html` 初始化回调加入 `widget.pause()`，彻底消除首帧缩放偶发退回 `1.0x` 的竞态。

---

## [v4.5.0-anatomical-overhaul] - 2026-11-26 (Tag: `v4.5.0`)

### 全动作解剖学重塑、自制缺漏部件与 120ms 柔和过渡
- **根治头身分离与右手解锁**：全动作禁止修改 `F_Head.x`，改用 `applySpineBend` 脊柱三节联动；解锁 `Ik_F_R_Hand.mix` 与 `drawOrder` 动态排序，实现右手出兜掩嘴、磨刀与抱尾。
- **独立扩展 Spine 资产包 (`assets/build_pet`)**：4x 超采样精绘补全 8 个原生骨骼挂载部件（`P_HappyBlush`、`P_SleepyEyes`、`P_TearDrop`、`P_SleepBubble`、`P_KnifeSpark`、`P_WhetstoneHand`、`P_OpenHand`、`P_FrontTail`），全套扩展至 17 套动作 / 875 帧。
- **双轨道真过渡与运行期 Crossfade**：重写 `trans_sit` / `trans_sleep` 双轨道视口同步混合；运行时新增 4 帧（~120ms）余弦交叉淡入淡出，坐姿派生动作播毕平滑回归 `sit`。
- **狂戳彩蛋与质量审计**：新增 `dizzy`（2 秒内连续狂戳 >= 5 次触发），并建立 `tests/test_anatomical_and_transition_quality.py`。

---

## [v4.4.0-context-actions] - 2026-10-25 (Tag: `v4.4.0`)

### 环境感知与情境交互动作
- 新增 `edge_peek`（靠边停步概率触发边缘探头张望）与 `doze_off`（深夜陪伴打瞌睡）；
- 完善右键与托盘菜单动态排序及配套契约测试 `tests/test_v4_4_context_actions.py`。

---

## [v4.3.0-actions-expansion] - 2026-10-25 (Branch: `v4.1-clean-architecture`, Tag: `v4.3.0`)

### 🐺 红崽招牌特质动作库大扩容 (Projekt Red Expressive Actions Expansion)
- **四大全新专属骨骼动作落地 (254 帧高精烘焙，总动作数扩至 14 套)**：
  - **🐺 抱尾蹭脸 (`cuddle_tail`, 80 帧 / 2.67s 循环)**：红崽乖巧坐下，将大狼尾巴向前环抱在胸前，脸颊贴着蓬松绒毛满足轻蹭，双耳微垂微抖；
  - **🗡️ 磨刀拭刃 (`sharpen_knife`, 60 帧 / 2.00s 循环)**：特种干员习惯，低头专注打磨手中便携短刃，双手交替擦拭，双耳警觉竖立；
  - **👂 警惕耸耳 (`alert_scout`, 54 帧 / 1.80s 单次)**：猎手本能，身体下伏双耳刷地直立，左顾右盼迅速排查周围动静后舒缓放松；
  - **🥱 舒展哈欠 (`yawn_stretch`, 60 帧 / 2.00s 单次)**：双臂高高举起舒展身体，大狼尾巴翘起绷直，可爱打哈欠后抖抖耳朵。
- **动态动作点播菜单与自主行为双通道无缝接轨**：
  - 右键菜单与托盘菜单「🎭 动作点播」自动识别并呈现 14 项完整动作，支持一键锁定姿态与解除自由陪伴；
  - 待机与坐姿决策中融入新动作偶发机制，桌面伴侣生命体质感大幅跃升。
- **全量 711 帧骨骼切片 100% 绝对零裁切**：
  - 四边缘像素羽化与透明度全检通过，全套 9 大自动化回归测试 100% PASS。

---

## [v4.2.0-stable] - 2026-10-25 (Branch: `v4.1-clean-architecture`, Tag: `v4.2.0-stable`)

### 🎉 首个无 Bug 满意里程碑版本 (First Bug-Free Production Milestone)
- **多显示器自适应支持与跨屏自由移动 (Multi-Monitor Support & Seamless Roaming)**：
  - 研发动态屏幕感知系统（`get_current_screen()`），基于窗口中心点实时探测所在屏幕，精准适配复杂多显示器几何空间与虚拟桌面偏移；
  - 建立副显示器独立物理空间：副屏专属地平线对齐任务栏上沿、空中自由落体独立结算、漫步在副屏边界独立反弹折返，彻底根除跨屏拉扯回主屏问题；
  - 支持鼠标直接拖拽提溜跨屏脱手落地；并在右键菜单和系统托盘菜单中均新增「🖥️ 显示器切换」子菜单，支持一键跨屏传送召唤。
- **下落与着陆一体化动力学连续流 (Seamless Fall-and-Landing Kinematics)**：
  - 全生命周期 100% 统一为宿舍基建骨骼模型（`build`），彻底消灭异构模型拼接与双刀闪现闪退；
  - 骨骼级 C0 位置连续性达成：空中下落与触地瞬态头顶和水平中心对齐偏差均为 0px；
  - 注入真实骨骼屈膝冲量吸收机制：落地前 0.22 秒完成 22px 弹性屈膝下沉，红风衣与大狼尾惯性下扑；挺身站起后与待机呼吸零跳变无缝接轨；
  - 切除窗口外部 24% 暴力几何压扁，转由骨骼动画主导电影级平滑缓冲。
- **真实“后颈提溜”专属动作重塑 (Authentic Neck-Drag Animation)**：
  - 彻底剥离摸头点击（蚊香眼被戳），采用骨骼级程序化姿态修饰：狼耳顺从耷拉（-32°/+28°）、双足拔起悬空 51px、小靴子在半空中交替做 2Hz 慌乱踢蹬、大狼尾下垂微晃、双眼明亮灵动。
- **单托盘图标架构守卫与开机红框残留切除**：
  - 根除窗口构造函数中的重复托盘实例化，统一收拢至顶层单例托管，任务栏仅保留单个红崽图标；
  - 对话气泡初始化强行隐藏与空文本守卫，彻底消灭启动时左上角红矩形空框。
- **底层架构大扫除与工程纯净化**：
  - 彻底清除 1.0~3.0 纸娃娃时代的废弃遗留目录、乱码批处理与坏快捷方式，形成模块化工业级代码框架；
  - 全套 8 大自动化验收测试套件（含多屏测试、动力学连续性测试）全部 100% PASS。

---

## [v4.0.0-release] - 2026-10-23 (Branch: `v4.0-spine-desktop-pet`, Tag: `v4.0.0-spine`)

### 4.0 交互打磨与微缩形态增强 (User Experience Polish & Version Control)
- **支持极致微缩与袖珍缩放形态 (Ultra-Compact Scaling)**：
  - 新增 `0.35x`（126x168）、`0.50x`（180x240）、`0.65x`（234x312）等极小微缩倍率选项，放宽 `window.set_scale` 限制至 `0.20x`。
  - 在微缩形态下严格自适应地平线锚点，完全不遮挡日常办公文字与应用窗口，桌角陪伴更精致。
- **动作点播彻底修复与姿态保持锁定 (Action Lock & Persistence)**：
  - 新增 `select_action` 显式点播逻辑与姿态锁定机制：用户手动点播循环动作（如抱尾乖坐、蜷缩熟睡、欢快漫步）时，自动挂起自主随机行为判定，绝不再被自主行为粗暴打断回正。
  - 动作菜单支持当前姿态互斥单选与打勾高亮，并提供「🔓 恢复自由陪伴」一键解锁项。
  - 移除右键打开菜单时对坐姿/睡姿的强制打断重置，温柔保留红崽当前姿态。
  - 系统托盘菜单镜像补全「🎭 动作点播」完整子菜单，在鼠标穿透模式下依然可自由切换姿态。
- **正规工程级版本控制归档 (Git Version Control & Tagging)**：
  - 建立专有发行分支 `v4.0-spine-desktop-pet` 与发布标签 `v4.0.0-spine`。
  - 采用 Conventional Commits 规范，将资产、内核、物理、UI 与验收测试分步原子化提交。

---

## [v4.0.0-phase5-desktop-acceptance] - 2026-10-23 (Branch: `v3.0-live2d-modular`)

### 阶段五：全真桌面环境验收测试 (Desktop Acceptance & Benchmarking) 顺利达成
- **全场景背景透明度与抗锯齿 (Zero Dirty Borders & Artifacts)**：
  - 抽检 `spine_red` 皮肤 10 大动作全量骨骼序列帧，四角与四周边界像素 Alpha 完全为 0，彻底杜绝任何黑框、白杂边或矩形轮廓。
  - 纯黑桌面 (`#000000`) 与纯白桌面 (`#FFFFFF`) 多场景双向合成测试通过，Premultiplied Alpha 边缘过渡纯净无瑕。
- **极致轻量化常驻内存与滑动窗口缓存 (LazyFrameList / Windowed Frame Cache)**：
  - 针对 577 帧高精骨骼序列，研发并落地 `LazyFrameList` 动态滑动窗口纹理缓存机制（默认上限 35 帧，约 14MB），消灭启动时全量解码造成的 400MB 显存冲击。
  - 冷启动初始化常驻物理内存锁定在 **62.1 MB** 左右，高频运行稳态常驻仅约 **82 MB**。
  - 经连续 300 帧（10秒动画）高频渲染压测，稳态内存增量精准为 **+0.00 MB**，达成零内存泄漏。
- **单帧渲染算力开销极低**：
  - 平均单帧绘制计算耗时 **1.61 ms**（远低于 30 FPS 预算 33.3 ms），轻薄本 CPU 占用严格 $< 0.5\%$。
- **阶段五自动化综合验收套件全通**：
  - 交付 `tests/test_phase5_desktop_acceptance.py`，视觉透明度、动作时长契约、性能压测及交互气泡全功能 100% 验收通过。

---

## [v4.0.0-phase4-skin-menu] - 2026-10-23 (Branch: `v3.0-live2d-modular`)

### 阶段四：皮肤系统打包与热重载兼容 (Skin System Integration) 顺利达成
- **`spine_red` 旗舰工业级皮肤包打包规范化**：
  - 规范并完善 `skins/spine_red/skin.json`：包含 10 大动作、`width: 360`、`height: 480`、`anchor_y: 466`、`fps: 30`。
  - 内置 11 条明日方舟红特色高沉浸感专属台词（大狼尾巴、红的小刀、博士摸头、雪天围巾等）。
  - 打包 `transition_matrix.json` 完整姿态过渡契约。
- **皮肤无缝热重载与视口自适应贴地重算**：
  - 重构 `PetWindow.set_skin` 与 `get_ground_y`：在切换不同尺寸/不同锚点皮肤时，自动重设计算视口与贴地 Y 坐标，永不悬空或陷地。
  - 缩放倍率调整（0.75x ~ 2.0x）支持动态脚底自适应吸附任务栏，零形变、零截断。
- **右键上下文菜单与系统托盘菜单全功能闭环**：
  - 升级 `src/pet/ui/menu.py`：动作点播子菜单支持动态发现当前皮肤动作，涵盖待机、漫步、坐下、熟睡、摸头、提溜及过渡切片。
  - 托盘菜单新增完整皮肤切换、缩放控制及陪伴节律子菜单，彻底解决开启“鼠标穿透”后无法通过右键操作桌宠的问题。
- **阶段四自动化验证套件全通**：
  - 交付 `tests/test_phase4_skin_menu.py`，皮肤打包、热重载切换、无级缩放与双菜单闭环 100% 测试通过。

---

## [v4.0.0-phase3-physics-tuning] - 2026-10-23 (Branch: `v3.0-live2d-modular`)

### 阶段三：物理引擎与桌面交互打磨 (Physics & Interaction Tuning) 顺利达成
- **鼠标提溜手感与双向阻尼钟摆**：
  - 在 `src/pet/window.py` 接入 `DampedHarmonicOscillator` 阻尼简谐振子，根据拖拽位移速度实时计算冲量倾角，并在 $\pm 14^\circ$ 内自然摇摆。
- **拟真自由落体与落地弹性缓冲 (Squash & Stretch)**：
  - 半空松手脱手瞬间继承横向与纵向释放瞬时速度，并引入空气阻力衰减与重力加速度（$g=1.35$，$v_{max}=22.0$）。
  - 触底瞬间根据末速度自适应计算挤压形变（$0.12 \sim 0.24$ 冲击比），并同步接驳播放 1.00s `land` 屈膝缓冲动作。
- **桌面漫步边界碰撞与步态整周期收脚立定**：
  - 左右漫步遇屏幕边缘自动反弹并反转角色朝向（`facing_left`）。
  - 步数走完必须等待双脚踩实地面（`current_frame_idx % 28 == 0`）才收步回正至 `idle`。
- **阶段三自动化验证套件全通**：
  - 交付 `tests/test_phase3_physics.py`，提溜钟摆倾角、自由落体触地、边缘反弹收脚与摸头弹性恢复 100% 测试通过。

---

## [v4.0.0-phase2-engine-refactor] - 2026-10-23 (Branch: `v3.0-live2d-modular`)

### 阶段二：渲染内核与状态机升级 (Runtime Engine Refactoring) 顺利达成
- **彻底废除旧版纸娃娃自研拼装逻辑**：
  - 清理 `src/pet/anim/renderer.py` 中过时的 `draw_rig` 方法，移除对纸娃娃骨骼模型的依赖。
  - 将 `src/pet/anim/rig.py` 降级为向后兼容桩，彻底终结部件拼装引起的关节脱节与围巾错位问题。
  - 保留并调优 `ZeroAllocRenderer` 硬件矩阵变换渲染器，平均单帧渲染耗时保持在 0.08ms 的极致水准。
- **引入 Transition Matrix 状态调度器**：
  - 新增 `src/pet/anim/transition.py`（`TransitionScheduler`），实现跨姿态平滑过渡切片自动拦截与接驳。
  - 完美支持 `idle -> sit` 自动切入 `trans_sit`（1.20s），播完平滑接驳进入 `sit`。
  - 完美支持 `sit -> sleep` 自动切入 `trans_sleep`（1.50s），播完平滑接驳进入 `sleep`。
  - 空中松手与触地物理流程：`drag` -> `fall` -> `land`（1.00s 弹性缓冲）-> `idle` 自然回正。
- **皮肤管理器与窗口状态机全面对接**：
  - 升级 `src/pet/skin_manager.py`，支持 `frames/` 与 `actions/` 目录双兼容，自动装载 `transitions` 映射。
  - `PetWindow` 全面接入 `TransitionScheduler` 与 `spine_red` 工业级骨骼动作序列。
  - 默认皮肤自动切换为全新 `spine_red`，接地面精准对齐 Y=466。
- **阶段二自动化验证套件全通**：
  - 交付 `tests/test_phase2_engine.py`，全套 10 项动作、状态转移与过渡切片拦截 100% 测试通过。

---

## [v4.0.0-phase1-spine-prep] - 2026-10-23 (Branch: `v3.0-live2d-modular`)

### 阶段一：资产提取与骨骼平滑套件准备 (Asset Preparation) 顺利达成
- **官方骨骼源资产提取与规范化建立**：
  - 成功获取并建立明日方舟红（Projekt Red）官方原生基建 SD 骨骼与战斗骨骼资源库（`raw_assets/spine_red/`）。
  - 完成 Spine 3.5/3.8 二进制骨骼文件（`.skel`）到工业级 Spine JSON 格式的高精度转换器（`tools/spine_baker/spine-skeleton-binary.js`）。
  - 提取骨骼层级数达 95 根、插槽 56 个的完整骨骼拓扑结构。
- **工业级自动化骨骼烘焙工具链**：
  - 研发 Headless WebGL 骨骼离线平滑烘焙引擎（`tools/spine_baker/baker.html` 与 `tools/spine_baker/bake_spine_red.py`）。
  - 画布规格严格统一为 $360 \times 480$，接地面脚底接触线定标于 $Y = 466$。
  - 采用 32 位 RGBA 完全透明通道与 Premultiplied Alpha 预乘抗锯齿渲染，彻底消灭任何黑底与白边。
- **全套 10 项动作烘焙与契约 100% 达成（全动作 $\ge 1.0$ 秒）**：
  - `idle`（4.00s，120帧，循环）：超平滑起承转合深呼吸与尾巴波浪律动。
  - `walk`（1.87s，56帧，循环）：两完整步态周期欢快漫步。
  - `drag`（1.00s，30帧，循环）：半空中短腿扑腾乱蹬。
  - `sit`（2.67s，80帧，循环）：靴子并拢乖巧坐地抱尾。
  - `sleep`（4.00s，120帧，循环）：大狼尾蜷缩熟睡。
  - `headpat`（1.00s，30帧，单次）：摸头互动开心反应。
  - `trans_sit`（1.20s，36帧，单次过渡）：0.3s 骨骼 Crossfade 融合站姿转坐下切片。
  - `trans_sleep`（1.50s，45帧，单次过渡）：0.3s 骨骼 Crossfade 融合坐姿转熟睡切片。
  - `fall`（1.00s，30帧，循环）：半空松手飘落。
  - `land`（1.00s，30帧，单次）：触地缓冲下蹲受力回正。
  - 总计烘焙 577 帧高精透明序列，打包生成 `skins/spine_red/skin.json` 与 `transition_matrix.json`。
- **质量验收关卡自动化测试通过**：
  - 编写并运行 `tools/spine_baker/verify_spine_red.py`，全部 10 项动作时长契约、360x480 RGBA 规格与四角完全透明度 100% 验证通过。

---

## [v3.1.0-research-spine] - 2026-10-23 (Branch: `v3.0-live2d-modular`)

### 全面工程整理、架构重构与 2D 骨骼动画方案调研
- **项目工程化与目录全面重构**：
  - 根目录清爽化治理：安全清理误触产生的空文件（`1.0`）、历史崩溃日志（`pet_crash.log`）及跨层级缓存（`__pycache__`）。
  - 设立统一调研与原型架构目录 `research/spine_skeletal_demo/`：集中归类骨骼动画原型代码、WebGL 演示、本地离线库与演示截图。
  - 根目录启动器优化：升级 `启动红崽桌宠.bat` 与 `启动红崽桌宠(调试控制台).bat`，引入自适应 Python 环境探测与 UTF-8 编码，并新增 `运行骨骼动画调研Demo.bat` 一键运行桥接脚本。
  - 加固 `.gitignore` 规范规则，杜绝临时缓存与环境依赖泄露。
  - 全面更新 `README.md` 与 `CHANGELOG.md`，使文档描述与当前工程架构保持 100% 同步。
- **2D 骨骼动画方案 (Spine / Skeletal Rig) 前沿调研交付**：
  - 针对此前「视频切片动作切换割裂跳变」与「部件拼装动作生硬」两大历史痛点，开展工业级 2D 骨骼动画攻坚。
  - **Spine 4.2 WebGL 演示**（`demo_spine_webgl.html`）：动作时长严格 $\ge 1.0$ 秒，支持多套官方示例与 0.25s 骨骼姿态 Crossfade 平滑混合。
  - **Python 原生骨骼桌宠原型**（`demo_skeletal_pet.py`）：基于 PySide6 纯矢量 QPainter 矩阵计算，实现 8 骨骼树、0.3s 姿态平滑融合、呼吸与波浪长循环以及空中扑腾提溜交互。
  - 交付调研白皮书与技术路线评估说明（`research/spine_skeletal_demo/README.md`）。

---

## [v3.0.0-live2d-modular] - 2026-09-05 (Branch: `v3.0-live2d-modular`)

### Live2D 模块化骨架驱动与零分配渲染引擎
- **Live2D 模块化部件拆解与 Rig 骨架系统**：
  - 在 `skins/autumn_red/` 建立层级化骨架结构（`rig.json`），包含 7 根动力学骨骼（tail, legs, body, umbrella, head, ear_right, ear_left）。
  - 支持耳朵灵动颤动、尾巴简谐摆动、眨眼与头部微仰等自然生命律动。
- **零内存分配渲染引擎 (ZeroAllocRenderer)**：
  - 重构 `src/pet/anim/renderer.py`，实现视口内局部重绘与位图缓存，单帧渲染耗时优化至 0.08ms 以下（远低于 1.2ms 预算）。
- **动态注视追踪与物理振子**：
  - 引入 `physics.py` 动态简谐振子与鼠标注视眼球偏移算法，红崽眼神可灵动跟随鼠标微动。
  - 提供完整单元测试与基准套件 `tests/test_v3_verification.py`。

---

## [v3.0.0-video-skin] - 2026-09-04 (Branch: `v3.0-video-skin`)

### 映画级动态视频皮肤革命：红崽·秋之映画 (autumn_red_cinema)
- **从图片切片迈向真实动作视频驱动**：
  - 彻底打破过往基于静态原画切片与帧动画局限，基于用户提供的三段真实 AIGC 角色动作视频素材（`walk.mp4`, `walk&picked_up.mp4`, `walk&picked_up&fail.mp4`）进行映画级动作提取与重构。
  - **静态站立 (Idle)**：正面安定站立、小伞与红衣自然垂顺、双足稳立地平线。纯净单帧静态设计，彻底清除待机时无限循环抽搐的扰动，宛如精致手办静静守候。
  - **站立打招呼 (Greet)**：15 帧 8 FPS 独立高品质问候交互（安定站立 $\rightarrow$ 抬手招手问候 $\rightarrow$ 温柔放下双手 $\rightarrow$ 归于静态站立）。支持点击互动随机触发、待机极低频问候与右键菜单随时点播！
  - **撑伞漫步 (Walk)**：18 帧 6 FPS 经典步态循环，迈腿、摆尾与雨伞起伏律动天衣无缝。漫步走满步伐后稳健收步，自然回归静态站立。
  - **提溜挣扎 (Drag)**：12 帧 8 FPS 悬空扑腾动作，红斗篷帽子被鼠标光标精准提拽，小靴子在半空中呆萌扑腾挣扎，释放后落地即刻站稳。
  - **伞兵滑翔 (Fall)**：8 帧 8 FPS 雨伞降落伞轻盈滑降，发丝与大衣迎风向上飘拂，神态震撼呆萌，触碰任务栏瞬间安全着陆归于静态站立。
  - **元气互动 (Click)**：20 帧 8 FPS 完整动作弧光（欢快轻跃 $\rightarrow$ 眯眼甜笑 $\rightarrow$ 双脚着地稳踩地平线），动作播放完毕顺滑融入静态站立。
  - **伴侣静坐与熟睡 (Sit & Sleep)**：继承静谧守候节律，支持小靴子并拢静坐与长时抱尾熟睡。
- **做完动作必然静态站立规范**：
  - 无论是漫步巡逻走完、摸头跳跃互动完毕、高空伞降落地、鼠标提溜放下，还是从静坐/熟睡中被唤醒，**最终结束状态均 100% 自然平稳过渡到正面静态站立**。
  - **落地屈膝缓冲 (Land)**：8 帧 8 FPS 触地屈膝吸收冲击并自然挺身归于站立，彻底解决从空中掉落硬砸地平线的突兀 snap 阻塞感。
- **消除点击与拖拽阻塞感 (Zero Drag-Flicker on Click)**：
  - 彻底优化鼠标交互判定：按下左键不再瞬发提溜乱蹬动作，而是仅记录拖拽锚点；仅在光标实际移动距离大于 5 像素时才平滑激活 `drag`，单次点击 100% 呈现干净丝滑的点击/摸头交互。
- **待办事项与工业级生成提示词系统 (`todo/`)**：
  - 建立系统级 `todo/` 文件夹，输出《缺失动作视频需求清单与工业级生成提示词》（`01_missing_action_videos_prompts.md`），覆盖 6 组缺失视频的中英文工业级提示词、输入参考图路径、运镜背景规范与技术指标。
  - 建立《技术架构演进路线图》（`02_technical_roadmap.md`），规划 60 FPS 亚像素漫步、秋季落叶/雨滴粒子系统与 Windows 系统托盘深度集成。
- **项目级清理与规范化**：
  - 根目录启动脚本（`启动红崽桌宠.bat` 及调试版）直连统一入口 `run.py`。
  - 根目录历史过渡垫片（`pet_app.py`, `pet_window.py`, `skin_manager.py`）安全归档至 `archive/legacy_shims/`。
  - 清理 `raw_assets/autumn_red/` 下冗余重复图片，移除 `archive/raw_packages/` 中重复解压目录（保留原始压缩包）。
- **全隔离多媒体处理管线 (Isolated Media Pipeline)**：
  - 严格遵循环境隔离规范，创建独立的 `.venv_video` 专用多媒体处理虚拟环境，安装 `opencv-python`, `pillow`, `scipy`, `numpy`。
  - 主桌面宠物环境（`base`）保持 100% 纯净无污染，零新增运行时包负担。
  - 交付生产级批处理提取管线 `tools/video_pipeline/build_cinema_skin.py` 与 `requirements.txt`。

---

## [v2.4.0-companion-pacing] - 2026-09-04 (Branch: `v2.4-companion-pacing`)

### 核心体验重构：以陪伴为主，互动为辅
- **自主行为周期大幅拉长**：自主状态机决策间隔由过去的 2.5 秒拉长至 **9.0 ~ 18.0 秒**（静谧模式），彻底告别频繁踱步对用户视线余光的干扰。
- **降低踱步频率与步长**：站立漫步概率从 35% 缩减至 **10%**，单次漫步步数精简为 10~18 步，营造沉稳温和的巡视节奏。
- **多状态自然沉淀流转**：
  - 漫步结束停驻后，有 **55% 概率顺畅转入就地坐下**（`sit`）或站立呼吸（`idle`）。
  - 静坐状态下有 15% 概率轻柔蜷曲抱尾入睡（`sleep`），静坐与打盹总时长占比提升至 65%~70%。
- **自发低语降频**：自发气泡台词概率降低 80%，化作极低频的陪伴轻语，避免打扰用户专注。
- **交互唤醒零延迟**：无论红崽处于沉睡还是静坐，一旦用户点击摸头、长按拖拽提溜，100% 毫秒级唤醒互动，交互反馈灵敏丝滑。
- **新增「🕊️ 陪伴节律」调节菜单**：
  - 右键上下文菜单与托盘菜单新增「🕊️ 陪伴节律」档位选择：
    - `🌙 静谧守候 (少动多伴·推荐)`：长时静坐打盹，极少走动（默认推荐）。
    - `🍃 温柔从容 (偶尔踱步)`：适中走动频率（6~11 秒决策，20% 走动）。
    - `🐾 活泼巡逻 (活跃好动)`：高频巡视互动（3~6 秒决策，35% 走动）。
  - 用户配置实时写入 `config.json`，下次启动自动继承。

---

## [v2.3.0-engineering] - 2026-09-04 (Branch: `v2.3-engineering`)

### 工程化与模块化架构升级
- **标准 `src/pet` 模块化分层**：
  - `src/pet/app.py`：桌面宠物主程序生命周期与托盘调度。
  - `src/pet/window.py`：核心视窗与物理/行为状态机。
  - `src/pet/skin_manager.py`：皮肤图集发现、元数据解析与帧序列缓存。
  - `src/pet/config.py`：强类型配置管理与自动容错持久化。
  - `src/pet/ui/bubble.py`：独立对话气泡组件。
  - `src/pet/ui/menu.py`：解耦的右键上下文菜单与系统托盘菜单构建器。
- **100% 零破坏向后兼容保障**：
  - 根目录添加现代入口 `run.py`。
  - 根目录原有 `pet_app.py`、`pet_window.py`、`skin_manager.py` 保留透明重定向层，确保已有快捷方式、批处理文件（如 `启动.bat`）无需任何修改即可无缝启动。
- **冗余资产与历史脚本安全归档**：
  - 历史原始图集压缩包与未处理素材安全移至 `archive/raw_packages/`，保持 `skins/autumn_red/` 仅含生产必需的 `actions/` 与 `skin.json`。
  - 原型期废弃处理脚本安全归档至 `archive/legacy_tools/`。
  - 旧版提示词文件移入 `archive/legacy_prompts/`，最新完整提示词收口至 `docs/autumn_red_prompts.md`。
  - 根目录补充现代 Python 标准工程文件 `pyproject.toml`。

---

## [v2.2.0-natural-motion] - 2026-09-04 (Branch: `v2.2-natural-motion`)

### 核心特性与问题修复
- **彻底根治眨眼歪斜**：引入用户针对性生成的 1:1 水平正立闭眼面容（`idle_blink.png`），告别切片拼接畸变，呈现 100% 原画级甜美月牙闭眼笑。
- **彻底根治太空步反向移动**：纠正主窗口中的朝向镜像翻转逻辑（向右走镜像朝右，向左走保持朝左），脚步前行与位移矢量 1:1 严格对齐。
- **经典 4 帧漫步循环**：采用 `迈左腿(Contact L)` $\rightarrow$ `提右腿通过(Pass R)` $\rightarrow$ `迈右腿(Contact R)` $\rightarrow$ `提左腿通过(Pass L)` 的经典 2D 步态标准，告别两帧抽搐与滑步。
- **待机生命律动闭环**：12 帧 8 FPS 待机序列，包含睁眼守候、呼吸挺胸、大蓬松尾巴轻柔晃动（`idle_sway`）以及定时清脆眨眼。
- **新增常驻陪伴动作**：
  - 🪑 乖巧坐下 (`sit`)：小靴子并拢坐在任务栏静静陪伴。
  - 💤 抱尾打盹 (`sleep`)：长时间无操作时抱着蓬松大狼尾巴安稳熟睡。
- **超轻量节能架构**：全面优化至 3~8 FPS 状态机图集轮播与 30 FPS 物理，CPU 占用稳定在 0.1%~0.2%，彻底杜绝卡顿。
- **右键菜单动作点播**：支持在右键菜单中一键点播测试全部 7 种动作姿态。

---

## [v2.0.0-dynamic] - 2026-09-04 (Branch: `v2-dynamic-autumn-red`)

### 核心特性与迭代交付
- **全新动态角色皮肤**：基于秋雨落叶原画与用户 AIGC 交付素材，成功装配上线「红崽·秋雨落叶 (小红帽)」（`autumn_red`）。
- **真实动作序列与多帧动画**：
  - 待机 (Idle)：4 帧微风轻抚与呼吸起伏，单手撑小黄伞呆萌守候。
  - 漫步 (Walk)：4 帧左右腿交替迈步与轻跃循环，撑伞巡逻漫步。
  - 提溜 (Drag)：4 帧悬空晃动与物理摆动，雨靴扑腾、小黄伞紧抱。
  - 下落 (Fall)：3 帧迎风降落伞滑翔下坠，风吹发丝与衣摆。
  - 摸头点击 (Click)：4 帧开心跳跃伸小手抓落叶，眯眼欢笑蹭蹭。
- **生图工程手册**：在 `prompts/autumn_red_prompts.md` 中完整提供 6 组即拷即用提示词及 Midjourney `--cref` 一致性规范。
- **自动化流水线**：编写 `tools/build_autumn_skin.py`，实现高精度边缘抗锯齿 Alpha 抠图、视网膜级 440×480 画布居中与任务栏底部无缝对齐。
- **专属秋日温情台词**：新增落叶互动、撑伞避雨、水洼啪嗒等 8 句专属语音台词。

---

## [v1.0.0-static] - 2026-09-04 (Tag: `v1.0.0-static`)

### 初始版本特性
- 基于 PyQt6 / PySide6 的无边框、32 位 RGBA 原生透明桌面宠物窗口。
- 拟真重力下落与任务栏触底弹性碰撞物理系统。
- 随机自主踱步与屏幕边缘转向巡逻 AI。
- 摸头互动与半透明卡通气泡台词系统。
- 多皮肤热重载架构（`skins/prototype_red`, `skins/chibi_casual_red`）。
- 鼠标穿透（防误触模式）与 Windows 系统托盘常驻。
