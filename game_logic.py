from typing import List, Tuple


ROWS = 6
COLUMNS = 7
EMPTY = 0
PLAYER_PIECE = 1
AI_PIECE = 2


class ConnectFour:
    def __init__(self) -> None:
        self.rows = ROWS
        self.columns = COLUMNS
        self.board = [[EMPTY for _ in range(self.columns)]
                      for _ in range(self.rows)]
        self.current_turn = PLAYER_PIECE

    def drop_piece(self, col: int, piece: int) -> int:
        if (
            not isinstance(col, int)
            or isinstance(col, bool)
            or col < 0
            or col >= self.columns
            or isinstance(piece, bool)
            or piece not in (PLAYER_PIECE, AI_PIECE)
        ):
            return -1

        for r in range(self.rows-1, -1, -1):
            if self.board[r][col] == EMPTY:
                self.board[r][col] = piece
                return r
        return -1

    def is_valid_location(self, col: int) -> bool:
        if not isinstance(col, int) or isinstance(col, bool) or col < 0 or col >= self.columns:
            return False
        return self.board[0][col] == EMPTY

    def get_next_open_row(self, col: int) -> int:
        if not isinstance(col, int) or isinstance(col, bool) or col < 0 or col >= self.columns:
            return -1

        # Start at the bottom and return the first open slot.
        for r in range(self.rows-1, -1, -1):
            if self.board[r][col] == EMPTY:
                return r
        return -1

    def get_valid_locations(self) -> List[int]:
        return [col for col in range(self.columns) if self.is_valid_location(col)]

    def check_win(self, piece: int) -> bool:
        if piece not in (PLAYER_PIECE, AI_PIECE):
            return False

        # Check across rows.
        for c in range(self.columns-3):
            for r in range(self.rows):
                if self.board[r][c] == piece and self.board[r][c+1] == piece and self.board[r][c+2] == piece and self.board[r][c+3] == piece:
                    return True
        # Check down columns.
        for c in range(self.columns):
            for r in range(self.rows-3):
                if self.board[r][c] == piece and self.board[r+1][c] == piece and self.board[r+2][c] == piece and self.board[r+3][c] == piece:
                    return True
        # Check the down-right diagonals.
        for c in range(self.columns-3):
            for r in range(self.rows-3):
                if self.board[r][c] == piece and self.board[r+1][c+1] == piece and self.board[r+2][c+2] == piece and self.board[r+3][c+3] == piece:
                    return True
        # Check the down-left diagonals.
        for c in range(self.columns-3):
            for r in range(3, self.rows):
                if self.board[r][c] == piece and self.board[r-1][c+1] == piece and self.board[r-2][c+2] == piece and self.board[r-3][c+3] == piece:
                    return True
        return False

    def get_winning_cells(self, piece: int) -> List[Tuple[int, int]]:
        if piece not in (PLAYER_PIECE, AI_PIECE):
            return []

        # Return the four connected cells so the GUI can highlight the win.
        directions = [(0, 1), (1, 0), (1, 1), (-1, 1)]  # right, down, diag down, diag up
        for r in range(self.rows):
            for c in range(self.columns):
                for dr, dc in directions:
                    cells = [(r + i*dr, c + i*dc) for i in range(4)]
                    if all(0 <= rr < self.rows and 0 <= cc < self.columns and self.board[rr][cc] == piece for rr, cc in cells):
                        return cells
        return []

    def is_draw(self) -> bool:
        # The board is full and neither player has connected four.
        return (
            not self.get_valid_locations()
            and not self.check_win(PLAYER_PIECE)
            and not self.check_win(AI_PIECE)
        )

    def is_terminal_node(self) -> bool:
        return (
            self.check_win(PLAYER_PIECE)
            or self.check_win(AI_PIECE)
            or not self.get_valid_locations()
        )