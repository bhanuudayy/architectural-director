from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from archfilm.packaging import package
import json

if __name__ == "__main__":
    print(json.dumps(package(Path(__file__).resolve().parents[1]), indent=2))
