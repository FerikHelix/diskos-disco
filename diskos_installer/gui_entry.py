# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 diskOS contributors
"""Windowed Windows entry: establish streams before the installer package loads."""
import os
import sys


def main():
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    from diskos_installer import __main__
    return __main__.main()


if __name__ == "__main__":
    sys.exit(main())
