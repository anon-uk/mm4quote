"""Compatibility entry point for the integrated Grasstown stage checks."""
import runpy
from pathlib import Path
runpy.run_path(str(Path(__file__).with_name("verify_grasstown.py")),run_name="__main__")
