"""Run the current controller-driven Plains audit and record its route inputs.

Replaces the obsolete map driver. Logs and JSON inputs are written under build.
See verify_plains_route.py --help for survival and full-clear modes.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_plains_route import main

if __name__ == '__main__':
    raise SystemExit(main())
