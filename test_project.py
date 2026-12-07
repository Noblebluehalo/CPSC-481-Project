import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

from ai_agent import (
    AI_PIECE,
    PLAYER_PIECE,
    iterative_deepening,
    minimax,
    plain_minimax,
    score_position,
)
from game_logic import ConnectFour
from explanations import explain_move
from main import ConnectFourGUI
import performance_tests


class ConnectFourTests(unittest.TestCase):
    def test_all_four_directions_are_recognized_as_wins(self):
        winning_lines = (
            ((5, 1), (5, 2), (5, 3), (5, 4)),
            ((1, 3), (2, 3), (3, 3), (4, 3)),
            ((1, 1), (2, 2), (3, 3), (4, 4)),
            ((4, 1), (3, 2), (2, 3), (1, 4)),
        )

        for piece in (PLAYER_PIECE, AI_PIECE):
            for cells in winning_lines:
                with self.subTest(piece=piece, cells=cells):
                    game = ConnectFour()
                    for row, col in cells:
                        game.board[row][col] = piece

                    self.assertTrue(game.check_win(piece))
                    self.assertCountEqual(game.get_winning_cells(piece), cells)

    def test_invalid_columns_are_rejected(self):
        game = ConnectFour()
        self.assertFalse(game.is_valid_location(-1))
        self.assertFalse(game.is_valid_location(7))
        self.assertEqual(game.drop_piece(-1, PLAYER_PIECE), -1)
        self.assertEqual(game.drop_piece(7, PLAYER_PIECE), -1)
        self.assertEqual(game.get_next_open_row(-1), -1)
        self.assertEqual(game.get_next_open_row(7), -1)
        self.assertEqual(game.get_next_open_row(True), -1)
        self.assertFalse(game.is_valid_location(True))

    def test_invalid_pieces_are_rejected(self):
        game = ConnectFour()
        original_board = [row[:] for row in game.board]

        self.assertEqual(game.drop_piece(0, 0), -1)
        self.assertEqual(game.drop_piece(0, 3), -1)
        self.assertEqual(game.drop_piece(0, True), -1)
        self.assertFalse(game.check_win(0))
        self.assertEqual(game.get_winning_cells(0), [])
        self.assertEqual(game.board, original_board)

    def test_full_column_rejects_another_piece(self):
        game = ConnectFour()
        for piece in (PLAYER_PIECE, AI_PIECE) * 3:
            self.assertGreaterEqual(game.drop_piece(4, piece), 0)
        original_board = [row[:] for row in game.board]

        self.assertFalse(game.is_valid_location(4))
        self.assertEqual(game.get_next_open_row(4), -1)
        self.assertEqual(game.drop_piece(4, PLAYER_PIECE), -1)
        self.assertNotIn(4, game.get_valid_locations())
        self.assertEqual(game.board, original_board)

    def test_search_does_not_change_the_original_board(self):
        game = ConnectFour()
        for col, piece in ((2, PLAYER_PIECE), (3, AI_PIECE), (2, PLAYER_PIECE)):
            game.drop_piece(col, piece)
        original_board = [row[:] for row in game.board]

        minimax(game, 2, float("-inf"), float("inf"), True)

        self.assertEqual(game.board, original_board)

    def test_plain_and_pruned_minimax_agree_on_position_score(self):
        game = ConnectFour()
        moves = (
            (3, PLAYER_PIECE),
            (2, AI_PIECE),
            (4, PLAYER_PIECE),
            (3, AI_PIECE),
            (1, PLAYER_PIECE),
            (5, AI_PIECE),
            (0, PLAYER_PIECE),
            (6, AI_PIECE),
        )
        for col, piece in moves:
            game.drop_piece(col, piece)

        plain_col, plain_score, _ = plain_minimax(game, 3, True)
        pruned_col, pruned_score, _ = minimax(
            game, 3, float("-inf"), float("inf"), True
        )

        self.assertEqual(plain_score, pruned_score)
        self.assertIn(plain_col, game.get_valid_locations())
        self.assertIn(pruned_col, game.get_valid_locations())

    def test_position_score_rewards_ai_lines_and_penalizes_player_threats(self):
        ai_threat = ConnectFour()
        player_threat = ConnectFour()
        for col in (0, 1, 2):
            ai_threat.drop_piece(col, AI_PIECE)
            player_threat.drop_piece(col, PLAYER_PIECE)

        self.assertGreater(score_position(ai_threat, AI_PIECE), 0)
        self.assertLess(score_position(player_threat, AI_PIECE), 0)

    def test_position_score_prefers_the_center_column(self):
        center_position = ConnectFour()
        edge_position = ConnectFour()
        center_position.drop_piece(3, AI_PIECE)
        edge_position.drop_piece(0, AI_PIECE)

        self.assertGreater(
            score_position(center_position, AI_PIECE),
            score_position(edge_position, AI_PIECE),
        )

    def test_ai_search_error_is_reported_in_the_interface(self):
        class FinishedThread:
            def is_alive(self):
                return False

        class Label:
            def config(self, **options):
                self.options = options

        gui = ConnectFourGUI.__new__(ConnectFourGUI)
        gui.token = 1
        gui.busy = True
        gui.status = Label()
        gui.why_label = Label()
        ConnectFourGUI.poll_ai(
            gui,
            FinishedThread(),
            {"error": "RuntimeError: search failed"},
            token=1,
            depth=4,
            ticks=0,
        )

        self.assertFalse(gui.busy)
        self.assertEqual(gui.status.options["text"], "AI ERROR")
        self.assertIn("search failed", gui.why_label.options["text"])

    def test_restart_requires_confirmation_during_a_game(self):
        gui = ConnectFourGUI.__new__(ConnectFourGUI)
        gui.move_count = 2
        gui.game_over = False
        gui.root = object()
        gui.restart = Mock()

        with patch("main.messagebox.askyesno", return_value=False) as ask:
            gui.confirm_restart()

        ask.assert_called_once_with(
            "Restart game",
            "Restart and clear the current game?",
            parent=gui.root,
        )
        gui.restart.assert_not_called()

        with patch("main.messagebox.askyesno", return_value=True):
            gui.confirm_restart()

        gui.restart.assert_called_once_with()

    def test_undo_turn_removes_player_move_and_ai_response(self):
        class Label:
            def config(self, **options):
                self.options = options

        gui = ConnectFourGUI.__new__(ConnectFourGUI)
        gui.game = ConnectFour()
        player_row = gui.game.drop_piece(0, PLAYER_PIECE)
        ai_row = gui.game.drop_piece(1, AI_PIECE)
        gui.move_history = [
            {"row": player_row, "col": 0, "piece": PLAYER_PIECE},
            {"row": ai_row, "col": 1, "piece": AI_PIECE},
        ]
        gui.move_count = 2
        gui.token = 7
        gui.busy = False
        gui.falling = None
        gui.game_over = True
        gui.win_cells = [(5, 0), (5, 1), (5, 2), (5, 3)]
        gui.move_label = Label()
        gui.why_label = Label()
        gui.refresh_move_history = Mock()
        gui.refresh_ai_stats = Mock()
        gui.set_status = Mock()
        gui.draw = Mock()

        ConnectFourGUI.undo_turn(gui)

        self.assertEqual(gui.game.board, [[0] * gui.game.columns for _ in range(gui.game.rows)])
        self.assertEqual(gui.move_history, [])
        self.assertEqual(gui.move_count, 0)
        self.assertEqual(gui.token, 8)
        self.assertFalse(gui.busy)
        self.assertFalse(gui.game_over)
        self.assertEqual(gui.game.current_turn, PLAYER_PIECE)
        self.assertIsNone(gui.last_move)
        self.assertEqual(gui.win_cells, [])
        gui.refresh_move_history.assert_called_once_with()
        gui.refresh_ai_stats.assert_called_once_with()

    def test_undo_turn_cancels_pending_ai_after_player_move(self):
        gui = ConnectFourGUI.__new__(ConnectFourGUI)
        gui.game = ConnectFour()
        row = gui.game.drop_piece(3, PLAYER_PIECE)
        gui.move_history = [{"row": row, "col": 3, "piece": PLAYER_PIECE}]
        gui.move_count = 1
        gui.token = 11
        gui.busy = True
        gui.falling = None
        gui.game_over = False
        gui.win_cells = []
        gui.move_label = Mock()
        gui.why_label = Mock()
        gui.refresh_move_history = Mock()
        gui.refresh_ai_stats = Mock()
        gui.set_status = Mock()
        gui.draw = Mock()

        ConnectFourGUI.undo_turn(gui)

        self.assertEqual(gui.game.board, [[0] * gui.game.columns for _ in range(gui.game.rows)])
        self.assertEqual(gui.token, 12)
        self.assertFalse(gui.busy)
        self.assertEqual(gui.game.current_turn, PLAYER_PIECE)

    def test_benchmark_fails_if_search_scores_disagree(self):
        with patch("sys.argv", ["performance_tests.py", "--games", "1"]):
            with patch("performance_tests.test_pruning_efficiency", return_value=False):
                with patch("performance_tests.run_performance_metrics") as run_simulation:
                    self.assertEqual(performance_tests.main(), 1)

        run_simulation.assert_not_called()

    def test_benchmark_can_skip_game_simulation(self):
        args = ["performance_tests.py", "--skip-simulation"]
        with patch("sys.argv", args):
            with patch("performance_tests.test_pruning_efficiency", return_value=True):
                with patch("performance_tests.run_performance_metrics") as run_simulation:
                    self.assertEqual(performance_tests.main(), 0)

        run_simulation.assert_not_called()

    def test_benchmark_reports_win_loss_and_draw_rates(self):
        output = io.StringIO()
        with redirect_stdout(output):
            performance_tests.run_performance_metrics(games=2, depth=1, seed=19)

        results = output.getvalue()
        self.assertIn("AI Win Rate:", results)
        self.assertIn("Player Win Rate:", results)
        self.assertIn("Draw Rate:", results)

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
        self.assertTrue(game.is_draw())
        self.assertTrue(game.is_terminal_node())

        col, score, nodes, completed_depth = iterative_deepening(game, 4)
        self.assertIsNone(col)
        self.assertEqual(score, 0)
        self.assertEqual(nodes, 0)
        self.assertEqual(completed_depth, 0)

    def test_iterative_deepening_does_not_move_after_a_win(self):
        game = ConnectFour()
        for col in (0, 1, 2, 3):
            game.drop_piece(col, AI_PIECE)

        col, score, nodes, completed_depth = iterative_deepening(game, 4)

        self.assertIsNone(col)
        self.assertGreater(score, 0)
        self.assertEqual(nodes, 0)
        self.assertEqual(completed_depth, 0)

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

    def test_search_functions_reject_invalid_depths(self):
        game = ConnectFour()
        invalid_depths = (-1, 1.5, True)

        for depth in invalid_depths:
            with self.subTest(depth=depth):
                with self.assertRaises(ValueError):
                    minimax(game, depth, float("-inf"), float("inf"), True)
                with self.assertRaises(ValueError):
                    plain_minimax(game, depth, True)
                with self.assertRaises(ValueError):
                    iterative_deepening(game, depth)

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

    def test_move_explanation_distinguishes_invalid_and_full_columns(self):
        game = ConnectFour()
        for piece in (PLAYER_PIECE, AI_PIECE) * 3:
            game.drop_piece(4, piece)

        self.assertIn("full", explain_move(game, 4).lower())
        self.assertIn("invalid", explain_move(game, -1).lower())

    def test_move_explanation_includes_center_or_score(self):
        game = ConnectFour()
        explanation = explain_move(game, 3, 125)
        self.assertTrue("center" in explanation.lower() or "score" in explanation.lower())


if __name__ == "__main__":
    unittest.main()
