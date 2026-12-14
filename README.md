# Matrix Chess

A native Python desktop chess game (Pygame) with a Matrix-style black-and-neon-green look.
Everything is strictly 2D. Chess rules come from **python-chess**; the AI is **Stockfish** (with a built-in
fallback engine so the AI works even before you install Stockfish).

## 1. Quick setup (PyCharm)

1. Install **Python 3.12+** (python.org). On Windows tick "Add Python to PATH".
2. Unzip the project and open the `matrix_chess` folder in PyCharm (File > Open).
3. Create the virtual environment: Settings > Project > Python Interpreter > Add Interpreter > Virtualenv (New).
4. In the PyCharm Terminal run: `pip install -r requirements.txt`
5. Right-click `main.py` > **Run 'main'**.

### Without PyCharm
- Windows: double-click `setup_windows.bat`, then `run_windows.bat`.
- macOS/Linux: `bash setup_unix.sh` then `bash run_unix.sh`.

### If `pip install` fails building "pygame" (Python 3.14)
Use **pygame-ce** (already in requirements.txt; same `import pygame`). If you previously installed plain pygame:
`pip uninstall pygame` then `pip install -r requirements.txt`. If anything still misbehaves, install Python 3.12 or 3.13
and recreate the venv.

## 2. Stockfish (optional but recommended)
Without Stockfish the game uses a basic built-in engine (legal but much weaker). To use real Stockfish, do ONE of:
- Put the executable in the project's `engines/` folder (auto-detected), or
- Install it: macOS `brew install stockfish`, Linux `sudo apt install stockfish`, Windows: download from stockfishchess.org, or
- Set the `STOCKFISH_PATH` environment variable, or enter the path in **Settings** and press "Test engine".

Game review/analysis (evaluations, blunder detection, graph) only works with real Stockfish.

## 3. Controls
Click or drag to move - right-click clears selection - `Esc` pause - `F` flip - `U` undo (untimed games) - in review: arrow keys / Home / End.

## 4. Features
- Home, setup, game, pause, game-over, statistics, history, review, Studio, settings, about screens.
- Local 1v1 and vs Stockfish (Beginner, Easy, Medium, Hard, Expert, Maximum Strength), choose side and think time.
  AI runs in a worker thread, the window never blocks; an "Engine thinking" indicator is shown.
- Clocks with increment, resign, draw offers, promotion picker, castling, en passant, undo, rematch, PGN export.
- Threefold repetition and the 50-move rule are claimed automatically.
- SQLite history + statistics computed from stored games (no invented numbers). Abandoned games are stored as `*` and excluded from W/L/D.
- Review: move navigation, Stockfish evaluation graph, best-move arrow, inaccuracy/mistake/blunder tags (real engine data only).
- **Theme & Character Studio**: 7 theme presets, colour pickers + validated HEX, 10 piece styles for all 6 pieces,
  independent white/black and per-piece settings, glow/outline/scale/shadow/trail/animation controls, live preview,
  animation lab, Apply/Cancel/Reset, save/rename/duplicate/delete presets, JSON export/import (validated, never executed).
  Factory presets are locked. Contrast is checked on Apply.
- Procedurally generated sound effects (original, no asset files); the game works fully muted or with no audio device.
- Reduced-motion and performance modes.

Data (database, exports) lives in `~/MatrixChess` (override with `MATRIX_CHESS_HOME`).

## 5. Honest status / limitations
- **Not implemented:** online multiplayer, rating system. (Code is structured so a network layer could be added.)
- Difficulty levels are Stockfish settings (skill level + depth + time); they are **not** calibrated Elo ratings.
- The vs-AI draw offer uses a simple material rule, not an engine evaluation.
- Undo is disabled in timed games (clock state is not rewound).
- This code was written without the ability to run a display in the authoring environment: run `pytest` first, then play-test.
  Please report any visual glitches - layout is tuned for window sizes from 960x640 upward.

## 6. Tests
`pytest` - covers rules, clocks, PGN, classification, database, statistics, theme/character validation,
engine legality + fallback, and rendering of all 10 styles x 6 pieces.

## 7. Troubleshooting
- "Missing dependency": activate the venv and run `pip install -r requirements.txt`.
- `ModuleNotFoundError: config/ui`: open the folder that directly contains `main.py` as the project root.
- No sound: the game continues silently; check your OS audio device.
- Stockfish not found: see section 2; Settings > "Test engine" shows the exact reason.
- Blank/slow window: enable Performance mode in Settings.
