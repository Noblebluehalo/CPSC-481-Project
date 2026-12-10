CPSC-481 Project
================

To build a Connect Four game where a human plays against an AI opponent.

Connect Four AI
================

Team Members
------------
- Joshua Zamora
- Arturo Sanchez
- Filiberto Oceguera-Huizar
- Timothy Huang

Problem Statement
-----------------
The goal of this project is to build a Connect Four game where a human plays
against an AI opponent. The project explores how game search algorithms choose
moves and how search depth affects playing strength and decision time.

Approach
--------
- Programming Language and Libraries:
  Python, utilizing Tkinter for the graphical interface.
- Algorithms:
  Iterative-deepening minimax with alpha-beta pruning, a transposition table,
  center and tactical move ordering, and immediate win/block detection. Hard
  difficulty searches in a background thread with a three-second time limit.
- Evaluation Function:
  A heuristic function scores board positions at the depth limit based on
  potential lines of four, opponent threats, and center-column control.
  Explicit scores are assigned for terminal wins, losses, and draws.
- Datasets:
  No external training datasets are used. The AI relies entirely on search
  algorithms and a manually designed evaluation function.

AI Search Details
-----------------
The AI uses iterative deepening: it searches to increasing depths and keeps the
best move from the deepest search that finishes. Alpha-beta pruning skips
branches that cannot change the result, while a transposition table reuses
results for board positions already seen during the search. Move ordering
checks immediate wins and forced blocks before preferring columns near the
center.

At the depth limit, the evaluator scores groups of four cells. It rewards the
AI for building lines and controlling the center, and reduces the score when
the opponent has a strong threat. Immediate winning moves are also checked at
the search boundary so the AI can spot tactical opportunities just beyond its
current depth.

Description of the Software
---------------------------
The software is a desktop application consisting of several interconnected
components:

- Front End / GUI:
  A Tkinter window that lets the user select Easy, Medium, or Hard difficulty,
  choose who moves first, and restart the game. It displays the current turn,
  announces a win or draw, highlights the winning four, shows a preview piece
  over the hovered column, and marks the most recent move. A side panel shows
  AI statistics, the "Why this move?" explanation, and a move history. The
  window sizes itself to the screen and the board resizes with the window.
- AI Engine:
  Searches progressively deeper with minimax and alpha-beta pruning, reuses
  positions through a transposition table, prioritizes immediate wins and
  forced blocks, and respects a time limit at hard difficulty.
- Explanation Module ("Why this move?"):
  Uses tactical board checks to identify and display simple tactical reasons
  for a move, such as completing four in a row or blocking an opponent's win.

Layout of the Code
------------------
- main.py:
  Entry point that initializes the Tkinter graphical interface and routes user
  inputs to the game logic.
- game_logic.py:
  Manages the 6x7 board state, validates legal moves, and checks for terminal
  game states (wins and draws).
- ai_agent.py:
  Contains iterative-deepening minimax, alpha-beta pruning, transposition
  caching, tactical move ordering, and the heuristic scoring function.
- explanations.py:
  Handles board checks used to generate tactical insights for "Why this
  move?".
- performance_tests.py:
  Automates gameplay between the AI and a random opponent to gather
  performance data.
- test_project.py:
  Unit tests for move validation, draws, immediate wins and blocks, iterative
  deepening, and move explanations.

Evaluation Metrics
------------------
Performance is quantified through automated testing:

- Win/Loss/Draw Rates:
  The simulation runs a configurable number of games against a random legal-
  move opponent and alternates which side moves first.
- Efficiency:
  Plain minimax and alpha-beta pruning are compared on identical test positions
  at the same depth. Metrics include decision time and the number of positions
  examined, excluding animation time.
- Tactical Accuracy:
  Specific tests check for immediate wins, required blocks, and full columns.


References
----------
Code Bullet. (2020, October 28). Creating the PERFECT Connect 4 A.I. [Video]. YouTube. https://www.youtube.com/watch?v=XRVA5PMSKKE

Allis, V. (1988). A knowledge-based approach of Connect-Four: The game is solved: White wins [Master's thesis, Vrije Universiteit Amsterdam]. https://tromp.github.io/c4/connect4_thesis.pdf

Sawwan, A. (2021, May 5). Artificial intelligence-based Connect 4 player using Python [AI course project, Temple University]. https://cis.temple.edu/~pwang/5603-AI/Project/2021S/Sawwan/AI%20Project.pdf

Way Too Simple. (2024, October 31). How to win Connect 4 every time [Video]. YouTube. https://youtu.be/v6N0JGmi1W4

Source Code Submission Instructions
===================================

System Requirements
-------------------
- OS: Windows, macOS, or Linux.
- Language: Python 3.10 or newer (tested on Python 3.13 and 3.14).
- Libraries:
  Only the Python standard library: tkinter, threading, math, copy, time, and
  unittest. No pip install is needed.

Installation Instructions
-------------------------
1. Download and extract the project ZIP file, or clone the repository:

   git clone https://github.com/Noblebluehalo/CPSC-481-Project.git

2. Open a terminal (macOS/Linux) or Command Prompt/PowerShell (Windows), and go
   to the root folder of the project:

   cd CPSC-481-Project

3. Check that Python 3.10 or newer is installed:

   Windows:
   python --version

   macOS or Linux:
   python3 --version

   If Python is not installed, download it from
   https://www.python.org/downloads/

   On Windows, check "Add python.exe to PATH" during setup.

4. Check that Tkinter is available. This command should finish without an error:

   Windows:
   python -c "import tkinter"

   macOS or Linux:
   python3 -c "import tkinter"

   If it fails:
   - Windows:
     Re-run the python.org installer, choose "Modify", and make sure
     "tcl/tk and IDLE" is checked.
   - macOS (python.org installer):
     Tkinter is included. Reinstall from python.org if it is missing.
   - macOS (Homebrew Python):
     brew install python-tk
   - Ubuntu or Debian Linux:
     sudo apt install python3-tk

Running the Application
-----------------------
From the root folder of the project:

Windows:
python main.py

macOS or Linux:
python3 main.py

No environment variables or extra setup are needed.

How to Play
-----------
- Click a column or press keys 1 through 7 to drop your red piece.
  The AI plays amber.
- Pick Easy, Medium, or Hard on the left panel. A new difficulty is used starting
  with the AI's next move.
- Pick who moves first (Human or AI), then press Restart or the R key to start
  a new game with that setting.
- Use Undo Last Turn or press U to take back a turn. After an AI response, it
  removes both that response and your preceding move. If the AI is still
  thinking, it cancels the search and restores your turn.
- After each AI move, the side panel shows why it chose that move, how long it
  took, and how many positions it examined.

Running the Tests
-----------------
Run the unit tests from the project folder:

Windows:
python -m unittest test_project

macOS or Linux:
python3 -m unittest test_project

Running Performance Tests
-------------------------
Run the minimax comparison and the default 100-game simulation:

python performance_tests.py

On macOS or Linux, use python3:

python3 performance_tests.py

The benchmark accepts options to change the random seed, number of simulated
games, and search depths. For a quick run:

python performance_tests.py --seed 17 --games 5 --game-depth 2 --pruning-depth 2

Use the following command to see all available options:

python performance_tests.py --help

The seed makes generated positions and random opponent moves repeatable.
Measured execution times can still vary between runs and computers.

To compare plain minimax with alpha-beta pruning without running the game
simulation:

python performance_tests.py --skip-simulation

Simulation results include win, loss, and draw rates as well as decision time
and average search-node counts.

Credentials or Test Accounts
----------------------------
None. The application runs locally and does not require a login.
