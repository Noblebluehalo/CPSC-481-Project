class ConnectFour:
    def __init__(self):
        self.rows = 6
        self.columns = 7
        self.board = [[0 for _ in range(self.columns)]
                      for _ in range(self.rows)]
        self.current_turn = 1  # Player 1, AI 2

    def drop_piece(self, col, piece):
        if not isinstance(col, int) or col < 0 or col >= self.columns:
            return -1

        for r in range(self.rows-1, -1, -1):
            if self.board[r][col] == 0:
                self.board[r][col] = piece
                return r
        return -1

    def is_valid_location(self, col):
        if not isinstance(col, int) or col < 0 or col >= self.columns:
            return False
        return self.board[0][col] == 0

    def get_next_open_row(self, col):
        # Start at the bottom and return the first open slot.
        for r in range(self.rows-1, -1, -1):
            if self.board[r][col] == 0:
                return r
        return -1

    def get_valid_locations(self):
        return [col for col in range(self.columns) if self.is_valid_location(col)]

    def check_win(self, piece):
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

    def get_winning_cells(self, piece):
        # Return the four connected cells so the GUI can highlight the win.
        directions = [(0, 1), (1, 0), (1, 1), (-1, 1)]  # right, down, diag down, diag up
        for r in range(self.rows):
            for c in range(self.columns):
                for dr, dc in directions:
                    cells = [(r + i*dr, c + i*dc) for i in range(4)]
                    if all(0 <= rr < self.rows and 0 <= cc < self.columns and self.board[rr][cc] == piece for rr, cc in cells):
                        return cells
        return []

    def is_draw(self):
        # The board is full and neither player has connected four.
        return len(self.get_valid_locations()) == 0 and not self.check_win(1) and not self.check_win(2)

    def is_terminal_node(self):
        return self.check_win(1) or self.check_win(2) or len(self.get_valid_locations()) == 0