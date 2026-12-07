import math
import copy
import time

from game_logic import AI_PIECE, EMPTY, PLAYER_PIECE

WIN_SCORE = 100000000000000
LOSS_SCORE = -10000000000000

def evaluate_window(window, piece):
    score = 0
    opp_piece = PLAYER_PIECE if piece == AI_PIECE else AI_PIECE

    if window.count(piece) == 4:
        score += 100
    elif window.count(piece) == 3 and window.count(EMPTY) == 1:
        score += 5
    elif window.count(piece) == 2 and window.count(EMPTY) == 2:
        score += 2

    if window.count(opp_piece) == 3 and window.count(EMPTY) == 1:
        score -= 4

    return score

def score_position(game, piece):
    score = 0
    board = game.board
    
    # Center column preference
    center_array = [board[r][game.columns//2] for r in range(game.rows)]
    center_count = center_array.count(piece)
    score += center_count * 3

    # Score windows in each row.
    for r in range(game.rows):
        row_array = board[r]
        for c in range(game.columns-3):
            window = row_array[c:c+4]
            score += evaluate_window(window, piece)

    # Score windows in each column.
    for c in range(game.columns):
        col_array = [board[r][c] for r in range(game.rows)]
        for r in range(game.rows-3):
            window = col_array[r:r+4]
            score += evaluate_window(window, piece)

    # Score down-right diagonals.
    for r in range(game.rows-3):
        for c in range(game.columns-3):
            window = [board[r+i][c+i] for i in range(4)]
            score += evaluate_window(window, piece)

    # Score down-left diagonals.
    for r in range(game.rows-3):
        for c in range(game.columns-3):
            window = [board[r+3-i][c+i] for i in range(4)]
            score += evaluate_window(window, piece)

    return score

def get_ordered_locations(game):
    """Return legal columns ordered by preference toward the center."""
    center = game.columns // 2
    locations = game.get_valid_locations()
    return sorted(locations, key=lambda col: (abs(col - center), col))


class _SearchTimeout(Exception):
    pass


class _SearchContext:
    def __init__(self, deadline=None):
        self.deadline = deadline
        self.table = {}
        self.nodes = 0

    def check_time(self):
        if self.deadline is not None and time.monotonic() >= self.deadline:
            raise _SearchTimeout


def _winning_columns(game, piece):
    winning = []
    for col in game.get_valid_locations():
        row = game.drop_piece(col, piece)
        if row >= 0:
            if game.check_win(piece):
                winning.append(col)
            game.board[row][col] = EMPTY
    return winning


def _ordered_search_locations(game, maximizing_player, preferred_col=None):
    locations = game.get_valid_locations()
    if len(locations) < 2:
        return locations

    piece = AI_PIECE if maximizing_player else PLAYER_PIECE
    opponent = PLAYER_PIECE if maximizing_player else AI_PIECE
    winning_moves = set(_winning_columns(game, piece))
    opponent_threats = set(_winning_columns(game, opponent))
    forced_blocks = opponent_threats if len(opponent_threats) == 1 else set()
    center = game.columns // 2

    return sorted(
        locations,
        key=lambda col: (
            col not in winning_moves,
            col not in forced_blocks,
            col != preferred_col,
            abs(col - center),
            col,
        ),
    )


def _terminal_score(game):
    if game.check_win(AI_PIECE):
        return WIN_SCORE
    if game.check_win(PLAYER_PIECE):
        return LOSS_SCORE
    return 0


def _leaf_score(game, maximizing_player):
    piece_to_move = AI_PIECE if maximizing_player else PLAYER_PIECE
    if _winning_columns(game, piece_to_move):
        return WIN_SCORE if maximizing_player else LOSS_SCORE
    return score_position(game, AI_PIECE)


def _validate_depth(depth, name, minimum):
    if not isinstance(depth, int) or isinstance(depth, bool) or depth < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")


def _alphabeta(game, depth, alpha, beta, maximizing_player, context):
    context.check_time()
    context.nodes += 1

    valid_locations = game.get_valid_locations()
    if game.check_win(AI_PIECE) or game.check_win(PLAYER_PIECE) or not valid_locations:
        return None, _terminal_score(game)

    if depth == 0:
        return None, _leaf_score(game, maximizing_player)

    board_key = tuple(tuple(row) for row in game.board)
    key = (board_key, maximizing_player)
    original_alpha, original_beta = alpha, beta
    entry = context.table.get(key)
    preferred_col = entry[3] if entry else None
    if entry and entry[0] >= depth:
        _, cached_score, bound, cached_col = entry
        if bound == "exact":
            return cached_col, cached_score
        if bound == "lower":
            alpha = max(alpha, cached_score)
        else:
            beta = min(beta, cached_score)
        if alpha >= beta:
            return cached_col, cached_score

    ordered_locations = _ordered_search_locations(game, maximizing_player, preferred_col)
    best_col = ordered_locations[0] if ordered_locations else None
    if maximizing_player:
        value = -math.inf
        piece = AI_PIECE
        for col in ordered_locations:
            context.check_time()
            next_game = copy.deepcopy(game)
            next_game.drop_piece(col, piece)
            _, child_score = _alphabeta(next_game, depth - 1, alpha, beta, False, context)
            if child_score > value:
                value, best_col = child_score, col
            alpha = max(alpha, value)
            if alpha >= beta:
                break
    else:
        value = math.inf
        piece = PLAYER_PIECE
        for col in ordered_locations:
            context.check_time()
            next_game = copy.deepcopy(game)
            next_game.drop_piece(col, piece)
            _, child_score = _alphabeta(next_game, depth - 1, alpha, beta, True, context)
            if child_score < value:
                value, best_col = child_score, col
            beta = min(beta, value)
            if alpha >= beta:
                break

    if value <= original_alpha:
        bound = "upper"
    elif value >= original_beta:
        bound = "lower"
    else:
        bound = "exact"
    old_entry = context.table.get(key)
    if old_entry is None or depth >= old_entry[0]:
        context.table[key] = (depth, value, bound, best_col)
    return best_col, value


def _search_at_depth(game, depth, maximizing_player, context):
    return _alphabeta(game, depth, -math.inf, math.inf, maximizing_player, context)


def iterative_deepening(game, max_depth, time_limit=None):
    """Search progressively deeper, returning the best fully searched result."""
    _validate_depth(max_depth, "max_depth", 1)
    if time_limit is not None and time_limit < 0:
        raise ValueError("time_limit must not be negative")

    deadline = None if time_limit is None else time.monotonic() + time_limit
    context = _SearchContext(deadline)
    valid_locations = get_ordered_locations(game)
    if not valid_locations or game.is_terminal_node():
        return None, _terminal_score(game), context.nodes, 0

    best_col = valid_locations[0]
    best_score = score_position(game, AI_PIECE)
    completed_depth = 0
    for depth in range(1, max_depth + 1):
        try:
            col, score = _search_at_depth(game, depth, True, context)
        except _SearchTimeout:
            break
        if col is not None:
            best_col, best_score = col, score
            completed_depth = depth
    return best_col, best_score, context.nodes, completed_depth

def plain_minimax(game, depth, maximizing_player):
    """Plain Minimax without pruning for performance comparison."""
    _validate_depth(depth, "depth", 0)
    valid_locations = game.get_valid_locations()
    is_terminal = game.is_terminal_node()
    nodes_examined = 1 
    
    if depth == 0 or is_terminal:
        if is_terminal:
            if game.check_win(AI_PIECE):
                return (None, WIN_SCORE, nodes_examined)
            elif game.check_win(PLAYER_PIECE):
                return (None, LOSS_SCORE, nodes_examined)
            else:
                return (None, 0, nodes_examined)
        else:
            return (None, _leaf_score(game, maximizing_player), nodes_examined)
            
    if maximizing_player:
        value = -math.inf
        best_col = get_ordered_locations(game)[0] if valid_locations else None
        for col in valid_locations:
            b_copy = copy.deepcopy(game)
            b_copy.drop_piece(col, AI_PIECE)
            new_score = plain_minimax(b_copy, depth-1, False)
            nodes_examined += new_score[2]
            if new_score[1] > value:
                value = new_score[1]
                best_col = col
        return best_col, value, nodes_examined
    else:
        value = math.inf
        best_col = get_ordered_locations(game)[0] if valid_locations else None
        for col in valid_locations:
            b_copy = copy.deepcopy(game)
            b_copy.drop_piece(col, PLAYER_PIECE)
            new_score = plain_minimax(b_copy, depth-1, True)
            nodes_examined += new_score[2]
            if new_score[1] < value:
                value = new_score[1]
                best_col = col
        return best_col, value, nodes_examined

def minimax(game, depth, alpha, beta, maximizing_player):
    """Transposition-cached minimax with alpha-beta pruning."""
    _validate_depth(depth, "depth", 0)
    context = _SearchContext()
    col, score = _alphabeta(game, depth, alpha, beta, maximizing_player, context)
    return col, score, context.nodes