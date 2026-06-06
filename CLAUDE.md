# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

连连看 (LianLianKan) — a matching puzzle game built with Python + Pygame. Players click pairs of identical letters to eliminate them, connected by paths with at most two turns. Single-file application (`game.py`).

## Commands

```bash
# Setup (create venv + install deps)
python -m venv venv
venv/Scripts/pip install -r requirements.txt

# Run
venv/Scripts/python game.py                         # default 8×10 board
venv/Scripts/python game.py --rows 10 --cols 12     # custom size

# Controls
Alt+R = restart, Alt+H = hint, ESC = quit, Mouse = select cells
```

## Packaging

Run `build.bat` to build a standalone exe via PyInstaller. Output: `dist/lianliankan.exe`.

## Architecture

Everything lives in `game.py`. Key sections:

- **`generate_board()`** — Creates a rows×cols board with paired random letters (A–Z), ensures total cells are even.
- **Path detection** (`can_connect`, `_straight_line`, `_is_empty_or_endpoint`) — Core algorithm checking if two cells connect via ≤2 corner turns through empty space. Supports virtual boundary cells at r=-1, r=rows, c=-1, c=cols for outer-edge paths.
- **`find_hint()`** — Scans all remaining pairs to find a valid connection.
- **`Game` class** — Manages state, input, rendering, and auto-shuffle logic.

## Layout Constants

- `BORDER = CELL_SIZE` — Extra margin around the board so connection lines drawing through virtual boundary points (outside the grid) are visible in the window.
- `PADDING = 4` — Small gap inside the board area.
- Window size: `(cols*CELL_SIZE + PADDING*2 + BORDER*2, rows*CELL_SIZE + PADDING*2 + info_h + BORDER*2)`.
- All pixel coordinate calculations (cells, lines, mouse hit-testing) must include `BORDER + PADDING` offset to stay aligned.

## Game Mechanics

- No-match auto-shuffle: after each elimination or Alt+H key press, if no valid pairs remain, remaining letters are shuffled in-place and a message is shown.
- Board must have even number of cells (`rows * cols % 2 == 0`).
- Path animation displays for 0.4 seconds after successful match.
