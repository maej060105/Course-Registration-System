"""
run.py - Single entry point for the whole project.

    python run.py

Starts the vanilla Python backend, which also serves the frontend,
on the host/port defined in `.env`.
"""

import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONTROLLER_DIR = os.path.join(BASE_DIR, "controller")
if CONTROLLER_DIR not in sys.path:
    sys.path.insert(0, CONTROLLER_DIR)

from app import main  # noqa: E402

if __name__ == "__main__":
    main()
