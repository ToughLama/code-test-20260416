"""
贪吃蛇游戏 - Snake Game
使用 pygame 实现的经典贪吃蛇游戏

操作方式:
  方向键 / WASD  控制蛇的移动方向
  R              游戏结束后重新开始
  ESC            退出游戏
"""

import pygame
import random
import os
from collections import deque
from enum import Enum

# ─── 常量 ─────────────────────────────────────────────────────────────────────

COLS = 30          # 横向格子数
ROWS = 30          # 纵向格子数
CELL = 20          # 每格像素大小
STATUS_H = 60      # 底部状态栏高度

WIN_W = COLS * CELL            # 窗口宽度 = 600
WIN_H = ROWS * CELL + STATUS_H # 窗口高度 = 660

FPS_INIT = 8       # 初始帧率（蛇速）
FPS_MAX  = 20      # 最高帧率
SCORE_PER_FOOD = 10
SPEED_UP_EVERY = 50  # 每增加多少分提速一次

HIGHSCORE_FILE = os.path.join(os.path.dirname(__file__), "highscore.txt")

# ─── 颜色 ─────────────────────────────────────────────────────────────────────

BLACK      = (  0,   0,   0)
BG_COLOR   = ( 15,  15,  15)   # 深黑背景
GRID_COLOR = ( 25,  25,  25)   # 网格线
HEAD_COLOR = ( 39, 174,  96)   # 深绿 - 蛇头
BODY_COLOR = ( 88, 214, 141)   # 浅绿 - 蛇身
FOOD_COLOR = (231,  76,  60)   # 红色 - 食物
FOOD_GLOW  = (192,  57,  43)   # 食物边框
STATUS_BG  = ( 20,  20,  20)   # 状态栏背景
WHITE      = (255, 255, 255)
GRAY       = (150, 150, 150)
YELLOW     = (241, 196,  15)

# ─── 方向枚举 ─────────────────────────────────────────────────────────────────

class Direction(Enum):
    UP    = (0, -1)
    DOWN  = (0,  1)
    LEFT  = (-1, 0)
    RIGHT = (1,  0)

    @property
    def opposite(self):
        opposites = {
            Direction.UP:    Direction.DOWN,
            Direction.DOWN:  Direction.UP,
            Direction.LEFT:  Direction.RIGHT,
            Direction.RIGHT: Direction.LEFT,
        }
        return opposites[self]

# ─── 蛇 ───────────────────────────────────────────────────────────────────────

class Snake:
    def __init__(self):
        # 初始位置：屏幕中央，向右，长度为 3
        cx, cy = COLS // 2, ROWS // 2
        self.body: deque[tuple[int, int]] = deque([
            (cx, cy),
            (cx - 1, cy),
            (cx - 2, cy),
        ])
        self.direction = Direction.RIGHT
        self._next_dir = Direction.RIGHT
        self._grow = False

    @property
    def head(self) -> tuple[int, int]:
        return self.body[0]

    def change_direction(self, new_dir: Direction):
        """改变方向（禁止反向，对比缓冲方向防止快速双向输入）"""
        if new_dir != self._next_dir.opposite:
            self._next_dir = new_dir

    def move(self) -> bool:
        """
        移动蛇一步。
        返回 True 表示正常移动，False 表示撞墙或咬自身（游戏结束）。
        """
        self.direction = self._next_dir
        dx, dy = self.direction.value
        hx, hy = self.head
        new_head = (hx + dx, hy + dy)

        # 撞墙检测
        if not (0 <= new_head[0] < COLS and 0 <= new_head[1] < ROWS):
            return False

        # 插入新头部
        self.body.appendleft(new_head)

        # 咬自身检测（不含尾部，因为尾部即将移走）
        if new_head in list(self.body)[1:-1]:
            return False

        # 移除尾部（除非正在生长）
        if self._grow:
            self._grow = False
        else:
            self.body.pop()

        return True

    def grow(self):
        """标记下次移动时增长"""
        self._grow = True

    def occupies(self, pos: tuple[int, int]) -> bool:
        return pos in self.body

# ─── 食物 ─────────────────────────────────────────────────────────────────────

class Food:
    def __init__(self, snake: Snake):
        self.position: tuple[int, int] = (0, 0)
        self.respawn(snake)

    def respawn(self, snake: Snake):
        """在不与蛇重叠的随机位置生成食物"""
        all_cells = {(c, r) for c in range(COLS) for r in range(ROWS)}
        snake_cells = set(snake.body)
        empty = list(all_cells - snake_cells)
        if empty:
            self.position = random.choice(empty)

# ─── 游戏状态 ─────────────────────────────────────────────────────────────────

class GameState(Enum):
    START     = "start"
    PLAYING   = "playing"
    GAME_OVER = "game_over"

# ─── 主游戏类 ─────────────────────────────────────────────────────────────────

class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIN_W, WIN_H))
        pygame.display.set_caption("贪吃蛇 Snake")
        self.clock = pygame.time.Clock()

        # 字体
        self.font_large  = pygame.font.SysFont("Arial", 48, bold=True)
        self.font_medium = pygame.font.SysFont("Arial", 28, bold=True)
        self.font_small  = pygame.font.SysFont("Arial", 20)

        self.high_score = self._load_high_score()
        self._init_game()

    # ── 初始化 / 重置 ──────────────────────────────────────────────────────────

    def _init_game(self):
        self.snake  = Snake()
        self.food   = Food(self.snake)
        self.score  = 0
        self.state  = GameState.START

    def _reset(self):
        self._init_game()
        self.state = GameState.PLAYING

    # ── 高分持久化 ─────────────────────────────────────────────────────────────

    def _load_high_score(self) -> int:
        try:
            with open(HIGHSCORE_FILE, "r") as f:
                return int(f.read().strip())
        except (FileNotFoundError, ValueError):
            return 0

    def _save_high_score(self):
        with open(HIGHSCORE_FILE, "w") as f:
            f.write(str(self.high_score))

    # ── 速度计算 ───────────────────────────────────────────────────────────────

    def _get_fps(self) -> int:
        extra = (self.score // SPEED_UP_EVERY) * 2
        return min(FPS_INIT + extra, FPS_MAX)

    # ── 事件处理 ───────────────────────────────────────────────────────────────

    def _handle_events(self):
        key_dir_map = {
            pygame.K_UP:    Direction.UP,
            pygame.K_DOWN:  Direction.DOWN,
            pygame.K_LEFT:  Direction.LEFT,
            pygame.K_RIGHT: Direction.RIGHT,
            pygame.K_w:     Direction.UP,
            pygame.K_s:     Direction.DOWN,
            pygame.K_a:     Direction.LEFT,
            pygame.K_d:     Direction.RIGHT,
        }

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False  # 退出

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False  # 退出

                if self.state == GameState.START:
                    self.state = GameState.PLAYING

                elif self.state == GameState.PLAYING:
                    if event.key in key_dir_map:
                        self.snake.change_direction(key_dir_map[event.key])

                elif self.state == GameState.GAME_OVER:
                    if event.key == pygame.K_r:
                        self._reset()

        return True

    # ── 更新逻辑 ───────────────────────────────────────────────────────────────

    def _update(self):
        if self.state != GameState.PLAYING:
            return

        alive = self.snake.move()
        if not alive:
            # 游戏结束
            if self.score > self.high_score:
                self.high_score = self.score
                self._save_high_score()
            self.state = GameState.GAME_OVER
            return

        # 吃到食物
        if self.snake.head == self.food.position:
            self.snake.grow()
            self.score += SCORE_PER_FOOD
            self.food.respawn(self.snake)

    # ── 绘制 ───────────────────────────────────────────────────────────────────

    def _draw_grid(self):
        for c in range(COLS + 1):
            x = c * CELL
            pygame.draw.line(self.screen, GRID_COLOR, (x, 0), (x, ROWS * CELL))
        for r in range(ROWS + 1):
            y = r * CELL
            pygame.draw.line(self.screen, GRID_COLOR, (0, y), (WIN_W, y))

    def _draw_snake(self):
        for i, (cx, cy) in enumerate(self.snake.body):
            rect = pygame.Rect(cx * CELL + 1, cy * CELL + 1, CELL - 2, CELL - 2)
            color = HEAD_COLOR if i == 0 else BODY_COLOR
            pygame.draw.rect(self.screen, color, rect, border_radius=4)

            # 蛇头加眼睛
            if i == 0:
                ex, ey = cx * CELL, cy * CELL
                d = self.snake.direction
                if d == Direction.RIGHT:
                    eyes = [(ex + 14, ey + 5), (ex + 14, ey + 13)]
                elif d == Direction.LEFT:
                    eyes = [(ex + 5, ey + 5), (ex + 5, ey + 13)]
                elif d == Direction.UP:
                    eyes = [(ex + 5, ey + 5), (ex + 13, ey + 5)]
                else:  # DOWN
                    eyes = [(ex + 5, ey + 14), (ex + 13, ey + 14)]
                for eye in eyes:
                    pygame.draw.circle(self.screen, BLACK, eye, 2)

    def _draw_food(self):
        cx, cy = self.food.position
        center = (cx * CELL + CELL // 2, cy * CELL + CELL // 2)
        pygame.draw.circle(self.screen, FOOD_GLOW, center, CELL // 2 - 1)
        pygame.draw.circle(self.screen, FOOD_COLOR, center, CELL // 2 - 3)

    def _draw_status_bar(self):
        bar_y = ROWS * CELL
        pygame.draw.rect(self.screen, STATUS_BG, (0, bar_y, WIN_W, STATUS_H))
        pygame.draw.line(self.screen, GRAY, (0, bar_y), (WIN_W, bar_y), 1)

        # 当前分数
        score_surf = self.font_medium.render(f"分数: {self.score}", True, WHITE)
        self.screen.blit(score_surf, (20, bar_y + 15))

        # 最高分
        hi_surf = self.font_medium.render(f"最高: {self.high_score}", True, YELLOW)
        hi_rect = hi_surf.get_rect(right=WIN_W - 20, top=bar_y + 15)
        self.screen.blit(hi_surf, hi_rect)

        # 速度
        fps = self._get_fps()
        spd_surf = self.font_small.render(f"速度: {fps}", True, GRAY)
        spd_rect = spd_surf.get_rect(centerx=WIN_W // 2, top=bar_y + 20)
        self.screen.blit(spd_surf, spd_rect)

    def _draw_playing(self):
        self.screen.fill(BG_COLOR)
        self._draw_grid()
        self._draw_food()
        self._draw_snake()
        self._draw_status_bar()

    def _draw_overlay(self, lines: list[tuple[str, pygame.Surface]]):
        """半透明遮罩 + 居中文字"""
        overlay = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 170))
        self.screen.blit(overlay, (0, 0))

        total_h = sum(surf.get_height() + 12 for _, surf in lines)
        y = (WIN_H - total_h) // 2
        for _, surf in lines:
            rect = surf.get_rect(centerx=WIN_W // 2, top=y)
            self.screen.blit(surf, rect)
            y += surf.get_height() + 12

    def _draw_start_screen(self):
        self._draw_playing()
        lines = [
            ("title", self.font_large.render("贪 吃 蛇", True, HEAD_COLOR)),
            ("sub",   self.font_medium.render("Snake Game", True, WHITE)),
            ("hint",  self.font_small.render("按任意键开始  |  ESC 退出", True, GRAY)),
            ("ctrl",  self.font_small.render("方向键 / WASD 控制移动", True, GRAY)),
        ]
        self._draw_overlay(lines)

    def _draw_game_over_screen(self):
        self._draw_playing()
        new_best = self.score == self.high_score and self.score > 0
        lines = [
            ("go",    self.font_large.render("游戏结束", True, FOOD_COLOR)),
            ("score", self.font_medium.render(f"得分: {self.score}", True, WHITE)),
        ]
        if new_best:
            lines.append(("best", self.font_medium.render("新纪录！", True, YELLOW)))
        lines.append(("hint", self.font_small.render("R 重新开始  |  ESC 退出", True, GRAY)))
        self._draw_overlay(lines)

    # ── 主循环 ─────────────────────────────────────────────────────────────────

    def run(self):
        running = True
        while running:
            running = self._handle_events()
            self._update()

            if self.state == GameState.START:
                self._draw_start_screen()
            elif self.state == GameState.PLAYING:
                self._draw_playing()
            elif self.state == GameState.GAME_OVER:
                self._draw_game_over_screen()

            pygame.display.flip()
            self.clock.tick(self._get_fps())

        pygame.quit()

# ─── 入口 ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    Game().run()
