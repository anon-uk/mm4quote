"""Compatibility entry point for the current continuous Plains Mesen audit.

The old missing drill_route.json / bank52 script targeted a retired stage.
Legacy positional screenshot paths still work. See verify_plains_route.py --help.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_plains_route import main

if __name__ == '__main__':
    if len(sys.argv) == 2 and not sys.argv[1].startswith('-'):
        sys.argv[1:] = ['--out', sys.argv[1]]
    raise SystemExit(main())
