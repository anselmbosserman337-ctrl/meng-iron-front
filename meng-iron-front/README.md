# MENG: IRON FRONT

`MENG: IRON FRONT` 是一个使用 Python 与 `pygame-ce` 开发的 2D 俯视角坦克游戏。当前完成 **Stage 3 — Enemy, Collision & Damage System**：在已有玩家武器系统上加入三类敌人和完整击杀闭环。

## 环境要求

- Python 3.11 或更高版本
- pygame-ce 2.5+

## 安装

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

macOS / Linux 激活虚拟环境：

```bash
source .venv/bin/activate
```

## 启动

```bash
python main.py
```

## Stage 1 操作

- `WASD` / 方向键：移动
- 鼠标：瞄准炮塔
- 鼠标左键：单击或按住连续射击
- `ESC`：暂停 / 恢复
- `F3`：显示 / 隐藏 Debug HUD
- 主菜单：START MISSION / SETTINGS / EXIT

## Web 兼容设计

主循环采用 `asyncio` 并在每帧执行 `await asyncio.sleep(0)`，为后续 `pygbag` 浏览器部署保留兼容基础。游戏使用 1280×720 内部逻辑分辨率，并按窗口尺寸等比例缩放。

## Stage 1 测试

```bash
python -m tests.smoke_test
```

## Stage 2 功能

- 独立 Weapon 与稳定射速冷却
- 128 发固定容量 Projectile Pool
- 炮口坐标生成的蓝紫等离子炮弹
- 短能量尾迹、枪口闪光和炮管后坐
- 独立 Camera render offset 与轻微屏幕震动
- 暂停冻结战斗模拟，重新开始清空所有战斗状态
- F3 HUD 显示炮弹数、池容量、冷却和炮塔角度
- 无外部素材时继续使用程序绘制的 MENG-01

Stage 2 自动测试：

```bash
python -m tests.test_stage2
```

## Stage 3 功能

- `SCOUT`：20 HP、150 Speed、18 Radius、100 Score，快速直接追踪。
- `STRIKER`：45 HP、100 Speed、24 Radius、200 Score，稳定追踪并轻微横向摆动。
- `HEAVY`：100 HP、55 Speed、34 Radius、400 Score，缓慢转向并持续施压。
- 64 个固定容量 Enemy Pool、地图边缘安全生成和 12 个常规活跃敌人上限。
- 敌人之间轻量分离，且不会与玩家无限重叠；Stage 3 不造成接触伤害。
- Player Projectile 到 Enemy 的扫掠圆形碰撞、单目标命中回收、HP 与死亡处理。
- 奶油白命中闪光、漂浮伤害数字、细 HP 条和卡通手账贴纸风爆炸。
- 敌人死亡触发轻量分级震动，并更新 `SCORE` 与 `KILLS`。
- F3 HUD 显示敌人池、生成冷却、三类敌人计数和碰撞检查数。
- 暂停冻结全部战斗计时器；重新开始或返回菜单清空敌人、反馈、分数和击杀数。
- 可选敌人 PNG 缺失或加载失败时，自动使用粉彩贴纸风程序绘制。

Stage 3 自动测试和压力测试：

```bash
python -m tests.test_stage3
python -m tests.stress_stage3
python -m compileall .
```

Stage 3 明确不包含敌人射击、玩家生命、接触伤害、Boss 或正式关卡；这些功能留待后续阶段。
