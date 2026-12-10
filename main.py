import tkinter as tk
import tkinter.font as tkfont
from tkinter import messagebox
import math
import threading
import time
import copy
import sys
from game_logic import ConnectFour, EMPTY
from ai_agent import iterative_deepening, AI_PIECE, PLAYER_PIECE, WIN_SCORE, LOSS_SCORE
from explanations import explain_move

# Colors, going for that dark editor look w/ amber as the main accent
BG = "#0f0f11"
PANEL = "#16161a"
PANEL_2 = "#1d1d22"
BORDER = "#2a2a30"
TEXT = "#e8e6e3"
MUTED = "#8b8b93"
DIM = "#55555d"
HOLE = "#0a0a0c"
ACCENT = "#f5a524"
ACCENT_DARK = "#b9790f"
RED = "#e5484d"
RED_DARK = "#a3333a"
GREEN = "#3fb950"

# difficulty name -> search depth
DIFFICULTIES = {"EASY": 2, "MEDIUM": 4, "HARD": 6}
HARD_SEARCH_TIME_LIMIT = 3.0

# drop animation, piece speeds up as it falls
FRAME_MS = 16
START_SPEED = 0.15  # rows per frame
GRAVITY = 0.025


def pick_mono_font(root):
    # Consolas is windows only, Menlo is the mac one, linux usually has DejaVu
    available = set(tkfont.families(root))
    for name in ("Consolas", "Menlo", "SF Mono", "DejaVu Sans Mono", "Courier New"):
        if name in available:
            return name
    return "Courier"


class FlatButton(tk.Label):
    # tk.Button ignores bg colors on mac so this is just a label that acts like a button
    def __init__(self, parent, text, command, font, accent=False, padx=10, pady=6):
        super().__init__(parent, text=text, font=font, padx=padx, pady=pady, cursor="hand2", bd=0, highlightthickness=1)
        self.command = command
        self.accent = accent
        self.selected = False
        self.bind("<Button-1>", lambda e: self.command())
        self.bind("<Enter>", lambda e: self._paint(True))
        self.bind("<Leave>", lambda e: self._paint(False))
        self._paint(False)

    def set_selected(self, value):
        self.selected = value
        self._paint(False)

    def _paint(self, hovered):
        if self.accent:
            bg, fg, border = (ACCENT, BG, ACCENT) if hovered else (PANEL, ACCENT, ACCENT)
        elif self.selected:
            bg, fg, border = "#2a2214", ACCENT, ACCENT
        else:
            bg, fg, border = (PANEL_2, TEXT, BORDER) if hovered else (PANEL, MUTED, BORDER)
        self.config(bg=bg, fg=fg, highlightbackground=border, highlightcolor=border)


class Meter(tk.Canvas):
    # the little segmented bars from the design pic
    SEGMENTS = 20

    def __init__(self, parent, width, height):
        super().__init__(parent, width=width, height=height, bg=PANEL, highlightthickness=0)
        self.w = width
        self.h = height
        self.set(0, GREEN)

    def set(self, ratio, color):
        self.delete("all")
        seg_w = self.w / self.SEGMENTS
        filled = round(max(0.0, min(1.0, ratio)) * self.SEGMENTS)
        if ratio > 0:
            filled = max(filled, 1)  # always show at least 1 bar so it doesnt look broken
        for i in range(self.SEGMENTS):
            x0 = i * seg_w
            self.create_rectangle(x0, 0, x0 + seg_w - 2, self.h, fill=color if i < filled else BORDER, width=0)


class ConnectFourGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Connect Four AI")
        self.root.configure(bg=BG)

        # Keep the interface readable on high-DPI displays.
        self.ui = max(1.0, root.winfo_fpixels("1i") / 96)
        mono = pick_mono_font(root)
        bump = 2 if sys.platform == "darwin" else 0  # mac fonts render smaller
        self.font = (mono, 10 + bump)
        self.font_small = (mono, 9 + bump)
        self.font_title = (mono, 12 + bump)
        self.font_bold = (mono, 11 + bump, "bold")

        self.difficulty = "MEDIUM"
        self.first_move = PLAYER_PIECE

        # token goes up every restart. anything async (AI thread, animation) checks it
        # so an old move cant land on a new board
        self.token = 0
        self.game = ConnectFour()
        self.busy = False
        self.game_over = False
        self.falling = None
        self.hover_col = None
        self.win_cells = []
        self.last_move = None
        self.cell = 0
        self.ox = 0
        self.oy = 0

        self.setup_window()
        self.setup_ui()
        self.set_difficulty(self.difficulty)
        self.set_first_move(self.first_move)
        self.restart()

    def px(self, n):
        return int(n * self.ui)

    def setup_window(self):
        # size the window off the screen so it fits on whatever laptop/monitor
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        w = min(int(sw * 0.75), self.px(1200))
        h = min(int(sh * 0.82), self.px(820))
        self.root.geometry(f"{w}x{h}+{(sw - w) // 2}+{max(0, (sh - h) // 3)}")
        self.root.minsize(self.px(860), self.px(600))

    # ---------- UI building ----------

    def setup_ui(self):
        # Top bar
        top = tk.Frame(self.root, bg=PANEL)
        top.pack(fill=tk.X)
        tk.Frame(self.root, bg=BORDER, height=1).pack(fill=tk.X)

        tk.Label(top, text="||", bg=ACCENT, fg=BG, font=self.font_bold, width=3).pack(side=tk.LEFT, padx=self.px(14), pady=self.px(10), ipady=self.px(4))
        tk.Label(top, text="connect_four.py", bg=PANEL, fg=TEXT, font=self.font_title).pack(side=tk.LEFT)
        tk.Label(top, text=" / cpsc-481 / minimax + alpha-beta", bg=PANEL, fg=MUTED, font=self.font_title).pack(side=tk.LEFT)

        self.status = tk.Label(top, text="", bg=PANEL, font=self.font_small, width=14, padx=self.px(8), pady=self.px(4), highlightthickness=1)
        self.status.pack(side=tk.RIGHT, padx=self.px(14))
        self.move_label = tk.Label(top, text="", bg=PANEL, fg=MUTED, font=self.font_small)
        self.move_label.pack(side=tk.RIGHT, padx=self.px(6))

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill=tk.BOTH, expand=True)

        side = tk.Frame(body, bg=PANEL, width=self.px(310))
        side.pack(side=tk.LEFT, fill=tk.Y)
        side.pack_propagate(False)
        tk.Frame(body, bg=BORDER, width=1).pack(side=tk.LEFT, fill=tk.Y)

        main = tk.Frame(body, bg=BG)
        main.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.build_sidebar(side)
        self.build_board_area(main)

        self.root.bind("<Key>", self.on_key)

    def section(self, parent, title, expand=False):
        frame = tk.Frame(parent, bg=PANEL)
        frame.pack(fill=tk.BOTH if expand else tk.X, expand=expand, padx=self.px(16), pady=(self.px(14), self.px(12)))
        tk.Label(frame, text=title, bg=PANEL, fg=MUTED, font=self.font_small, anchor="w").pack(fill=tk.X, pady=(0, self.px(8)))
        return frame

    def divider(self, parent):
        tk.Frame(parent, bg=BORDER, height=1).pack(fill=tk.X)

    def small_label(self, parent, text):
        tk.Label(parent, text=text, bg=PANEL, fg=DIM, font=self.font_small, anchor="w").pack(fill=tk.X, pady=(0, self.px(4)))

    def button_row(self, parent, options, command):
        # row of toggle buttons (easy/med/hard etc), returns them keyed by value
        row = tk.Frame(parent, bg=PANEL)
        row.pack(fill=tk.X, pady=(0, self.px(10)))
        buttons = {}
        for i, (value, text) in enumerate(options):
            b = FlatButton(row, text, lambda v=value: command(v), self.font_small, padx=4)
            b.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0 if i == 0 else self.px(4), 0))
            buttons[value] = b
        return buttons

    def stat_row(self, parent, name, meter=False):
        row = tk.Frame(parent, bg=PANEL)
        row.pack(fill=tk.X, pady=self.px(3))
        tk.Label(row, text=name, bg=PANEL, fg=MUTED, font=self.font_small, anchor="w").pack(side=tk.LEFT)
        value = tk.Label(row, text="-", bg=PANEL, fg=TEXT, font=self.font_small, anchor="e", width=9)
        value.pack(side=tk.RIGHT)
        bar = None
        if meter:
            bar = Meter(row, self.px(80), self.px(10))
            bar.pack(side=tk.RIGHT, padx=(0, self.px(8)))
        return bar, value

    def build_sidebar(self, side):
        setup = self.section(side, "GAME SETUP")
        self.small_label(setup, "difficulty")
        self.diff_buttons = self.button_row(setup, [(name, name.lower()) for name in DIFFICULTIES], self.set_difficulty)
        self.small_label(setup, "first move")
        self.first_buttons = self.button_row(setup, [(PLAYER_PIECE, "human"), (AI_PIECE, "ai")], self.set_first_move)
        self.small_label(setup, "first move kicks in on restart")
        FlatButton(setup, "UNDO LAST TURN", self.undo_turn, self.font_small).pack(fill=tk.X, pady=(self.px(4), 0))
        FlatButton(setup, "RESTART  ->", self.confirm_restart, self.font_small, accent=True).pack(fill=tk.X, pady=(self.px(4), 0))
        self.divider(side)

        stats = self.section(side, "AI STATS")
        self.time_meter, self.time_value = self.stat_row(stats, "decision time", meter=True)
        self.node_meter, self.node_value = self.stat_row(stats, "nodes checked", meter=True)
        self.pruned_meter, self.pruned_value = self.stat_row(stats, "pruned (est.)", meter=True)
        _, self.score_value = self.stat_row(stats, "board score")
        _, self.depth_value = self.stat_row(stats, "search depth")
        _, self.total_value = self.stat_row(stats, "nodes this game")
        _, self.avg_value = self.stat_row(stats, "avg time / move")
        self.divider(side)

        why = self.section(side, "WHY THIS MOVE?")
        self.why_label = tk.Label(why, text="", bg=PANEL, fg=TEXT, font=self.font_small, justify=tk.LEFT, anchor="w", wraplength=self.px(270))
        self.why_label.pack(fill=tk.X)
        self.divider(side)

        hist = self.section(side, "MOVE HISTORY", expand=True)
        self.history = tk.Text(hist, bg=BG, fg=TEXT, font=self.font_small, relief=tk.FLAT, bd=0, height=4,
                               highlightthickness=1, highlightbackground=BORDER, highlightcolor=BORDER,
                               padx=self.px(8), pady=self.px(6), wrap="none", cursor="arrow")
        self.history.pack(fill=tk.BOTH, expand=True, pady=(0, self.px(4)))
        self.history.tag_configure("you", foreground=RED)
        self.history.tag_configure("ai", foreground=ACCENT)
        self.history.tag_configure("num", foreground=DIM)
        self.history.config(state=tk.DISABLED)

    def build_board_area(self, main):
        header = tk.Frame(main, bg=BG)
        header.pack(fill=tk.X, padx=self.px(20), pady=(self.px(12), 0))

        tab = tk.Frame(header, bg=BG)
        tab.pack(side=tk.LEFT)
        tk.Label(tab, text="board", bg=BG, fg=TEXT, font=self.font).pack(padx=self.px(10))
        tk.Frame(tab, bg=ACCENT, height=2).pack(fill=tk.X, pady=(self.px(6), 0))

        legend = tk.Frame(header, bg=BG)
        legend.pack(side=tk.RIGHT)
        for color, name in ((RED, "you"), (ACCENT, "ai")):
            tk.Label(legend, text="●", bg=BG, fg=color, font=self.font).pack(side=tk.LEFT, padx=(self.px(10), self.px(4)))
            tk.Label(legend, text=name, bg=BG, fg=MUTED, font=self.font_small).pack(side=tk.LEFT)

        tk.Frame(main, bg=BORDER, height=1).pack(fill=tk.X, padx=self.px(20))

        tk.Label(main, text="click a column or press 1-7  ·  U undo turn  ·  R restart", bg=BG, fg=DIM, font=self.font_small).pack(side=tk.BOTTOM, pady=(0, self.px(10)))

        self.canvas = tk.Canvas(main, bg=BG, highlightthickness=0, cursor="hand2")
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=self.px(20), pady=self.px(10))
        self.canvas.bind("<Configure>", lambda e: self.draw())
        self.canvas.bind("<Motion>", self.on_hover)
        self.canvas.bind("<Leave>", self.on_leave)
        self.canvas.bind("<Button-1>", self.on_click)

    # ---------- drawing ----------

    def _layout(self):
        # figure out cell size from the canvas size so the board grows/shrinks w/ the window
        w = max(self.canvas.winfo_width(), 1)
        h = max(self.canvas.winfo_height(), 1)
        rows, cols = self.game.rows, self.game.columns
        # +1 row up top for the drop preview and a lil extra at the bottom for the col numbers
        self.cell = min(w / cols, h / (rows + 1.7))
        self.ox = (w - self.cell * cols) / 2
        self.oy = (h - self.cell * (rows + 1.7)) / 2 + self.cell

    def _center(self, r, c):
        return self.ox + c * self.cell + self.cell / 2, self.oy + r * self.cell + self.cell / 2

    def _col_at(self, x):
        if self.cell <= 0:
            return None
        c = int((x - self.ox) // self.cell)
        return c if 0 <= c < self.game.columns else None

    def draw(self):
        cv = self.canvas
        cv.delete("all")
        self._layout()
        cell, rows, cols = self.cell, self.game.rows, self.game.columns
        if cell < 4:
            return  # window not actually shown yet

        rad = cell * 0.38
        pad = cell * 0.12
        outline_w = max(1, cell * 0.03)
        hover = self.hover_col if (self.hover_col is not None and self.can_human_move()) else None

        cv.create_rectangle(self.ox - pad, self.oy - pad, self.ox + cols * cell + pad, self.oy + rows * cell + pad, fill=PANEL, outline=BORDER)
        if hover is not None:
            cv.create_rectangle(self.ox + hover * cell, self.oy - pad, self.ox + (hover + 1) * cell, self.oy + rows * cell + pad, fill=PANEL_2, outline="")

        for r in range(rows):
            for c in range(cols):
                x, y = self._center(r, c)
                piece = self.game.board[r][c]
                if piece == PLAYER_PIECE:
                    fill, line = RED, RED_DARK
                elif piece == AI_PIECE:
                    fill, line = ACCENT, ACCENT_DARK
                else:
                    fill, line = HOLE, BORDER
                cv.create_oval(x - rad, y - rad, x + rad, y + rad, fill=fill, outline=line, width=outline_w)

        # little dot on the last piece played so you can tell what the AI just did
        if self.last_move and not self.win_cells:
            x, y = self._center(*self.last_move)
            d = cell * 0.07
            cv.create_oval(x - d, y - d, x + d, y + d, fill=BG, outline="")

        if self.win_cells:
            ring = rad + cell * 0.05
            for r, c in self.win_cells:
                x, y = self._center(r, c)
                cv.create_oval(x - ring, y - ring, x + ring, y + ring, outline=TEXT, width=max(2, cell * 0.04))
            x1, y1 = self._center(*self.win_cells[0])
            x2, y2 = self._center(*self.win_cells[-1])
            cv.create_line(x1, y1, x2, y2, fill=TEXT, width=max(3, cell * 0.06), capstyle=tk.ROUND)

        if self.falling:
            col, pos, piece = self.falling
            x, y = self._center(pos, col)
            fill, line = (RED, RED_DARK) if piece == PLAYER_PIECE else (ACCENT, ACCENT_DARK)
            cv.create_oval(x - rad, y - rad, x + rad, y + rad, fill=fill, outline=line, width=outline_w)
        elif hover is not None:
            # ghost piece above the col you're hovering
            x, y = self._center(-1, hover)
            cv.create_oval(x - rad, y - rad, x + rad, y + rad, outline=RED, width=max(2, cell * 0.03))

        for c in range(cols):
            x = self._center(0, c)[0]
            y = self.oy + rows * cell + cell * 0.4
            cv.create_text(x, y, text=str(c + 1), fill=ACCENT if c == hover else DIM, font=self.font_small)

    # ---------- input ----------

    def can_human_move(self):
        return not self.game_over and not self.busy and self.game.current_turn == PLAYER_PIECE

    def on_hover(self, event):
        col = self._col_at(event.x)
        if col != self.hover_col:
            self.hover_col = col
            if not self.falling:
                self.draw()

    def on_leave(self, event):
        self.hover_col = None
        if not self.falling:
            self.draw()

    def on_click(self, event):
        col = self._col_at(event.x)
        if col is not None:
            self.try_human_move(col)

    def on_key(self, event):
        if event.char in "1234567" and event.char:
            self.try_human_move(int(event.char) - 1)
        elif event.char.lower() == "u":
            self.undo_turn()
        elif event.char.lower() == "r":
            self.confirm_restart()

    def try_human_move(self, col):
        if not self.can_human_move() or not self.game.is_valid_location(col):
            return
        self.animate_drop(col, PLAYER_PIECE, lambda: self.after_drop(col, PLAYER_PIECE))

    # ---------- game flow ----------

    def animate_drop(self, col, piece, on_done):
        self.busy = True
        target = self.game.get_next_open_row(col)
        token = self.token
        self.falling = [col, -1.0, piece]
        speed = START_SPEED

        def step():
            nonlocal speed
            if token != self.token:
                return  # game got restarted mid drop, just bail
            self.falling[1] += speed
            speed += GRAVITY
            if self.falling[1] >= target:
                self.falling = None
                on_done()
                return
            self.draw()
            self.root.after(FRAME_MS, step)

        step()

    def after_drop(self, col, piece, elapsed=None, why=None, nodes=0, depth=0, score=0):
        row = self.game.drop_piece(col, piece)
        self.last_move = (row, col)
        self.move_count += 1
        self.move_history.append({
            "row": row,
            "col": col,
            "piece": piece,
            "elapsed": elapsed,
            "why": why,
            "nodes": nodes,
            "depth": depth,
            "score": score,
        })
        if piece == AI_PIECE and elapsed is not None:
            self.update_stats(elapsed, nodes, depth, score)
        self.move_label.config(text=f"move {self.move_count:02d}")
        self.log_move(piece, col, elapsed)
        if why:
            self.why_label.config(text=why)

        if self.game.check_win(piece):
            self.win_cells = self.game.get_winning_cells(piece)
            self.end_game("YOU WIN" if piece == PLAYER_PIECE else "AI WINS", GREEN if piece == PLAYER_PIECE else ACCENT)
        elif self.game.is_draw():
            self.end_game("DRAW", MUTED)
        else:
            self.game.current_turn = AI_PIECE if piece == PLAYER_PIECE else PLAYER_PIECE
            if self.game.current_turn == AI_PIECE:
                self.start_ai_turn()
            else:
                self.busy = False
                self.set_status("YOUR TURN", RED)
        self.draw()

    def end_game(self, text, color):
        self.game_over = True
        self.busy = False
        self.set_status(text, color)

    def start_ai_turn(self):
        self.busy = True
        depth = DIFFICULTIES[self.difficulty]
        token = self.token
        snapshot = copy.deepcopy(self.game)
        result = {}

        def worker():
            # timing only the search, not the animation
            start = time.perf_counter()
            time_limit = HARD_SEARCH_TIME_LIMIT if depth == DIFFICULTIES["HARD"] else None
            try:
                col, score, nodes, completed_depth = iterative_deepening(snapshot, depth, time_limit)
                why = explain_move(snapshot, col, score) if col is not None else ""
            except Exception as error:
                result["error"] = f"{type(error).__name__}: {error}"
                return

            result["elapsed"] = time.perf_counter() - start
            result["col"] = col
            result["nodes"] = nodes
            result["score"] = score
            result["depth"] = completed_depth
            result["why"] = why

        thread = threading.Thread(target=worker, daemon=True)
        thread.start()
        self.poll_ai(thread, result, token, depth, 0)

    def poll_ai(self, thread, result, token, depth, ticks):
        # checking on the thread from the main loop instead of having the thread touch tkinter,
        # tkinter isnt thread safe and it can crash on mac
        if token != self.token:
            return
        if thread.is_alive():
            self.set_status("AI THINKING" + "." * (ticks // 6 % 4), ACCENT)
            self.root.after(50, self.poll_ai, thread, result, token, depth, ticks + 1)
            return

        if "error" in result:
            self.busy = False
            self.set_status("AI ERROR", RED)
            self.why_label.config(text=f"AI search failed: {result['error']}")
            return

        col = result.get("col")
        if col is None:
            self.busy = False
            self.set_status("NO AI MOVE", RED)
            self.why_label.config(text="The AI search finished without selecting a move.")
            return
        self.animate_drop(
            col,
            AI_PIECE,
            lambda: self.after_drop(
                col,
                AI_PIECE,
                result["elapsed"],
                result["why"],
                result["nodes"],
                result["depth"],
                result["score"],
            ),
        )

    def full_tree_size(self, depth):
        # how many positions a search w/ no pruning would check at this depth (7 + 49 + 343...)
        # assumes all 7 cols are open so its an estimate, gets less accurate late game when cols fill up
        return sum(self.game.columns ** k for k in range(depth + 1))

    def format_score(self, score):
        # win/loss scores are huge numbers so just show WIN or LOSS for those
        if score >= WIN_SCORE:
            return "WIN", GREEN
        if score <= LOSS_SCORE:
            return "LOSS", RED
        return f"{score:+,}", TEXT

    def update_stats(self, elapsed, nodes, depth, score):
        self.ai_moves += 1
        self.total_nodes += nodes
        self.total_time += elapsed

        self._show_stats(elapsed, nodes, depth, score)

    def _show_stats(self, elapsed, nodes, depth, score):
        # time bar maxes out at 2s, goes amber/red if its getting slow
        color = GREEN if elapsed < 0.5 else ACCENT if elapsed < 1.5 else RED
        self.time_meter.set(elapsed / 2.0, color)
        self.time_value.config(text=f"{elapsed:.3f}s")
        # nodes on a log scale cause hard mode is way bigger than easy
        self.node_meter.set(math.log10(nodes + 1) / 5, ACCENT)
        self.node_value.config(text=f"{nodes:,}")

        # % pruned = how much smaller our search was vs checking every position
        if depth > 0:
            pruned = max(0.0, 1 - nodes / self.full_tree_size(depth))
            self.pruned_meter.set(pruned, GREEN)
            self.pruned_value.config(text=f"{pruned:.0%}")
        else:
            self.pruned_meter.set(0, GREEN)
            self.pruned_value.config(text="-")

        score_text, score_color = self.format_score(score)
        self.score_value.config(text=score_text, fg=score_color)
        self.depth_value.config(text=str(depth))
        self.total_value.config(text=f"{self.total_nodes:,}")
        self.avg_value.config(text=f"{self.total_time / self.ai_moves:.3f}s")

    def refresh_ai_stats(self):
        ai_moves = [move for move in self.move_history if move["piece"] == AI_PIECE]
        self.ai_moves = len(ai_moves)
        self.total_nodes = sum(move["nodes"] for move in ai_moves)
        self.total_time = sum(move["elapsed"] for move in ai_moves)

        if ai_moves:
            last_move = ai_moves[-1]
            self._show_stats(last_move["elapsed"], last_move["nodes"], last_move["depth"], last_move["score"])
            return

        self.time_meter.set(0, GREEN)
        self.node_meter.set(0, ACCENT)
        self.pruned_meter.set(0, GREEN)
        for label in (self.time_value, self.node_value, self.pruned_value, self.score_value, self.depth_value, self.total_value, self.avg_value):
            label.config(text="-", fg=TEXT)

    def log_move(self, piece, col, elapsed=None, move_number=None):
        if move_number is None:
            move_number = self.move_count
        self.history.config(state=tk.NORMAL)
        self.history.insert(tk.END, f"{move_number:02d}  ", "num")
        if piece == PLAYER_PIECE:
            self.history.insert(tk.END, "YOU", "you")
            self.history.insert(tk.END, f"  col {col + 1}\n")
        else:
            self.history.insert(tk.END, "AI ", "ai")
            self.history.insert(tk.END, f"  col {col + 1}   {elapsed:.2f}s\n")
        self.history.see(tk.END)
        self.history.config(state=tk.DISABLED)

    def set_status(self, text, color):
        self.status.config(text=text, fg=color, highlightbackground=color, highlightcolor=color)

    def set_difficulty(self, name):
        # can change mid game, the AI just uses the new depth on its next move
        self.difficulty = name
        for key, b in self.diff_buttons.items():
            b.set_selected(key == name)

    def set_first_move(self, who):
        self.first_move = who
        for key, b in self.first_buttons.items():
            b.set_selected(key == who)

    def confirm_restart(self):
        if self.move_count == 0 or self.game_over:
            self.restart()
            return

        confirmed = messagebox.askyesno(
            "Restart game",
            "Restart and clear the current game?",
            parent=self.root,
        )
        if confirmed:
            self.restart()

    def undo_turn(self):
        if not self.move_history:
            return

        self.token += 1
        self.busy = False
        self.falling = None
        self.game_over = False
        self.win_cells = []

        last_move = self.move_history.pop()
        moves_to_undo = [last_move]
        if (
            last_move["piece"] == AI_PIECE
            and self.move_history
            and self.move_history[-1]["piece"] == PLAYER_PIECE
        ):
            moves_to_undo.append(self.move_history.pop())

        for move in moves_to_undo:
            self.game.board[move["row"]][move["col"]] = EMPTY

        self.move_count = len(self.move_history)
        self.game.current_turn = PLAYER_PIECE
        self.last_move = (
            (self.move_history[-1]["row"], self.move_history[-1]["col"])
            if self.move_history
            else None
        )
        self.move_label.config(text=f"move {self.move_count:02d}")
        self.why_label.config(text="Your turn. The last turn was undone.")
        self.refresh_move_history()
        self.refresh_ai_stats()
        self.set_status("YOUR TURN", RED)
        self.draw()

    def refresh_move_history(self):
        self.history.config(state=tk.NORMAL)
        self.history.delete("1.0", tk.END)
        for move_number, move in enumerate(self.move_history, start=1):
            self.log_move(
                move["piece"],
                move["col"],
                move["elapsed"],
                move_number,
            )
        self.history.config(state=tk.DISABLED)

    def restart(self):
        self.token += 1
        self.game = ConnectFour()
        self.game.current_turn = self.first_move
        self.busy = False
        self.game_over = False
        self.falling = None
        self.win_cells = []
        self.last_move = None
        self.move_count = 0
        self.move_history = []
        self.ai_moves = 0
        self.total_nodes = 0
        self.total_time = 0.0

        self.move_label.config(text="move 00")
        self.time_meter.set(0, GREEN)
        self.node_meter.set(0, ACCENT)
        self.pruned_meter.set(0, GREEN)
        for label in (self.time_value, self.node_value, self.pruned_value, self.score_value, self.depth_value, self.total_value, self.avg_value):
            label.config(text="-", fg=TEXT)
        self.why_label.config(text="AI hasn't moved yet.")
        self.history.config(state=tk.NORMAL)
        self.history.delete("1.0", tk.END)
        self.history.config(state=tk.DISABLED)

        self.draw()
        if self.game.current_turn == AI_PIECE:
            self.start_ai_turn()
        else:
            self.set_status("YOUR TURN", RED)


if __name__ == "__main__":
    # makes it not blurry on windows laptops w/ display scaling on
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    root = tk.Tk()
    gui = ConnectFourGUI(root)
    root.mainloop()
