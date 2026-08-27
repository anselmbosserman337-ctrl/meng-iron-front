# MENG: IRON FRONT — PAPER GARDEN

> 卡通手账贴纸风 2D 俯视坦克动作游戏 Demo（Vertical Slice）。

`MENG: IRON FRONT` 是一个用 Python + `pygame-ce` 开发的 2D 俯视角坦克游戏，
主角 **Commander MENG** 要在「Paper Garden」手账页面上顶住三波涂鸦敌人，
击败最终 Boss **THE ERASER KING（橡皮大王）**，守住这一页。

完整体验流程：

```
MAIN MENU → MISSION INTRO → PAPER GARDEN → WAVE 1 → WAVE 2
→ UPGRADES → WAVE 3 → THE ERASER KING → MISSION COMPLETE → RESULT PAGE
```

支持 **桌面浏览器** 与 **手机浏览器（横屏）**，主体代码保持 Python / pygame-ce，
可通过 `pygbag` 打包为纯网页（无需任何外部素材或音频文件）。

---

## 玩法

- 三波敌人：**FIRST DOODLES** / **STICKER STORM** / **RED INK ATTACK**
- 第二波清空后获得 **HEART STICKER** 小幅回血
- 击杀掉落 **Energy Stars**，积累经验触发 **升级**（伤害 / 射速 / 弹速 / 双发 / 最大生命 / 减伤 / 拾取范围）
- 最终 Boss **橡皮大王**：三连射、星形爆发、重炮（蓄力）、半血进入 Phase 2
- 通关结算：SCORE / KILLS / TIME / DAMAGE TAKEN / LEVEL REACHED / UPGRADES

---

## Desktop 操作

| 操作 | 按键 |
| --- | --- |
| 移动 | `WASD` / 方向键 |
| 瞄准 | 鼠标 |
| 射击 | 鼠标左键（按住连射） |
| 暂停 | `ESC` |
| 调试 HUD | `F3`（Web / 手机默认关闭） |
| 升级选择 | `1` / `2` / `3` 或鼠标点击卡片 |
| 跳过开场/预警 | 任意键 / 点击 |
| 主菜单 | START MISSION / HOW TO PLAY / SETTINGS |

## Mobile 操作（横屏 16:9）

| 操作 | 触控 |
| --- | --- |
| 移动 | 左下 **虚拟摇杆**（含死区、归一化） |
| 瞄准 | 右半屏触摸方向 |
| 射击 | 右下 **FIRE 按钮**（按住连射） |
| 暂停 | 右上 **PAUSE 按钮** |
| 升级 / 重试 / 再玩 | 直接点卡片或按钮（足够大，无需 hover） |

手机竖屏时显示 **ROTATE YOUR DEVICE** 提示，不会硬压 UI。
左手移动与右手瞄准/开火支持**多点触控同时进行**。

---

## 环境要求

- Python 3.11+
- pygame-ce 2.5+（开发/本地运行）
- pygbag 0.9+（仅 Web 打包需要）

## 安装

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate  # macOS / Linux
python -m pip install -r requirements.txt
```

## 本地运行

```bash
python main.py
```

## Web 构建（pygbag）

```bash
python -m pygbag --exclude .venv .
```

构建产物位于 `build/web/`，可直接用任意静态服务器托管：

```bash
cd build/web
python -m http.server 8000
# 浏览器打开 http://localhost:8000
```

> 注意：打包时必须排除 `.venv`，否则 pygame 自带的示例音频会触发格式校验错误。
> 本作**不依赖任何外部音频文件**——所有音效由代码在内存中合成（Web 自动播放策略下，
> 首次用户交互后才初始化混音器，缺音频也绝不会崩溃）。

## 部署

可部署到 **GitHub Pages / Netlify** 等任意静态托管。
若无远程发布凭证，本地 `build/web/` 即为完整可部署产物。

---

## 架构概览

```
main.py                 # 入口：asyncio.run(main()) → Game.run()（await asyncio.sleep(0) 兼容 pygbag）
game/game.py            # 主控制器：状态机、事件分发、渲染、缩放、触控 UI、竖屏提示
game/constants.py       # GameState 枚举（含 MISSION_COMPLETE）
game/settings.py        # 所有颜色 / 数值常量（手账调色板、触控几何、音频、波次）
systems/combat_system.py# 战斗协调（玩家射击、敌人、Boss、碰撞、反馈、音效触发）
systems/level_manager.py# 数据驱动波次状态机 + 三波 + 中场回血 + Boss 预警/战斗
systems/paper_garden.py # 奶油手账纸背景（预渲染缓存 Surface，每帧只 blit）
systems/audio_manager.py# 轻量 Web 安全音频（内存合成 WAV，模块级单例 sfx()）
systems/spawn_system.py # 安全边缘生成点
entities/player.py      # 玩家坦克（程序绘制，薄荷绿 + 白色贴纸描边）
entities/enemy.py       # Scout / Striker / Heavy（程序绘制，手账风）
entities/boss.py        # THE ERASER KING（复用共享弹池 / 碰撞 / 反馈）
entities/projectile.py  # 星形能量炮弹（玩家）/ 珊瑚贴纸弹（敌人、Boss）
effects/combat_feedback.py # 池化命中 / 爆炸 / 漂浮伤害（星、纸屑、奶油闪光，无写实火焰）
input/input_manager.py  # 键鼠 + 触控抽象（movement / aim / fire）
input/touch_manager.py  # 虚拟摇杆 + 瞄准 + 开火（多点触控安全）
ui/                     # 主菜单（手账化 + HOW TO PLAY + SETTINGS）、HUD、暂停、升级、结算、任务卡
tests/                  # Stage 1-7 自动化测试 + 压力测试（pytest 真实执行）
```

### 设计要点

- **1280×720 逻辑分辨率**，渲染到逻辑 Surface 后按比例缩放铺满窗口（响应式）。
- **对象池**：炮弹 128 / 敌人 64 / 拾取 64，全程零运行时分配。
- **Web 兼容**：async 主循环、项目相对路径、无阻塞 sleep、无 Windows-only 依赖、无外部素材。
- **美术统一**：全部程序绘制，奶油纸 + 粉格 + 薄荷绿 + 珊瑚 + 墨棕线稿 + 星星贴纸。
- **降级安全**：缺图 / 缺音频 / 缺字体都不崩溃。

---

## 素材说明（Asset Note）

项目目录下 `assets/` 中的 PNG 均为 **24-bit RGB、无 alpha 通道**，棋盘格/白边为画面
内容而非透明。经审计，自动抠图风险高（易误删白色贴纸描边），且透视插画/贴纸表不适合
作为俯视 gameplay sprite。**因此本作所有视觉均采用程序化绘制（procedural fallback）**，
不依赖任何外部图片或音频资源，保证跨平台与 Web 一致性与稳定性。

---

## 测试

所有测试必须用 **pytest 真实执行**（早期仅 `python -m tests.X` 不会真正运行断言）：

```bash
.venv\Scripts\python.exe -m pytest tests/test_stage6.py -v
.venv\Scripts\python.exe -m pytest tests/test_stage7.py -v
.venv\Scripts\python.exe -m tests.smoke_test
.venv\Scripts\python.exe -m tests.stress_stage6
```

覆盖：Stage 1-6 回归、玩家/敌人程序化降级、触控移动/瞄准/开火/多点触控、移动端暂停、
触控选升级 / 重试 / 再玩、竖屏提示、桌面输入、响应式缩放、相对资源路径、缺音频降级、
缓存背景、Web 安全重置、完整通关流程、compileall。

---

© MENG: IRON FRONT — PAPER GARDEN. 一个精致完整的 Vertical Slice Demo。
