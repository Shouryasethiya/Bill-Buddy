import os
from pathlib import Path

# Base Paths
BASE_DIR = Path(__file__).resolve().parent.parent
FIRMS_DIR = BASE_DIR / "Firms"

# Ensure Firms directory exists
FIRMS_DIR.mkdir(parents=True, exist_ok=True)
