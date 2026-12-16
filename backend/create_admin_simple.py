#!/usr/bin/env python
"""Kept for old instructions: runs scripts/create_admin.py."""
import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).parent / "scripts" / "create_admin.py"), run_name="__main__")
