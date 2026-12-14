"""Generated archive entry point; source engine remains src/archfilm in the repository."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
from archfilm.cli import main

if __name__ == "__main__":
    sys.exit(main())
