#!/usr/bin/env python3
"""Backward-compatible shim.

Delegates to :mod:`cybersf.generate`. Prefer ``python -m cybersf.generate`` or
``cybersf --generate``.
"""

import sys

from cybersf.generate import main

if __name__ == "__main__":
    sys.exit(main())
