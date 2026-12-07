import argparse
import copy
import math
import random
import time

from game_logic import ConnectFour
from ai_agent import minimax, plain_minimax, AI_PIECE, PLAYER_PIECE


def test_pruning_efficiency(depth=4, seed=42):
    """Compare plain minimax and alpha-beta pruning on the same position."""
    print(f"\n--- Pruning Comparison (Depth {depth}) ---")
    game = ConnectFour()
    rng = random.Random(seed)

    # Build a short legal position without starting from an already-won board.
    for move_number in range(8):
        piece = AI_PIECE if move_number % 2 == 0 else PLAYER_PIECE
        valid = game.get_valid_locations()
        rng.shuffle(valid)
        for col in valid:
            row = game.drop_piece(col, piece)
            if not game.check_win(piece):
                break
            game.board[row][col] = 0
        else:
            break

    # Test Plain Minimax
    game_copy_1 = copy.deepcopy(game)
    start_time_plain = time.perf_counter()
    col_plain, score_plain, nodes_plain = plain_minimax(game_copy_1, depth, True)
    time_plain = time.perf_counter() - start_time_plain

    # Test Alpha-Beta
    game_copy_2 = copy.deepcopy(game)
    start_time_ab = time.perf_counter()
    col_ab, score_ab, nodes_ab = minimax(game_copy_2, depth, -math.inf, math.inf, True)
    time_ab = time.perf_counter() - start_time_ab

    print(f"Plain Minimax: Score = {score_plain}, Nodes = {nodes_plain}, Time = {time_plain:.4f}s")
    print(f"Alpha-Beta:    Score = {score_ab}, Nodes = {nodes_ab}, Time = {time_ab:.4f}s")

    if score_plain == score_ab:
        print("Success: Both algorithms returned the same minimax score.")
    else:
        print("Error: Algorithms returned different scores!")
    return score_plain == score_ab


def run_performance_metrics(games=100, depth=3, seed=42):
    """Run AI games against a random opponent and report aggregate metrics."""
    if games < 1:
        raise ValueError("games must be at least 1")
    rng = random.Random(seed)
    print(f"\n--- {games} Game Simulation (Depth {depth}, Seed {seed}) ---")
    wins, losses, draws = 0, 0, 0
    total_ai_time = 0
    total_nodes = 0
    moves_made = 0

    for i in range(games):
        game = ConnectFour()
        # Evenly split starting positions
        turn = AI_PIECE if i % 2 == 0 else PLAYER_PIECE 
        
        while not game.is_terminal_node():
            if turn == PLAYER_PIECE:
                valid = game.get_valid_locations()
                if valid:
                    game.drop_piece(rng.choice(valid), PLAYER_PIECE)
                turn = AI_PIECE
            else:
                start_time = time.perf_counter()
                col, _, nodes = minimax(game, depth, -math.inf, math.inf, True)
                total_ai_time += time.perf_counter() - start_time
                total_nodes += nodes
                moves_made += 1
                if col is not None:
                    game.drop_piece(col, AI_PIECE)
                turn = PLAYER_PIECE

        if game.check_win(AI_PIECE):
            wins += 1
        elif game.check_win(PLAYER_PIECE):
            losses += 1
        else:
            draws += 1
            
        if (i + 1) % 25 == 0 or i + 1 == games:
            print(f"Completed {i + 1}/{games} games...")

    print("\nFinal Results:")
    print(f"AI Wins: {wins} | Losses: {losses} | Draws: {draws}")
    print(
        f"AI Win Rate: {wins / games:.1%} | "
        f"Player Win Rate: {losses / games:.1%} | "
        f"Draw Rate: {draws / games:.1%}"
    )
    print(f"Avg AI Decision Time: {total_ai_time / max(1, moves_made):.4f} seconds per move")
    print(f"Avg Nodes Expanded: {total_nodes / max(1, moves_made):.1f} per move")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compare minimax search and simulate Connect Four games."
    )
    parser.add_argument("--seed", type=int, default=42, help="Random seed (default: 42)")
    parser.add_argument("--games", type=int, default=100, help="Simulation games (default: 100)")
    parser.add_argument("--game-depth", type=int, default=3, help="AI simulation search depth")
    parser.add_argument("--pruning-depth", type=int, default=4, help="Search depth for the pruning comparison")
    parser.add_argument(
        "--skip-simulation",
        action="store_true",
        help="Run the pruning comparison without simulating games",
    )
    args = parser.parse_args()

    if args.games < 1:
        parser.error("--games must be at least 1")
    if args.game_depth < 1 or args.pruning_depth < 1:
        parser.error("search depths must be at least 1")

    if not test_pruning_efficiency(args.pruning_depth, args.seed):
        return 1

    if args.skip_simulation:
        return 0

    run_performance_metrics(args.games, args.game_depth, args.seed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())