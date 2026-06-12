
import random
import copy
import math
from typing import List, Tuple, Optional, Dict
from game_logic import HexCoord, Board, DIRECTIONS

class ChineseCheckersAI:
    """弹珠跳棋AI - 使用启发式评估 + 可选Minimax"""

    def __init__(self, difficulty: int):
        self.difficulty = difficulty
        self.depths = {1: 1, 2: 2, 3: 3}
        self.max_depth = self.depths.get(difficulty, 2)

    def get_best_move(self, board: Board, player_id: int, player_corner: int) -> Optional[Tuple[HexCoord, HexCoord]]:
        all_moves = self._get_all_moves(board, player_id)

        if not all_moves:
            return None

        # 简单难度：随机选择前几个较好的移动
        if self.difficulty == 1:
            scored_moves = []
            for move in all_moves:
                score = self._quick_evaluate(board, move, player_id, player_corner)
                scored_moves.append((score, move))
            scored_moves.sort(reverse=True)
            top_count = max(1, len(scored_moves) // 2)
            return random.choice(scored_moves[:top_count])[1]

        # 中等/困难：使用Minimax + Alpha-Beta
        best_score = float('-inf')
        best_move = None

        scored_moves = []
        for move in all_moves:
            score = self._quick_evaluate(board, move, player_id, player_corner)
            scored_moves.append((score, move))
        scored_moves.sort(reverse=True)

        # 限制搜索数量以提高性能
        search_limit = min(len(scored_moves), 20 if self.difficulty == 2 else 30)

        for _, move in scored_moves[:search_limit]:
            new_board = self._simulate_move(board, move)
            score = self._minimax(
                new_board, 
                self.max_depth - 1, 
                float('-inf'), 
                float('inf'), 
                False, 
                player_id, 
                player_corner,
                self._get_next_player(board, player_id)
            )

            if score > best_score:
                best_score = score
                best_move = move

        return best_move

    def _get_all_moves(self, board: Board, player_id: int) -> List[Tuple[HexCoord, HexCoord]]:
        moves = []
        player_pieces = [pos for pos, pid in board.pieces.items() if pid == player_id]

        for pos in player_pieces:
            steps, jumps = board.get_all_valid_moves(pos)
            for target in steps:
                moves.append((pos, target))
            for jump_path in jumps:
                if jump_path:
                    moves.append((pos, jump_path[-1]))

        return moves

    def _simulate_move(self, board: Board, move: Tuple[HexCoord, HexCoord]) -> Board:
        new_board = copy.deepcopy(board)
        from_pos, to_pos = move
        new_board.move_piece(from_pos, to_pos)
        return new_board

    def _get_next_player(self, board: Board, current_player: int) -> int:
        active_players = list(set(board.pieces.values()))
        if not active_players:
            return current_player
        active_players.sort()
        try:
            idx = active_players.index(current_player)
            return active_players[(idx + 1) % len(active_players)]
        except ValueError:
            return active_players[0]

    def _minimax(self, board: Board, depth: int, alpha: float, beta: float, 
                 is_maximizing: bool, player_id: int, player_corner: int, 
                 current_player: int) -> float:

        if depth == 0:
            return self._evaluate(board, player_id, player_corner)

        if board.check_win(player_id, player_corner):
            return 10000

        all_moves = self._get_all_moves(board, current_player)

        if not all_moves:
            return self._evaluate(board, player_id, player_corner)

        if is_maximizing:
            max_score = float('-inf')
            for move in all_moves[:15]:  # 限制分支因子
                new_board = self._simulate_move(board, move)
                next_player = self._get_next_player(new_board, current_player)
                score = self._minimax(new_board, depth - 1, alpha, beta, False, 
                                     player_id, player_corner, next_player)
                max_score = max(max_score, score)
                alpha = max(alpha, score)
                if beta <= alpha:
                    break
            return max_score
        else:
            min_score = float('inf')
            for move in all_moves[:15]:
                new_board = self._simulate_move(board, move)
                next_player = self._get_next_player(new_board, current_player)
                score = self._minimax(new_board, depth - 1, alpha, beta, True, 
                                     player_id, player_corner, next_player)
                min_score = min(min_score, score)
                beta = min(beta, score)
                if beta <= alpha:
                    break
            return min_score

    def _quick_evaluate(self, board: Board, move: Tuple[HexCoord, HexCoord], 
                        player_id: int, player_corner: int) -> float:
        new_board = self._simulate_move(board, move)
        return self._evaluate(new_board, player_id, player_corner)

    def _evaluate(self, board: Board, player_id: int, player_corner: int) -> float:
        score = 0.0
        target = board.target_corners[player_corner]
        player_pieces = [pos for pos, pid in board.pieces.items() if pid == player_id]

        if not player_pieces:
            return -10000

        # 1. 到目标角的平均距离
        total_distance = 0
        for piece in player_pieces:
            min_dist = min(piece.distance(t) for t in target)
            total_distance += min_dist

        avg_distance = total_distance / len(player_pieces)
        score -= avg_distance * 10

        # 2. 已到达目标角的棋子
        in_target = sum(1 for p in player_pieces if p in target)
        score += in_target * 50

        if in_target == 15:
            score += 10000

        # 3. 困难模式：阻碍对手
        if self.difficulty == 3:
            for other_pid in set(board.pieces.values()):
                if other_pid != player_id:
                    other_pieces = [pos for pos, pid in board.pieces.items() if pid == other_pid]
                    other_target = board.target_corners.get(other_pid, set())
                    other_in_target = sum(1 for p in other_pieces if p in other_target)
                    if other_in_target > in_target:
                        score -= 30

        return score

print("AI引擎定义完成")
