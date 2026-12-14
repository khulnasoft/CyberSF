#!/usr/bin/env python3
"""Backward-compatible shim.

Delegates to :mod:`cybersf.readme`. Prefer ``python -m cybersf.readme``.
"""

import sys

from cybersf.readme import main

if __name__ == "__main__":
    sys.exit(main())
