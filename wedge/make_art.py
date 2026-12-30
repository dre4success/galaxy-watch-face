#!/usr/bin/env python3
"""Draws the only pictures Wedge needs, the shared icons, into res/drawable-nodpi."""
import pathlib
import sys

here = pathlib.Path(__file__).parent
sys.path.insert(0, str(here.parent / "shared"))
from render_art import icons, render  # noqa: E402

if __name__ == "__main__":
    render(icons(), here / "res/drawable-nodpi")
