# MENG: IRON FRONT

`MENG: IRON FRONT` 是一个使用 Python 与 `pygame-ce` 开发的 2D 俯视角科幻坦克游戏。当前完成 **Stage 2 — Player Combat & Weapon System**：在 Stage 1 框架上加入 MENG-01 主炮、对象池炮弹和完整射击反馈。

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
