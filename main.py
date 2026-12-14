"""Matrix Chess - run this file (PyCharm: right-click > Run 'main')."""
from __future__ import annotations
import sys

if sys.version_info < (3, 10):
    sys.exit("Matrix Chess needs Python 3.10 or newer (3.12+ recommended).")
try:
    import pygame  # noqa: F401
    import chess  # noqa: F401
except ImportError as exc:
    sys.exit(f"Missing dependency '{exc.name}'. Activate your virtual environment and run:\n"
             f"    pip install -r requirements.txt")

from app import App


def main() -> None:
    App().run()


if __name__ == "__main__":
    main()
