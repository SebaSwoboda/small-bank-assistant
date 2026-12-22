"""
Provide the command-line entry point.

Parses the interface mode and launches the terminal or Chainlit application.
"""

import argparse
import subprocess
import sys
from pathlib import Path

from small_bank_assistant.cli import run_terminal

# type python -m small_bank_assistant web in the terminal to run the web interface
# type python -m small_bank_assistant terminal in the terminal to run the terminal interface
# type python -m small_bank_assistant in the terminal to run the terminal interface

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run Small Bank Assistant in the terminal or browser."
    )
    parser.add_argument(
        "mode",
        nargs="?",
        choices=("terminal", "web"),
        default="terminal",
        help="Interface to run (default: terminal).",
    )
    args = parser.parse_args()

    if args.mode == "terminal":
        run_terminal()
        return 0

    project_root = Path(__file__).resolve().parent.parent
    app_path = Path(__file__).resolve().with_name("chainlit_app.py")

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "chainlit",
            "run",
            str(app_path),
        ],
        cwd=project_root,
    )
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())