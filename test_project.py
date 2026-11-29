import unittest

from ai_agent import AI_PIECE, PLAYER_PIECE, iterative_deepening, minimax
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

    def test_ai_blocks_immediate_loss_at_search_horizon(self):
        game = ConnectFour()
        for col in (0, 1, 2):
            game.drop_piece(col, PLAYER_PIECE)
        col, _, _ = minimax(game, 1, float("-inf"), float("inf"), True)
        self.assertEqual(col, 3)

    def test_iterative_deepening_finds_immediate_win(self):
        game = ConnectFour()
        for col in (0, 1, 2):
            game.drop_piece(col, AI_PIECE)
        col, _, nodes, completed_depth = iterative_deepening(game, 6, 1.0)
        self.assertEqual(col, 3)
        self.assertGreaterEqual(nodes, 1)
        self.assertGreaterEqual(completed_depth, 1)

    def test_iterative_deepening_respects_expired_deadline(self):
        game = ConnectFour()
        col, _, nodes, completed_depth = iterative_deepening(game, 6, 0)
        self.assertIn(col, game.get_valid_locations())
        self.assertEqual(nodes, 0)
        self.assertEqual(completed_depth, 0)

    def test_move_explanation_recognizes_win(self):
        game = ConnectFour()
        for col in (0, 1, 2):
            game.drop_piece(col, AI_PIECE)
        self.assertIn("immediate win", explain_move(game, 3))

    def test_move_explanation_recognizes_block(self):
        game = ConnectFour()
        for col in (0, 1, 2):
            game.drop_piece(col, PLAYER_PIECE)
        self.assertIn("blocks", explain_move(game, 3).lower())

    def test_move_explanation_includes_center_or_score(self):
        game = ConnectFour()
        explanation = explain_move(game, 3, 125)
        self.assertTrue("center" in explanation.lower() or "score" in explanation.lower())


if __name__ == "__main__":
    unittest.main()
