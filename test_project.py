import unittest

from ai_agent import AI_PIECE, PLAYER_PIECE, minimax
from game_logic import ConnectFour
from explanations import explain_move


class ConnectFourTests(unittest.TestCase):
    def test_invalid_columns_are_rejected(self):
        game = ConnectFour()
        self.assertFalse(game.is_valid_location(-1))
        self.assertFalse(game.is_valid_location(7))
        self.assertEqual(game.drop_piece(-1, PLAYER_PIECE), -1)
        self.assertEqual(game.drop_piece(7, PLAYER_PIECE), -1)

    def test_full_board_is_draw(self):
        game = ConnectFour()
        pattern = [
            [2, 1, 1, 2, 1, 2, 2],
            [1, 1, 1, 2, 1, 1, 2],
            [2, 2, 1, 2, 1, 1, 1],
            [1, 1, 2, 1, 2, 2, 2],
            [2, 1, 2, 1, 2, 2, 1],
            [1, 2, 1, 2, 2, 1, 1],
        ]
        game.board = pattern
        self.assertFalse(game.check_win(PLAYER_PIECE))
        self.assertFalse(game.check_win(AI_PIECE))
        self.assertTrue(game.is_terminal_node())

    def test_ai_takes_immediate_win(self):
        game = ConnectFour()
        for col in (0, 1, 2):
            game.drop_piece(col, AI_PIECE)
        col, _, _ = minimax(game, 3, float("-inf"), float("inf"), True)
        self.assertEqual(col, 3)

    def test_move_explanation_recognizes_win(self):
        game = ConnectFour()
        for col in (0, 1, 2):
            game.drop_piece(col, AI_PIECE)
        self.assertIn("immediate win", explain_move(game, 3))


if __name__ == "__main__":
    unittest.main()
