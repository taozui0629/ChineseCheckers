import pygame
import sys
import math
import os
from typing import List, Tuple, Optional, Dict

from game_logic import (
    HexCoord, Board, GameState, PlayerType, 
    PLAYER_COLORS, PLAYER_NAMES, DIRECTIONS,
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS, COLORS
)
from ai_engine import ChineseCheckersAI

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
SOUNDS_DIR = os.path.join(ASSETS_DIR, "sounds")

def load_sound(name):
    try:
        path = os.path.join(SOUNDS_DIR, f"{name}.wav")
        if os.path.exists(path):
            return pygame.mixer.Sound(path)
    except:
        pass
    return None

class Renderer:
    def __init__(self, screen):
        self.screen = screen
        self.hex_size = 28
        self.center_x = SCREEN_WIDTH // 2 - 100
        self.center_y = SCREEN_HEIGHT // 2 + 20
        self.font_large = pygame.font.Font(None, 48)
        self.font_medium = pygame.font.Font(None, 36)
        self.font_small = pygame.font.Font(None, 24)
        self.font_tiny = pygame.font.Font(None, 20)

    def hex_to_pixel(self, coord):
        x = self.hex_size * (3/2 * coord.q) + self.center_x
        y = self.hex_size * (math.sqrt(3)/2 * coord.q + math.sqrt(3) * coord.r) + self.center_y
        return (x, y)

    def pixel_to_hex(self, x, y):
        x -= self.center_x
        y -= self.center_y
        q = (2/3 * x) / self.hex_size
        r = (-1/3 * x + math.sqrt(3)/3 * y) / self.hex_size
        s = -q - r

        rq, rr, rs = round(q), round(r), round(s)
        q_diff, r_diff, s_diff = abs(rq - q), abs(rr - r), abs(rs - s)

        if q_diff > r_diff and q_diff > s_diff:
            rq = -rr - rs
        elif r_diff > s_diff:
            rr = -rq - rs
        else:
            rs = -rq - rr

        return HexCoord(rq, rr, rs)

    def draw_board(self, board, selected=None, valid_moves=None, 
                   valid_jumps=None, current_player=0, player_types=None):
        self.screen.fill(COLORS['bg'])
        self._draw_background()
        self._draw_board_lines(board)

        for pos in board.positions:
            if pos not in board.pieces:
                is_highlight = valid_moves and pos in valid_moves
                self._draw_hole(pos, False, is_highlight)

        for pos, player_id in board.pieces.items():
            is_selected = (selected == pos)
            self._draw_piece(pos, player_id, is_selected)

        if valid_jumps:
            for path in valid_jumps:
                if path and path[-1] not in board.pieces:
                    self._draw_hole(path[-1], False, True)

        self._draw_ui_panel(board, current_player, player_types)

    def _draw_background(self):
        points = []
        for i in range(6):
            angle = math.pi / 3 * i - math.pi / 2
            radius = 280
            x = self.center_x + radius * math.cos(angle)
            y = self.center_y + radius * math.sin(angle)
            points.append((x, y))
        pygame.draw.polygon(self.screen, (30, 40, 60), points, 0)
        pygame.draw.polygon(self.screen, (60, 80, 110), points, 2)

    def _draw_board_lines(self, board):
        for pos in board.positions:
            x, y = self.hex_to_pixel(pos)
            for neighbor in board.get_neighbors(pos):
                nx, ny = self.hex_to_pixel(neighbor)
                pygame.draw.line(self.screen, COLORS['board_line'], (x, y), (nx, ny), 1)

    def _draw_hole(self, pos, is_home, is_highlight):
        x, y = self.hex_to_pixel(pos)
        radius = int(self.hex_size * 0.35)
        color = COLORS['hole_highlight'] if is_highlight else COLORS['hole_empty']
        pygame.draw.circle(self.screen, color, (int(x), int(y)), radius)
        pygame.draw.circle(self.screen, (80, 100, 130), (int(x), int(y)), radius, 1)

    def _draw_piece(self, pos, player_id, is_selected):
        x, y = self.hex_to_pixel(pos)
        radius = int(self.hex_size * 0.42)
        color = PLAYER_COLORS[player_id]

        pygame.draw.circle(self.screen, (20, 20, 30), (int(x) + 3, int(y) + 3), radius)
        pygame.draw.circle(self.screen, color, (int(x), int(y)), radius)

        hr = int(radius * 0.6)
        hc = (min(255, color[0] + 60), min(255, color[1] + 60), min(255, color[2] + 60))
        pygame.draw.circle(self.screen, hc, (int(x) - 3, int(y) - 3), hr)

        if is_selected:
            pygame.draw.circle(self.screen, (255, 255, 200), (int(x), int(y)), radius + 4, 3)
            pulse = int(4 + 2 * math.sin(pygame.time.get_ticks() / 200))
            pygame.draw.circle(self.screen, (255, 255, 150), (int(x), int(y)), radius + pulse, 2)

    def _draw_ui_panel(self, board, current_player, player_types):
        panel_x = SCREEN_WIDTH - 280
        panel_y = 20
        panel_w = 260
        panel_h = SCREEN_HEIGHT - 40

        s = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        s.fill(COLORS['panel'])
        self.screen.blit(s, (panel_x, panel_y))
        pygame.draw.rect(self.screen, (80, 100, 140), (panel_x, panel_y, panel_w, panel_h), 2)

        title = self.font_large.render("弹珠跳棋", True, COLORS['text_highlight'])
        self.screen.blit(title, (panel_x + 20, panel_y + 20))

        y = panel_y + 80
        self.screen.blit(self.font_medium.render("当前回合:", True, COLORS['text']), (panel_x + 20, y))
        pygame.draw.circle(self.screen, PLAYER_COLORS[current_player], (panel_x + 150, y + 15), 12)
        self.screen.blit(self.font_medium.render(PLAYER_NAMES[current_player], True, PLAYER_COLORS[current_player]), 
                        (panel_x + 170, y))

        y += 50
        self.screen.blit(self.font_small.render("玩家状态:", True, COLORS['text']), (panel_x + 20, y))
        y += 30

        for i in range(6):
            if not player_types or player_types[i] is None:
                continue

            color = PLAYER_COLORS[i]
            pygame.draw.circle(self.screen, color, (panel_x + 30, y + 10), 8)

            type_names = {PlayerType.HUMAN: "[玩家]", PlayerType.AI_EASY: "[电脑-简单]",
                         PlayerType.AI_MEDIUM: "[电脑-中等]", PlayerType.AI_HARD: "[电脑-困难]"}
            type_str = type_names.get(player_types[i], "")

            corner = list(board.target_corners.keys())[i] if i < len(board.target_corners) else i
            in_target = board.count_in_target(i, corner)

            status = f"{PLAYER_NAMES[i]} {type_str}  {in_target}/15"
            text_color = (255, 255, 200) if i == current_player else color
            self.screen.blit(self.font_tiny.render(status, True, text_color), (panel_x + 50, y))
            y += 25

        y = panel_y + panel_h - 120
        hints = ["操作: 点击选择棋子", "      再点击目标位置移动", "      右键取消选择"]
        for hint in hints:
            self.screen.blit(self.font_tiny.render(hint, True, (180, 180, 200)), (panel_x + 20, y))
            y += 20

    def draw_menu(self, title, options, selected=0):
        self.screen.fill(COLORS['bg_dark'])

        title_surf = self.font_large.render(title, True, COLORS['text_highlight'])
        self.screen.blit(title_surf, title_surf.get_rect(center=(SCREEN_WIDTH // 2, 120)))

        for i, (text, _) in enumerate(options):
            y = 250 + i * 70
            color = COLORS['button_active'] if i == selected else COLORS['button']
            rect = pygame.Rect(SCREEN_WIDTH // 2 - 150, y - 25, 300, 50)
            pygame.draw.rect(self.screen, color, rect, border_radius=10)
            pygame.draw.rect(self.screen, (100, 140, 200), rect, 2, border_radius=10)

            surf = self.font_medium.render(text, True, COLORS['text'])
            self.screen.blit(surf, surf.get_rect(center=(SCREEN_WIDTH // 2, y)))

    def draw_setup(self, num_players, player_configs, selected_slot=-1):
        self.screen.fill(COLORS['bg_dark'])

        title = self.font_large.render("游戏设置", True, COLORS['text_highlight'])
        self.screen.blit(title, (SCREEN_WIDTH // 2 - 80, 50))

        players_text = self.font_medium.render(f"玩家人数: {num_players}人", True, COLORS['text'])
        self.screen.blit(players_text, (SCREEN_WIDTH // 2 - 100, 130))

        y_start = 200
        for i in range(num_players):
            y = y_start + i * 80
            color = PLAYER_COLORS[i]
            pygame.draw.circle(self.screen, color, (SCREEN_WIDTH // 2 - 200, y + 20), 15)
            self.screen.blit(self.font_medium.render(PLAYER_NAMES[i], True, color), (SCREEN_WIDTH // 2 - 170, y))

            types = ["玩家", "电脑-简单", "电脑-中等", "电脑-困难"]
            type_values = [PlayerType.HUMAN, PlayerType.AI_EASY, PlayerType.AI_MEDIUM, PlayerType.AI_HARD]

            for j, (type_text, type_val) in enumerate(zip(types, type_values)):
                x = SCREEN_WIDTH // 2 - 50 + j * 110
                is_selected = player_configs[i] == type_val
                btn_color = COLORS['button_active'] if is_selected else COLORS['button']

                btn_rect = pygame.Rect(x, y, 100, 40)
                pygame.draw.rect(self.screen, btn_color, btn_rect, border_radius=5)
                if is_selected:
                    pygame.draw.rect(self.screen, (255, 255, 200), btn_rect, 2, border_radius=5)

                surf = self.font_tiny.render(type_text, True, COLORS['text'])
                self.screen.blit(surf, surf.get_rect(center=(x + 50, y + 20)))

        start_rect = pygame.Rect(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT - 100, 200, 50)
        pygame.draw.rect(self.screen, (60, 150, 60), start_rect, border_radius=10)
        pygame.draw.rect(self.screen, (100, 200, 100), start_rect, 2, border_radius=10)
        start_text = self.font_medium.render("开始游戏", True, (255, 255, 255))
        self.screen.blit(start_text, start_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 75)))

    def draw_game_over(self, rankings):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))

        title = self.font_large.render("游戏结束", True, (255, 215, 100))
        self.screen.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 150)))

        y_start = 250
        for i, (player_id, turn_count, player_type) in enumerate(rankings):
            y = y_start + i * 60
            color = PLAYER_COLORS[player_id]

            ranks = ["第一名", "第二名", "第三名", "第四名", "第五名", "第六名"]
            rank_surf = self.font_medium.render(ranks[i], True, (255, 215, 100) if i == 0 else COLORS['text'])
            self.screen.blit(rank_surf, (SCREEN_WIDTH // 2 - 200, y))

            pygame.draw.circle(self.screen, color, (SCREEN_WIDTH // 2 - 50, y + 15), 12)
            name_surf = self.font_medium.render(f"{PLAYER_NAMES[player_id]} ({player_type})", True, color)
            self.screen.blit(name_surf, (SCREEN_WIDTH // 2 - 30, y))

            turn_surf = self.font_small.render(f"第{turn_count}回合完成", True, (180, 180, 200))
            self.screen.blit(turn_surf, (SCREEN_WIDTH // 2 + 150, y + 5))

        back_rect = pygame.Rect(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT - 120, 200, 50)
        pygame.draw.rect(self.screen, COLORS['button'], back_rect, border_radius=10)
        back_text = self.font_medium.render("返回主菜单", True, COLORS['text'])
        self.screen.blit(back_text, back_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 95)))


class Game:
    def __init__(self):
        pygame.init()
        pygame.mixer.init()

        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("弹珠跳棋 - Chinese Checkers")

        try:
            icon_path = os.path.join(ASSETS_DIR, "icon.png")
            if os.path.exists(icon_path):
                icon = pygame.image.load(icon_path)
                pygame.display.set_icon(icon)
        except:
            pass

        self.clock = pygame.time.Clock()
        self.renderer = Renderer(self.screen)

        self.sounds = {
            'select': load_sound('select'),
            'move': load_sound('move'),
            'jump': load_sound('jump'),
            'win': load_sound('win'),
            'turn': load_sound('turn'),
            'error': load_sound('error'),
        }

        self.state = GameState.MENU
        self.board = Board()
        self.num_players = 2
        self.player_types = [PlayerType.HUMAN, PlayerType.HUMAN, None, None, None, None]
        self.player_corners = [0, 3, 1, 4, 2, 5]
        self.current_player = 0
        self.selected_piece = None
        self.valid_moves = []
        self.valid_jumps = []
        self.ai_engines = {}
        self.turn_count = 0
        self.player_turn_counts = {}
        self.finished_players = []
        self.game_over = False

        self.menu_options = [
            ("开始游戏", lambda: self._start_setup()),
            ("游戏规则", lambda: self._show_rules()),
            ("退出游戏", lambda: sys.exit()),
        ]
        self.menu_selected = 0
        self.setup_player_types = [PlayerType.HUMAN] * 6

    def play_sound(self, name):
        if name in self.sounds and self.sounds[name]:
            self.sounds[name].play()

    def _start_setup(self):
        self.state = GameState.SETUP
        self.num_players = 2
        self.setup_player_types = [PlayerType.HUMAN, PlayerType.HUMAN, None, None, None, None]

    def _show_rules(self):
        pass

    def _start_game(self):
        self.state = GameState.PLAYING
        self.board = Board()

        if self.num_players == 2:
            self.player_corners = [0, 3, None, None, None, None]
            active = [0, 1]
        elif self.num_players == 4:
            self.player_corners = [0, 1, None, 3, 4, None]
            active = [0, 1, 3, 4]
        else:
            self.player_corners = [0, 1, 2, 3, 4, 5]
            active = [0, 1, 2, 3, 4, 5]

        self.player_types = [self.setup_player_types[i] if i in active else None for i in range(6)]
        self.board.setup_game(self.num_players)
        self.current_player = 0
        self.selected_piece = None
        self.valid_moves = []
        self.valid_jumps = []
        self.turn_count = 0
        self.player_turn_counts = {i: 0 for i in active}
        self.finished_players = []
        self.game_over = False

        self.ai_engines = {}
        for i in active:
            pt = self.player_types[i]
            if pt in [PlayerType.AI_EASY, PlayerType.AI_MEDIUM, PlayerType.AI_HARD]:
                self.ai_engines[i] = ChineseCheckersAI(pt.value - 1)

        self.play_sound('turn')

    def _next_player(self):
        active = [i for i in range(6) if self.player_types[i] is not None]
        if not active:
            return

        idx = active.index(self.current_player)
        self.current_player = active[(idx + 1) % len(active)]
        self.turn_count += 1
        self.player_turn_counts[self.current_player] = self.player_turn_counts.get(self.current_player, 0) + 1

        if self.current_player in [p[0] for p in self.finished_players]:
            self._next_player()
            return

        self.selected_piece = None
        self.valid_moves = []
        self.valid_jumps = []
        self.play_sound('turn')

    def _handle_ai_turn(self):
        if self.current_player not in self.ai_engines:
            return

        ai = self.ai_engines[self.current_player]
        corner = self.player_corners[self.current_player]
        if corner is None:
            return

        move = ai.get_best_move(self.board, self.current_player, corner)

        if move:
            from_pos, to_pos = move
            self.board.move_piece(from_pos, to_pos)
            is_jump = from_pos.distance(to_pos) > 1
            self.play_sound('jump' if is_jump else 'move')

            if self.board.check_win(self.current_player, corner):
                pt = self.player_types[self.current_player]
                type_str = "玩家" if pt == PlayerType.HUMAN else "电脑"
                self.finished_players.append((self.current_player, self.player_turn_counts[self.current_player], type_str))
                self.play_sound('win')

                active = [i for i in range(6) if self.player_types[i] is not None]
                if len(self.finished_players) >= len(active) - 1:
                    self.state = GameState.GAME_OVER
                    return

        self._next_player()

    def _after_move(self):
        self.selected_piece = None
        self.valid_moves = []
        self.valid_jumps = []

        corner = self.player_corners[self.current_player]
        if corner is not None and self.board.check_win(self.current_player, corner):
            pt = self.player_types[self.current_player]
            type_str = "玩家" if pt == PlayerType.HUMAN else "电脑"
            self.finished_players.append((self.current_player, self.player_turn_counts[self.current_player], type_str))
            self.play_sound('win')

            active = [i for i in range(6) if self.player_types[i] is not None]
            if len(self.finished_players) >= len(active) - 1:
                self.state = GameState.GAME_OVER
                return

        self._next_player()

    def _handle_click(self, pos):
        if self.state == GameState.MENU:
            self._handle_menu_click(pos)
        elif self.state == GameState.SETUP:
            self._handle_setup_click(pos)
        elif self.state == GameState.PLAYING:
            self._handle_game_click(pos)
        elif self.state == GameState.GAME_OVER:
            self._handle_gameover_click(pos)

    def _handle_menu_click(self, pos):
        x, y = pos
        for i, (_, action) in enumerate(self.menu_options):
            oy = 250 + i * 70
            if (SCREEN_WIDTH // 2 - 150 <= x <= SCREEN_WIDTH // 2 + 150 and 
                oy - 25 <= y <= oy + 25):
                action()
                break

    def _handle_setup_click(self, pos):
        x, y = pos

        y_start = 200
        for i in range(self.num_players):
            py = y_start + i * 80
            types = [PlayerType.HUMAN, PlayerType.AI_EASY, PlayerType.AI_MEDIUM, PlayerType.AI_HARD]
            for j, type_val in enumerate(types):
                bx = SCREEN_WIDTH // 2 - 50 + j * 110
                if bx <= x <= bx + 100 and py <= y <= py + 40:
                    self.setup_player_types[i] = type_val
                    self.play_sound('select')
                    return

        start_rect = pygame.Rect(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT - 100, 200, 50)
        if start_rect.collidepoint(x, y):
            self._start_game()
            self.play_sound('select')

    def _handle_game_click(self, pos):
        if self.player_types[self.current_player] != PlayerType.HUMAN:
            return

        hex_pos = self.renderer.pixel_to_hex(pos[0], pos[1])
        if hex_pos is None or hex_pos not in self.board.positions:
            return

        if self.selected_piece:
            if hex_pos in self.valid_moves:
                self.board.move_piece(self.selected_piece, hex_pos)
                self.play_sound('move')
                self._after_move()
                return

            for jump_path in self.valid_jumps:
                if jump_path and hex_pos == jump_path[-1]:
                    self.board.move_piece(self.selected_piece, hex_pos)
                    self.play_sound('jump')
                    self._after_move()
                    return

            if hex_pos in self.board.pieces and self.board.pieces[hex_pos] == self.current_player:
                self.selected_piece = hex_pos
                self.valid_moves, self.valid_jumps = self.board.get_all_valid_moves(hex_pos)
                self.play_sound('select')
            else:
                self.selected_piece = None
                self.valid_moves = []
                self.valid_jumps = []
        else:
            if hex_pos in self.board.pieces and self.board.pieces[hex_pos] == self.current_player:
                self.selected_piece = hex_pos
                self.valid_moves, self.valid_jumps = self.board.get_all_valid_moves(hex_pos)
                self.play_sound('select')
            else:
                self.play_sound('error')

    def _handle_gameover_click(self, pos):
        x, y = pos
        back_rect = pygame.Rect(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT - 120, 200, 50)
        if back_rect.collidepoint(x, y):
            self.state = GameState.MENU
            self.play_sound('select')

    def run(self):
        running = True
        ai_thinking = False

        while running:
            dt = self.clock.tick(FPS)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:
                        self._handle_click(event.pos)
                    elif event.button == 3:
                        if self.state == GameState.PLAYING:
                            self.selected_piece = None
                            self.valid_moves = []
                            self.valid_jumps = []

                elif event.type == pygame.KEYDOWN:
                    if self.state == GameState.MENU:
                        if event.key == pygame.K_UP:
                            self.menu_selected = (self.menu_selected - 1) % len(self.menu_options)
                        elif event.key == pygame.K_DOWN:
                            self.menu_selected = (self.menu_selected + 1) % len(self.menu_options)
                        elif event.key == pygame.K_RETURN:
                            self.menu_options[self.menu_selected][1]()
                            self.play_sound('select')
                    elif event.key == pygame.K_ESCAPE:
                        if self.state in [GameState.SETUP, GameState.PLAYING]:
                            self.state = GameState.MENU

            if (self.state == GameState.PLAYING and 
                self.player_types[self.current_player] != PlayerType.HUMAN and
                not self.game_over and
                self.current_player not in [p[0] for p in self.finished_players]):

                if not ai_thinking:
                    ai_thinking = True
                    self._handle_ai_turn()
                    ai_thinking = False

            if self.state == GameState.MENU:
                self.renderer.draw_menu("弹珠跳棋", self.menu_options, self.menu_selected)
            elif self.state == GameState.SETUP:
                self.renderer.draw_setup(self.num_players, self.setup_player_types)
            elif self.state == GameState.PLAYING:
                self.renderer.draw_board(
                    self.board, self.selected_piece, self.valid_moves,
                    self.valid_jumps, self.current_player, self.player_types
                )
            elif self.state == GameState.GAME_OVER:
                self.renderer.draw_board(self.board, None, None, None, self.current_player, self.player_types)
                self.renderer.draw_game_over(self.finished_players)

            pygame.display.flip()

        pygame.quit()


if __name__ == "__main__":
    game = Game()
    game.run()
