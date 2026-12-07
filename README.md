# CPSC-481-Project
To build a Connect Four game where a human plays against an AI opponent.

# Connect Four AI

## Team Members
* **Joshua Zamora:** 
* **Arturo Sanchez:** 
* **Filiberto Oceguera-Huizar:** 
* **Timothy Huang:** 

## Problem Statement
The goal of this project is to build a Connect Four game where a human plays against an AI opponent. The project explores how game search algorithms choose moves and how search depth affects playing strength and decision time.

## Approach
* **Programming Language & Libraries:** Python, utilizing Tkinter for the graphical interface.
* **Algorithms:** Iterative-deepening minimax with alpha-beta pruning, a transposition table, center/tactical move ordering, and immediate win/block detection. Hard difficulty searches in a background thread with a three-second time limit.
* **Evaluation Function:** A heuristic function scores board positions at the depth limit based on potential lines of four, opponent threats, and center column control. Explicit scores are assigned for terminal wins, losses, and draws.
* **Datasets:** No external training datasets are used; the AI relies entirely on search algorithms and the manually designed evaluation function.

## AI Search Details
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

## Description of the Software
The software is a desktop application consisting of several interconnected components:
* **Front-End / GUI:** Lets the user select a difficulty level, choose who moves first, restart the game, and displays the current turn and game results (win/draw).
* **AI Engine:** Searches progressively deeper with minimax and alpha-beta pruning, reuses positions through a transposition table, prioritizes immediate wins and forced blocks, and respects a time limit at hard difficulty.
* **Explanation Module ("Why this move?"):** Uses tactical board checks to identify and display simple tactical reasons for a move, such as completing four in a row or blocking an opponent's win.

## Layout of the Code
* `main.py`: Entry point that initializes the Tkinter graphical interface and routes user inputs to the game logic.
* `game_logic.py`: Manages the 6x7 board state, validates legal moves, and checks for terminal game states (wins/draws).
* `ai_agent.py`: Contains iterative-deepening minimax, alpha-beta pruning, transposition caching, tactical move ordering, and the heuristic scoring function.
* `explanations.py`: Handles the board checks to generate the "Why this move?" tactical insights.
* `performance_tests.py`: Scripts to automate gameplay between the AI and a random opponent to gather performance data.

## Evaluation Metrics
Performance is quantified through automated testing:
* **Win/Loss/Draw Rates:** The simulation runs a configurable number of games against a random legal-move opponent and alternates which side moves first.
* **Efficiency:** Plain minimax and alpha-beta pruning are compared on identical test positions at the same depth. Metrics recorded include decision time and the number of positions examined (excluding animation time).
* **Tactical Accuracy:** Specific tests check for immediate wins, required blocks, and full columns.

## Conclusion and Future Work
*(To be populated at the end of Week 8 after final bugs are fixed and testing is complete. Summarize main lessons learned and ideas for improvement.)*

## References
*(To be populated. Will list any course materials, tutorials, or papers used to study the algorithms.)*

---

## Source Code Submission Instructions

### System Requirements
* **OS:** Windows, macOS, or Linux.
* **Language:** Python 3.x.
* **Libraries:** `tkinter` (included in standard Python library).

### Installation Instructions
1. Download and extract the project `.zip` file, or clone the repository.
2. Open a terminal or command prompt and navigate to the root folder of the project.
3. Ensure Python 3.x is installed on your system by running:

```bash
python --version
```

### Running the Game
From the project folder, start the graphical game with:

```bash
python main.py
```

### Running the Tests
Run the unit tests from the project folder:

```bash
python -m unittest test_project.py
```

### Running Performance Tests
Run the minimax comparison and the default 100-game simulation with:

```bash
python performance_tests.py
```

The benchmark accepts options to change the random seed, number of simulated
games, and search depths. For a quick run:

```bash
python performance_tests.py --seed 17 --games 5 --game-depth 2 --pruning-depth 2
```

Use `python performance_tests.py --help` to see all available options. The seed
makes the generated positions and random opponent moves repeatable; measured
execution times can still vary between runs and computers.
