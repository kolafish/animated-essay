"""Locate the series-wide face controls when running an episode script directly."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from assets.portraits import face_rig
from assets.portraits.face_rig import winterlight

__all__ = ["face_rig", "winterlight"]
