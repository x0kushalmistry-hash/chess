"""Stockfish integration (python-chess UCI) running in a worker thread, with a built-in fallback."""
from __future__ import annotations
import os
import queue
import shutil
import threading
from pathlib import Path
import chess
import chess.engine
from engine import basic_engine
from engine.levels import LEVELS

INSTALL_HELP = ("Stockfish was not found. Install it (Windows: download from stockfishchess.org; macOS: "
                "'brew install stockfish'; Linux: 'sudo apt install stockfish'), then either put the executable "
                "in the project's 'engines' folder, set the STOCKFISH_PATH environment variable, or enter the "
                "path in Settings. Until then the built-in basic engine is used.")


def find_stockfish(configured: str = "") -> str | None:
    for c in (configured, os.environ.get("STOCKFISH_PATH", "")):
        if c:
            p = Path(c).expanduser()
            if p.is_file():
                return str(p)
    for n in ("stockfish", "stockfish.exe"):
        w = shutil.which(n)
        if w:
            return w
    eng = Path(__file__).resolve().parent.parent / "engines"
    if eng.is_dir():
        for p in sorted(eng.rglob("*")):
            if p.is_file() and "stockfish" in p.name.lower() and p.suffix.lower() in ("", ".exe"):
                return str(p)
    return None


class EngineManager:
    def __init__(self) -> None:
        self.status = "Not started"
        self.using_stockfish = False
        self.engine_name = "Built-in engine"
        self.error: str | None = None
        self.thinking = False
        self.ready = threading.Event()
        self.progress = (0, 0)
        self._q: queue.Queue = queue.Queue()
        self._out: queue.Queue = queue.Queue()
        self._thread: threading.Thread | None = None
        self._token = 0
        self._atoken = 0

    # ---- lifecycle ----
    def start(self, configured_path: str = "") -> None:
        self.shutdown()
        self._q, self._out = queue.Queue(), queue.Queue()
        self.ready.clear()
        self.status = "Starting engine..."
        self._thread = threading.Thread(target=self._run, args=(configured_path,), daemon=True, name="engine")
        self._thread.start()

    def shutdown(self) -> None:
        if self._thread and self._thread.is_alive():
            self._token += 1
            self._q.put(None)
            self._thread.join(timeout=3)
        self._thread = None

    def _run(self, configured: str) -> None:
        engine = None
        path = find_stockfish(configured)
        if path:
            try:
                engine = chess.engine.SimpleEngine.popen_uci(path, timeout=15)
                self.using_stockfish = True
                self.engine_name = engine.id.get("name", "Stockfish")
                self.status, self.error = f"{self.engine_name} ready", None
            except Exception as ex:  # noqa: BLE001
                self.using_stockfish = False
                self.engine_name = "Built-in engine"
                self.error = f"Stockfish failed to start: {ex}"
                self.status = "Stockfish failed - using built-in engine"
        else:
            self.using_stockfish = False
            self.engine_name = "Built-in engine"
            self.error = INSTALL_HELP
            self.status = "Stockfish not found - using built-in engine"
        self.ready.set()
        while True:
            task = self._q.get()
            if task is None:
                break
            try:
                if task[0] == "move":
                    self._do_move(engine, *task[1:])
                elif task[0] == "analyse":
                    self._do_analyse(engine, *task[1:])
            except Exception as ex:  # noqa: BLE001
                if task[0] == "move":
                    board = task[2]
                    legal = list(board.legal_moves)
                    if legal:
                        self._out.put(("move", task[1], legal[0]))
                else:
                    self._out.put(("analysis_error", task[1], str(ex)))
        if engine is not None:
            try:
                engine.quit()
            except Exception:  # noqa: BLE001
                pass

    # ---- moves ----
    def request_move(self, board: chess.Board, level: int, think_ms: int) -> int:
        self._token += 1
        self.thinking = True
        self._q.put(("move", self._token, board.copy(), level, think_ms))
        return self._token

    def cancel(self) -> None:
        self._token += 1
        self._atoken += 1
        self.thinking = False

    def _do_move(self, engine, token: int, board: chess.Board, level: int, think_ms: int) -> None:
        if token != self._token:
            return
        lvl = LEVELS[level]
        move = None
        if engine is not None:
            if "Skill Level" in engine.options:
                engine.configure({"Skill Level": lvl["skill"]})
            limit = chess.engine.Limit(time=max(0.05, think_ms / 1000), depth=lvl["depth"])
            move = engine.play(board, limit).move
        else:
            move = basic_engine.choose(board, level, think_ms / 1000)
        if move is None or move not in board.legal_moves:
            legal = list(board.legal_moves)
            move = legal[0] if legal else None
        if move is not None:
            self._out.put(("move", token, move))

    # ---- analysis ----
    def request_analysis(self, uci_moves: list[str], ms_per_move: int = 150) -> int:
        self._atoken += 1
        self.progress = (0, len(uci_moves) + 1)
        self._q.put(("analyse", self._atoken, uci_moves, ms_per_move))
        return self._atoken

    def _do_analyse(self, engine, token: int, uci_moves: list[str], ms: int) -> None:
        if engine is None:
            self._out.put(("analysis_error", token, "Analysis needs Stockfish. " + INSTALL_HELP))
            return
        board = chess.Board()
        evals: list[float] = []
        bests: list[str | None] = []
        n = len(uci_moves)
        for i in range(n + 1):
            if token != self._atoken:
                return
            info = engine.analyse(board, chess.engine.Limit(time=ms / 1000))
            sc = info["score"].white().score(mate_score=10000)
            evals.append(float(sc if sc is not None else 0))
            pv = info.get("pv")
            bests.append(pv[0].uci() if pv else None)
            self.progress = (i + 1, n + 1)
            if i < n:
                board.push_uci(uci_moves[i])
        self._out.put(("analysis", token, evals, bests))

    def poll(self):
        try:
            msg = self._out.get_nowait()
        except queue.Empty:
            return None
        if msg[0] == "move" and msg[1] == self._token:
            self.thinking = False
        return msg
