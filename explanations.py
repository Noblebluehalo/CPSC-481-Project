import copy
from ai_agent import score_position
from game_logic import AI_PIECE, EMPTY, PLAYER_PIECE

def _open_three_count(game, piece):
    count = 0
    board = game.board
    opponent_piece = PLAYER_PIECE if piece == AI_PIECE else AI_PIECE

    windows = []
    for r in range(game.rows):
        for c in range(game.columns - 3):
            windows.append([board[r][c + i] for i in range(4)])
    for c in range(game.columns):
        for r in range(game.rows - 3):
            windows.append([board[r + i][c] for i in range(4)])
    for r in range(game.rows - 3):
        for c in range(game.columns - 3):
            windows.append([board[r + i][c + i] for i in range(4)])
            windows.append([board[r + 3 - i][c + i] for i in range(4)])

    for window in windows:
        if window.count(piece) == 3 and window.count(EMPTY) == 1:
            if opponent_piece not in window:
                count += 1
    return count


def explain_move(game, col, minimax_score=None):
    """Explain why a selected AI move is strong in tactical or positional terms."""
    if not game.is_valid_location(col):
        if isinstance(col, int) and not isinstance(col, bool) and 0 <= col < game.columns:
            return "No move was made because the selected column is full."
        return "No move was made because the selected column is invalid."

    ai_game = copy.deepcopy(game)
    ai_game.drop_piece(col, AI_PIECE)

    if ai_game.check_win(AI_PIECE):
        return "Completes four in a row for an immediate win."

    player_game = copy.deepcopy(game)
    player_game.drop_piece(col, PLAYER_PIECE)
    if player_game.check_win(PLAYER_PIECE):
        return "Blocks the opponent's immediate winning threat."

    before_ai_threats = _open_three_count(game, AI_PIECE)
    after_ai_threats = _open_three_count(ai_game, AI_PIECE)
    before_player_threats = _open_three_count(game, PLAYER_PIECE)
    after_player_threats = _open_three_count(ai_game, PLAYER_PIECE)

    if after_player_threats < before_player_threats:
        return "Reduces the opponent's open three-in-a-row threats."
    if after_ai_threats > before_ai_threats:
        return "Creates a new open three-in-a-row threat."

    before_score = score_position(game, AI_PIECE)
    after_score = score_position(ai_game, AI_PIECE)
    score_change = after_score - before_score

    center = game.columns // 2
    if col == center:
        if minimax_score is not None:
            return f"Controls the center column and improves the position (search score {minimax_score:+.0f})."
        return "Controls the center column, the strongest positional square."

    distance = abs(col - center)
    if distance == 1:
        return "Strengthens central control while creating future alignment opportunities."
    if score_change > 0:
        return f"Improves the AI position by {score_change} heuristic points."
    if minimax_score is not None:
        return f"Is the best available search result (score {minimax_score:+.0f})."
    return "Maintains flexibility and creates future alignment opportunities."