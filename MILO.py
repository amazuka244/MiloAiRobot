"""MILO launcher - the entry point packaged into MILO.exe.
Starts the local server and opens the interface in the browser."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))

from server import main  # noqa: E402

if __name__ == "__main__":
    main()
