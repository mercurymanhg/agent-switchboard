#!/usr/bin/env python3
"""Hook entry script. Usage: switchboard_hook.py <EventName> [--host <host>]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from switchboard.dispatch import main  # noqa: E402

sys.exit(main())
