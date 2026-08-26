# MENG: IRON FRONT

`MENG: IRON FRONT` 是一个使用 Python 与 `pygame-ce` 开发的 2D 俯视角科幻坦克游戏。本版本为 **Stage 1 — Core Framework**，包含主菜单、状态系统、原型战场、玩家移动、鼠标瞄准、暂停菜单和 Debug HUD。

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
- `ESC`：暂停 / 恢复
- `F3`：显示 / 隐藏 Debug HUD
- 主菜单：START MISSION / SETTINGS / EXIT

## Web 兼容设计

主循环采用 `asyncio` 并在每帧执行 `await asyncio.sleep(0)`，为后续 `pygbag` 浏览器部署保留兼容基础。游戏使用 1280×720 内部逻辑分辨率，并按窗口尺寸等比例缩放。

## Stage 1 测试

```bash
python -m tests.smoke_test
```
