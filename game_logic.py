
import pygame
import sys
import math
import random
import copy
import os
from typing import List, Tuple, Optional, Dict, Set
from dataclasses import dataclass
from enum import Enum

# 初始化Pygame
pygame.init()
pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)

# ==================== 常量定义 ====================
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 850
FPS = 60

# 颜色定义
COLORS = {
    'bg': (25, 35, 55),
    'bg_dark': (15, 25, 40),
    'panel': (35, 45, 65, 220),
    'text': (220, 220, 230),
    'text_highlight': (255, 215, 100),
    'button': (60, 80, 120),
    'button_hover': (80, 110, 160),
    'button_active': (100, 140, 200),
    'board_line': (100, 120, 150, 80),
    'hole_empty': (45, 55, 75),
    'hole_highlight': (255, 255, 200, 120),
}

PLAYER_COLORS = [
    (220, 60, 60),    # 红 - 0
    (60, 180, 60),    # 绿 - 1
    (60, 120, 220),   # 蓝 - 2
    (220, 180, 40),   # 黄 - 3
    (180, 60, 180),   # 紫 - 4
    (40, 180, 180),   # 青 - 5
]

PLAYER_NAMES = ["红方", "绿方", "蓝方", "黄方", "紫方", "青方"]

DIRECTIONS = [
    (1, 0, -1), (1, -1, 0), (0, -1, 1),
    (-1, 0, 1), (-1, 1, 0), (0, 1, -1)
]

class GameState(Enum):
    MENU = 1
    SETUP = 2
    PLAYING = 3
    GAME_OVER = 4

class PlayerType(Enum):
    HUMAN = 1
    AI_EASY = 2
    AI_MEDIUM = 3
    AI_HARD = 4

@dataclass
class HexCoord:
    q: int
    r: int
    s: int

    def __post_init__(self):
        if self.q + self.r + self.s != 0:
            raise ValueError("q + r + s must equal 0")

    def __hash__(self):
        return hash((self.q, self.r, self.s))

    def __eq__(self, other):
        if not isinstance(other, HexCoord):
            return False
        return self.q == other.q and self.r == other.r and self.s == other.s

    def distance(self, other):
        return (abs(self.q - other.q) + abs(self.r - other.r) + abs(self.s - other.s)) // 2

# ==================== 棋盘类 ====================
class Board:
    def __init__(self):
        self.size = 4
        self.positions: Set[HexCoord] = set()
        self.home_corners: Dict[int, Set[HexCoord]] = {}
        self.target_corners: Dict[int, Set[HexCoord]] = {}
        self.pieces: Dict[HexCoord, int] = {}
        self._generate_board()
        self._define_corners()

    def _generate_board(self):
        """生成六角星形棋盘的所有121个有效位置"""
        # 中心六边形区域 (半径4)
        for q in range(-4, 5):
            for r in range(-4, 5):
                s = -q - r
                if abs(q) + abs(r) + abs(s) <= 8:
                    self.positions.add(HexCoord(q, r, s))

        # 六个三角形角 - 每个角15个位置
        corner_defs = [
            # 角0 (右侧): q从4到8
            [(4,0,-4), (5,0,-5), (5,-1,-4), (6,0,-6), (6,-1,-5), (6,-2,-4), 
             (7,0,-7), (7,-1,-6), (7,-2,-5), (7,-3,-4), (8,0,-8), (8,-1,-7), 
             (8,-2,-6), (8,-3,-5), (8,-4,-4)],
            # 角1 (右下): r从4到8
            [(0,4,-4), (0,5,-5), (-1,5,-4), (0,6,-6), (-1,6,-5), (-2,6,-4),
             (0,7,-7), (-1,7,-6), (-2,7,-5), (-3,7,-4), (0,8,-8), (-1,8,-7),
             (-2,8,-6), (-3,8,-5), (-4,8,-4)],
            # 角2 (左下): q从-4到-8, r从0到4
            [(-4,0,4), (-5,0,5), (-5,1,4), (-6,0,6), (-6,1,5), (-6,2,4),
             (-7,0,7), (-7,1,6), (-7,2,5), (-7,3,4), (-8,0,8), (-8,1,7),
             (-8,2,6), (-8,3,5), (-8,4,4)],
            # 角3 (左侧): q从-4到-8, r从-4到0
            [(-4,-4,8), (-5,-4,9), (-5,-3,8), (-6,-4,10), (-6,-3,9), (-6,-2,8),
             (-7,-4,11), (-7,-3,10), (-7,-2,9), (-7,-1,8), (-8,-4,12), (-8,-3,11),
             (-8,-2,10), (-8,-1,9), (-8,0,8)],
            # 角4 (左上): q从0到4, r从-4到-8
            [(0,-4,4), (0,-5,5), (1,-5,4), (0,-6,6), (1,-6,5), (2,-6,4),
             (0,-7,7), (1,-7,6), (2,-7,5), (3,-7,4), (0,-8,8), (1,-8,7),
             (2,-8,6), (3,-8,5), (4,-8,4)],
            # 角5 (右上): q从0到4, r从-4到0, s从4到8
            [(4,-4,0), (4,-5,1), (5,-5,0), (4,-6,2), (5,-6,1), (6,-6,0),
             (4,-7,3), (5,-7,2), (6,-7,1), (7,-7,0), (4,-8,4), (5,-8,3),
             (6,-8,2), (7,-8,1), (8,-8,0)],
        ]

        for i, corner_positions in enumerate(corner_defs):
            corner_set = set()
            for q, r, s in corner_positions:
                coord = HexCoord(q, r, s)
                self.positions.add(coord)
                corner_set.add(coord)
            self.home_corners[i] = corner_set

    def _define_corners(self):
        """定义每个玩家的目标角（对角）"""
        for i in range(6):
            target_idx = (i + 3) % 6
            self.target_corners[i] = self.home_corners[target_idx]

    def get_neighbors(self, coord: HexCoord) -> List[HexCoord]:
        neighbors = []
        for dq, dr, ds in DIRECTIONS:
            neighbor = HexCoord(coord.q + dq, coord.r + dr, coord.s + ds)
            if neighbor in self.positions:
                neighbors.append(neighbor)
        return neighbors

    def is_valid_move(self, from_pos: HexCoord, to_pos: HexCoord) -> bool:
        if to_pos not in self.positions or from_pos not in self.positions:
            return False
        if to_pos in self.pieces:
            return False
        return to_pos in self.get_neighbors(from_pos)

    def get_jumps(self, from_pos: HexCoord) -> List[List[HexCoord]]:
        if from_pos not in self.pieces:
            return []

        all_paths = []
        visited = {from_pos}

        def dfs(current: HexCoord, path: List[HexCoord]):
            found_jump = False
            for dq, dr, ds in DIRECTIONS:
                mid = HexCoord(current.q + dq, current.r + dr, current.s + ds)
                land = HexCoord(current.q + 2*dq, current.r + 2*dr, current.s + 2*ds)

                if (mid in self.positions and mid in self.pieces and 
                    land in self.positions and land not in self.pieces and
                    land not in visited):

                    found_jump = True
                    visited.add(land)
                    path.append(land)
                    dfs(land, path)
                    path.pop()
                    visited.remove(land)

            if not found_jump and len(path) > 0:
                all_paths.append(path.copy())

        dfs(from_pos, [])
        return all_paths

    def get_all_valid_moves(self, pos: HexCoord) -> Tuple[List[HexCoord], List[List[HexCoord]]]:
        steps = []
        for neighbor in self.get_neighbors(pos):
            if neighbor not in self.pieces:
                steps.append(neighbor)

        jumps = self.get_jumps(pos)
        return steps, jumps

    def move_piece(self, from_pos: HexCoord, to_pos: HexCoord):
        if from_pos in self.pieces:
            player = self.pieces[from_pos]
            del self.pieces[from_pos]
            self.pieces[to_pos] = player

    def setup_game(self, num_players: int):
        self.pieces.clear()

        if num_players == 2:
            player_corners = [0, 3]
        elif num_players == 4:
            player_corners = [0, 1, 3, 4]
        elif num_players == 6:
            player_corners = [0, 1, 2, 3, 4, 5]
        else:
            raise ValueError("玩家数量必须是2、4或6")

        for i, corner_idx in enumerate(player_corners):
            for pos in self.home_corners[corner_idx]:
                self.pieces[pos] = i

    def check_win(self, player_id: int, player_corner: int) -> bool:
        target = self.target_corners[player_corner]
        player_pieces = [pos for pos, pid in self.pieces.items() if pid == player_id]

        if len(player_pieces) != 15:
            return False

        return all(pos in target for pos in player_pieces)

    def count_in_target(self, player_id: int, player_corner: int) -> int:
        target = self.target_corners[player_corner]
        return sum(1 for pos, pid in self.pieces.items() if pid == player_id and pos in target)

print("Board类定义完成")
