import sys
from pathlib import Path


def run():
    root = Path(__file__).resolve().parent
    sys.path.insert(0, str(root / "src"))
    from code_memory.main import main

    return main()


if __name__ == "__main__":
    raise SystemExit(run())
