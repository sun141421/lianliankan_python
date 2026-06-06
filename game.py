"""
连连看 (LianLianKan) — 使用大写字母作为元素，支持自定义盘面大小
用法:
    python game.py                    # 默认 8行 x 10列
    python game.py --rows 10 --cols 12
操作:
    鼠标点击选择方块，Alt+R 重新开始，Alt+H 提示，ESC 退出
"""

import argparse
import random
import sys
import time

import pygame

# ── 颜色 ──────────────────────────────────────────────
BG_COLOR        = (30, 30, 50)
CELL_BG         = (60, 60, 90)
CELL_BG_HOVER   = (80, 80, 120)
CELL_BG_SEL     = (100, 100, 160)
CELL_BG_HINT    = (90, 140, 90)
CELL_BG_MATCHED = (50, 180, 50)
LINE_COLOR      = (255, 255, 100)
TEXT_COLOR       = (220, 220, 255)
INFO_COLOR       = (180, 180, 200)

# ── 盘面默认参数 ──────────────────────────────────────
DEFAULT_ROWS = 8
DEFAULT_COLS = 10
CELL_SIZE    = 64
PADDING      = 4
BORDER       = CELL_SIZE   # 四周额外留一圈，供盘外连线显示
FPS          = 60

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def generate_board(rows, cols):
    """生成一个 rows x cols 的棋盘，每个字母成对出现，保证可完全消除。"""
    total = rows * cols
    if total % 2 != 0:
        raise ValueError("盘面格子总数必须为偶数")

    pair_count = total // 2
    # 随机选字母填满，每种出现2次
    pool = []
    for i in range(pair_count):
        pool.append(LETTERS[i % len(LETTERS)])
    pool = pool + pool
    random.shuffle(pool)

    board = []
    for r in range(rows):
        board.append(pool[r * cols : (r + 1) * cols])
    return board


# ── 路径检测（最多两个拐角） ──────────────────────────
def can_connect(board, rows, cols, r1, c1, r2, c2):
    """
    检测 (r1,c1) 和 (r2,c2) 之间能否通过 ≤2 拐角的折线连接。
    返回路径点列表 [(r,c), ...] 或 None。
    """
    if r1 == r2 and c1 == c2:
        return None
    if board[r1][c1] is None or board[r2][c2] is None:
        return None
    if board[r1][c1] != board[r2][c2]:
        return None

    # 0 拐角：同行或同列且中间无障碍
    path = _straight_line(board, rows, cols, r1, c1, r2, c2)
    if path is not None:
        return path

    # 1 拐角：找一个中间点，两条直角边都畅通
    for mid_r, mid_c in _one_turn_candidates(rows, cols, r1, c1, r2, c2):
        if _is_empty_or_endpoint(board, mid_r, mid_c, r1, c1, r2, c2):
            p1 = _straight_line(board, rows, cols, r1, c1, mid_r, mid_c, allow_end=True)
            if p1 is not None:
                p2 = _straight_line(board, rows, cols, mid_r, mid_c, r2, c2, allow_end=True)
                if p2 is not None:
                    return p1 + p2[1:]

    # 2 拐角：扩展搜索
    # 沿 r1 的行向左右延伸，再沿 c2 的列上下延伸
    for mid1_c in range(-1, cols + 1):
        if mid1_c == c1:
            continue
        mid1 = (r1, mid1_c)
        mid2 = (r2, mid1_c)
        if not _is_empty_or_endpoint(board, mid1[0], mid1[1], r1, c1, r2, c2):
            continue
        if not _is_empty_or_endpoint(board, mid2[0], mid2[1], r1, c1, r2, c2):
            continue
        p1 = _straight_line(board, rows, cols, r1, c1, mid1[0], mid1[1], allow_end=True)
        if p1 is None:
            continue
        p2 = _straight_line(board, rows, cols, mid1[0], mid1[1], mid2[0], mid2[1], allow_end=True)
        if p2 is None:
            continue
        p3 = _straight_line(board, rows, cols, mid2[0], mid2[1], r2, c2, allow_end=True)
        if p3 is not None:
            return p1 + p2[1:] + p3[1:]

    # 沿 c1 的列上下延伸，再沿 r2 的行左右延伸
    for mid1_r in range(-1, rows + 1):
        if mid1_r == r1:
            continue
        mid1 = (mid1_r, c1)
        mid2 = (mid1_r, c2)
        if not _is_empty_or_endpoint(board, mid1[0], mid1[1], r1, c1, r2, c2):
            continue
        if not _is_empty_or_endpoint(board, mid2[0], mid2[1], r1, c1, r2, c2):
            continue
        p1 = _straight_line(board, rows, cols, r1, c1, mid1[0], mid1[1], allow_end=True)
        if p1 is None:
            continue
        p2 = _straight_line(board, rows, cols, mid1[0], mid1[1], mid2[0], mid2[1], allow_end=True)
        if p2 is None:
            continue
        p3 = _straight_line(board, rows, cols, mid2[0], mid2[1], r2, c2, allow_end=True)
        if p3 is not None:
            return p1 + p2[1:] + p3[1:]

    return None


def _is_empty_or_endpoint(board, r, c, r1, c1, r2, c2):
    """该位置为空（含盘外边界）或是两个端点之一。"""
    if r < 0 or r >= len(board) or c < 0 or c >= len(board[0]):
        return True  # 盘外边界视为空
    if (r == r1 and c == c1) or (r == r2 and c == c2):
        return True
    return board[r][c] is None


def _straight_line(board, rows, cols, r1, c1, r2, c2, allow_end=False):
    """检查同行或同列的两点之间能否直连，返回路径或 None。"""
    if r1 != r2 and c1 != c2:
        return None
    points = []
    if r1 == r2:
        step = 1 if c2 > c1 else -1
        for c in range(c1, c2 + step, step):
            if not allow_end or (c != c1 and c != c2):
                if not _is_empty_or_endpoint(board, r1, c, r1, c1, r2, c2):
                    return None
            points.append((r1, c))
    else:
        step = 1 if r2 > r1 else -1
        for r in range(r1, r2 + step, step):
            if not allow_end or (r != r1 and r != r2):
                if not _is_empty_or_endpoint(board, r, c1, r1, c1, r2, c2):
                    return None
            points.append((r, c1))
    return points


def _one_turn_candidates(rows, cols, r1, c1, r2, c2):
    """生成 1 拐角的候选中间点。"""
    yield (r1, c2)
    yield (r2, c1)


# ── 提示功能 ─────────────────────────────────────────
def find_hint(board, rows, cols):
    """找到一对可消除的方块。"""
    positions = []
    for r in range(rows):
        for c in range(cols):
            if board[r][c] is not None:
                positions.append((r, c))
    for i, (r1, c1) in enumerate(positions):
        for r2, c2 in positions[i + 1:]:
            if board[r1][c1] == board[r2][c2]:
                if can_connect(board, rows, cols, r1, c1, r2, c2):
                    return (r1, c1, r2, c2)
    return None


# ── 主游戏 ────────────────────────────────────────────
class Game:
    def __init__(self, rows, cols):
        self.rows = rows
        self.cols = cols
        self.reset()

        self.win_w = cols * CELL_SIZE + PADDING * 2 + BORDER * 2
        info_h = 60
        self.win_h = rows * CELL_SIZE + PADDING * 2 + info_h + BORDER * 2
        self.info_h = info_h

        pygame.init()
        self.screen = pygame.display.set_mode((self.win_w, self.win_h))
        pygame.display.set_caption("连连看 LianLianKan")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("microsoftyahei,arial", 28, bold=True)
        self.small_font = pygame.font.SysFont("microsoftyahei,arial", 18)
        self.info_font = pygame.font.SysFont("microsoftyahei,arial", 20)

    def reset(self):
        self.board = generate_board(self.rows, self.cols)
        self.selected = None        # (r, c) 或 None
        self.path_anim = None       # 动画路径
        self.path_anim_start = 0
        self.score = 0
        self.message = ""
        self.hint_cells = None      # 提示高亮

    def _shuffle_board(self):
        """保留当前盘面上的字母，随机重排位置。"""
        vals = [self.board[r][c] for r in range(self.rows) for c in range(self.cols) if self.board[r][c] is not None]
        random.shuffle(vals)
        idx = 0
        for r in range(self.rows):
            for c in range(self.cols):
                if self.board[r][c] is not None:
                    self.board[r][c] = vals[idx]
                    idx += 1

    def _check_shuffle(self):
        """如果盘面没有可消除的配对，自动洗牌并提示。"""
        if self.check_win():
            return
        if not find_hint(self.board, self.rows, self.cols):
            self._shuffle_board()
            self.message = "无可用配对，已自动洗牌"

    def cell_rect(self, r, c):
        x = BORDER + PADDING + c * CELL_SIZE
        y = BORDER + PADDING + r * CELL_SIZE
        return pygame.Rect(x, y, CELL_SIZE, CELL_SIZE)

    def cell_inner_rect(self, r, c):
        x = BORDER + PADDING + c * CELL_SIZE + 2
        y = BORDER + PADDING + r * CELL_SIZE + 2
        return pygame.Rect(x, y, CELL_SIZE - 4, CELL_SIZE - 4)

    def pos_to_cell(self, mx, my):
        c = (mx - BORDER - PADDING) // CELL_SIZE
        r = (my - BORDER - PADDING) // CELL_SIZE
        if 0 <= r < self.rows and 0 <= c < self.cols:
            return r, c
        return None

    def click(self, r, c):
        if self.board[r][c] is None:
            return

        self.hint_cells = None

        if self.selected is None:
            self.selected = (r, c)
            self.message = ""
            return

        sr, sc = self.selected
        if sr == r and sc == c:
            self.selected = None
            return

        if self.board[sr][sc] != self.board[r][c]:
            self.message = "不同字母，无法消除"
            self.selected = (r, c)
            return

        path = can_connect(self.board, self.rows, self.cols, sr, sc, r, c)
        if path:
            self.path_anim = path
            self.path_anim_start = time.time()
            self.board[sr][sc] = None
            self.board[r][c] = None
            self.score += 10
            self.message = ""
            self._check_shuffle()
        else:
            self.message = "无法连接"
            self.selected = (r, c)
            return

        self.selected = None

    def check_win(self):
        for r in range(self.rows):
            for c in range(self.cols):
                if self.board[r][c] is not None:
                    return False
        return True

    def draw(self):
        self.screen.fill(BG_COLOR)

        now = time.time()

        # 画方块
        for r in range(self.rows):
            for c in range(self.cols):
                val = self.board[r][c]
                rect = self.cell_inner_rect(r, c)

                if val is None:
                    continue

                color = CELL_BG
                if self.hint_cells and (r, c) in self.hint_cells:
                    color = CELL_BG_HINT
                elif self.selected == (r, c):
                    color = CELL_BG_SEL
                pygame.draw.rect(self.screen, color, rect, border_radius=6)

                txt = self.font.render(val, True, TEXT_COLOR)
                txt_rect = txt.get_rect(center=rect.center)
                self.screen.blit(txt, txt_rect)

        # 画连接路径动画
        if self.path_anim and now - self.path_anim_start < 0.4:
            progress = (now - self.path_anim_start) / 0.4
            alpha = int(255 * (1 - progress))
            draw_points = []
            for rr, cc in self.path_anim:
                x = BORDER + PADDING + cc * CELL_SIZE + CELL_SIZE // 2
                y = BORDER + PADDING + rr * CELL_SIZE + CELL_SIZE // 2
                draw_points.append((x, y))
            if len(draw_points) >= 2:
                line_col = (LINE_COLOR[0], LINE_COLOR[1], LINE_COLOR[2])
                pygame.draw.lines(self.screen, line_col, False, draw_points, 3)
        elif self.path_anim and now - self.path_anim_start >= 0.4:
            self.path_anim = None

        # 信息栏
        info_y = BORDER + PADDING + self.rows * CELL_SIZE + BORDER
        pygame.draw.rect(self.screen, (20, 20, 40), (0, info_y, self.win_w, self.info_h))

        score_txt = self.info_font.render(f"得分: {self.score}", True, INFO_COLOR)
        self.screen.blit(score_txt, (10, info_y + 6))

        # 操作提示居中
        title_txt = self.small_font.render("Alt+R:重新开始  Alt+H:提示  ESC:退出", True, (100, 100, 130))
        self.screen.blit(title_txt, (self.win_w // 2 - title_txt.get_width() // 2, info_y + 6))

        # 剩余放右边
        remaining = sum(1 for r in range(self.rows) for c in range(self.cols) if self.board[r][c] is not None)
        rem_txt = self.info_font.render(f"剩余: {remaining}", True, INFO_COLOR)
        self.screen.blit(rem_txt, (self.win_w - 120, info_y + 6))

        # 错误消息放第二行，与上面错开
        if self.message:
            msg_txt = self.info_font.render(self.message, True, (255, 100, 100))
            self.screen.blit(msg_txt, (10, info_y + 28))

        if self.check_win():
            overlay = pygame.Surface((self.win_w, self.win_h), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 120))
            self.screen.blit(overlay, (0, 0))
            win_font = pygame.font.SysFont("microsoftyahei,arial", 48, bold=True)
            win_txt = win_font.render("恭喜通关!", True, (255, 255, 100))
            win_rect = win_txt.get_rect(center=(self.win_w // 2, self.win_h // 2 - 20))
            self.screen.blit(win_txt, win_rect)
            hint_txt = self.info_font.render("按 Alt+R 重新开始", True, (200, 200, 200))
            hint_rect = hint_txt.get_rect(center=(self.win_w // 2, self.win_h // 2 + 30))
            self.screen.blit(hint_txt, hint_rect)

        pygame.display.flip()

    def run(self):
        running = True
        while running:
            self.clock.tick(FPS)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_r and (event.mod & pygame.KMOD_ALT):
                        self.reset()
                    elif event.key == pygame.K_h and (event.mod & pygame.KMOD_ALT):
                        hint = find_hint(self.board, self.rows, self.cols)
                        if hint:
                            r1, c1, r2, c2 = hint
                            self.hint_cells = {(r1, c1), (r2, c2)}
                            self.message = f"提示: ({r1},{c1}) ↔ ({r2},{c2})"
                        else:
                            self._shuffle_board()
                            self.message = "无可用配对，已自动洗牌"
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    cell = self.pos_to_cell(*event.pos)
                    if cell:
                        if not self.check_win():
                            self.click(*cell)

            self.draw()

        pygame.quit()


def main():
    parser = argparse.ArgumentParser(description="连连看游戏")
    parser.add_argument("--rows", type=int, default=DEFAULT_ROWS, help="盘面行数 (默认8)")
    parser.add_argument("--cols", type=int, default=DEFAULT_COLS, help="盘面列数 (默认10)")
    args = parser.parse_args()

    if args.rows * args.cols % 2 != 0:
        print("错误: 行数 x 列数 必须为偶数")
        sys.exit(1)

    game = Game(args.rows, args.cols)
    game.run()


if __name__ == "__main__":
    main()
