# 连连看 (LianLianKan)

基于 Python + Pygame 的连连看小游戏。点击两个相同的字母方块进行消除，方块之间可通过最多两个拐角的折线路径连接即可消除。

## 安装与运行

```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境 (Windows)
venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 运行游戏
python game.py
```

## 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--rows` | 盘面行数 | 8 |
| `--cols` | 盘面列数 | 10 |

```bash
python game.py                          # 默认 8x10
python game.py --rows 10 --cols 12      # 自定义 10x12
python game.py --rows 6 --cols 8        # 自定义 6x8
```

> 行数 x 列数必须为偶数。

## 操作说明

| 操作 | 说明 |
|------|------|
| 鼠标左键 | 选择/消除方块 |
| `Alt+R` | 重新开始 |
| `Alt+H` | 提示（高亮一对可消除的方块） |
| `ESC` | 退出游戏 |

## 游戏规则

1. 点击选中一个方块（高亮显示），再点击另一个相同字母的方块
2. 若两者之间存在一条最多经过两个拐角的折线路径，且路径上无其他方块阻挡，则成功消除
3. 消除后得分 +10
4. 当没有可消除的配对时，自动洗牌重排剩余方块
5. 消除全部方块即为通关

## 打包为 EXE

双击运行 `build.bat`，打包完成后在 `dist/` 目录生成 `lianliankan.exe`。

## 环境要求

- Python 3.10+
- pygame >= 2.5.0
