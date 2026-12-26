import copy
import unittest

from ai import ai_move as public_ai_move
from board import init_board
from game import (
    ai_move,
    game_result,
    generate_all_moves,
    is_in_check,
    legal_moves_for_piece,
    make_move,
    minimax,
    undo_move,
)
from main import format_move, get_turn_status


class XiangqiRulesTests(unittest.TestCase):
    def test_move_log_uses_clear_vietnamese_piece_names_and_capture_marker(self):
        move = ((9, 1), (7, 2))

        self.assertEqual(format_move(1, 'red', 'N', *move), "01  Đỏ  Mã  b1 → c3")
        self.assertEqual(format_move(2, 'black', 'r', *move, captured='P'),
                         "02  Đen  Xe  b1 x c3")

    def test_initial_board_has_legal_moves(self):
        board = init_board()

        self.assertEqual(len(generate_all_moves(board, 'red')), 44)
        self.assertEqual(len(generate_all_moves(board, 'black')), 44)
        self.assertIsNone(game_result(board, 'red'))

    def test_rook_cannot_move_through_a_piece(self):
        board = [['.'] * 9 for _ in range(10)]
        board[9][4] = 'K'
        board[0][4] = 'k'
        board[5][0] = 'R'
        board[5][3] = 'P'
        board[5][4] = 'P'

        moves = legal_moves_for_piece(board, (5, 0))

        self.assertIn((5, 1), moves)
        self.assertIn((5, 2), moves)
        self.assertNotIn((5, 4), moves)

    def test_move_exposing_king_to_check_is_rejected(self):
        board = [['.'] * 9 for _ in range(10)]
        board[0][0] = 'k'
        board[0][4] = 'r'
        board[5][4] = 'R'
        board[9][4] = 'K'

        moves = legal_moves_for_piece(board, (5, 4))

        self.assertTrue(moves)
        self.assertTrue(all(column == 4 for _, column in moves))

    def test_flying_generals_are_in_check(self):
        board = [['.'] * 9 for _ in range(10)]
        board[0][4] = 'k'
        board[9][4] = 'K'

        self.assertTrue(is_in_check(board, 'red'))
        self.assertTrue(is_in_check(board, 'black'))

    def test_make_and_undo_restore_board(self):
        board = init_board()
        original = copy.deepcopy(board)
        move = ((9, 0), (8, 0))
        captured = make_move(board, move)
        undo_move(board, move, captured)

        self.assertEqual(board, original)


class XiangqiAiTests(unittest.TestCase):
    def test_backtracking_search_restores_board_after_recursive_search(self):
        board = init_board()
        original = copy.deepcopy(board)

        minimax(board, 'black', 0, 1, ai_color='black')

        self.assertEqual(board, original)

    def test_ai_returns_a_legal_move_without_mutating_board(self):
        board = init_board()
        original = copy.deepcopy(board)
        move = ai_move(board, 'black', depth=1, time_limit=0.5)

        self.assertIn(move, generate_all_moves(board, 'black'))
        self.assertEqual(board, original)

    def test_turn_status_marks_current_side_as_thinking(self):
        status = get_turn_status('red')

        self.assertEqual(status['red'], 'Suy nghĩ')
        self.assertEqual(status['black'], 'Xong')

        status = get_turn_status('black')
        self.assertEqual(status['red'], 'Xong')
        self.assertEqual(status['black'], 'Suy nghĩ')

    def test_public_ai_wrapper_returns_a_move_for_each_level(self):
        for level in ('easy', 'medium', 'hard'):
            with self.subTest(level=level):
                move = public_ai_move(init_board(), level)
                self.assertIsNotNone(move)


if __name__ == '__main__':
    unittest.main()