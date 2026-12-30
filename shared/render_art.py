"""Turns drawings into PNG images for a watch face.

render() draws every image on one page, takes a single Chrome screenshot, and cuts it up.
One browser start for the whole set is much faster than one per image.
"""
import pathlib
import re
import subprocess
import tempfile

from PIL import Image

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
ICONS = pathlib.Path(__file__).parent / "icons"


def icons(size=64):
    """Every shared icon, as name -> (width, height, svg). The image is 26/24 of the icon's size."""
    art = {}
    for f in sorted(ICONS.glob("*.svg")):
        # Ids must differ between drawings that share a page.
        svg = re.sub(r'(id="|url\(#)', rf"\g<1>{f.stem}_", f.read_text())
        # One unit of margin all round, because some shapes reach past their 24-unit box.
        svg = svg.replace('viewBox="0 0 24 24"', f'viewBox="-1 -1 26 26" width="{size}" height="{size}"', 1)
        art["ic_" + f.stem] = (size, size, svg)
    return art


def render(art, out, page_width=1500, head=""):
    out = pathlib.Path(out)
    x = y = row = 0
    places, body = {}, []
    for name, (w, h, svg) in art.items():
        if x + w > page_width:
            x, y, row = 0, y + row, 0
        places[name] = (x, y, x + w, y + h)
        body.append(f'<div style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;overflow:hidden">{svg}</div>')
        x, row = x + w, max(row, h)
    with tempfile.TemporaryDirectory() as tmp:
        page, shot = pathlib.Path(tmp, "art.html"), pathlib.Path(tmp, "art.png")
        page.write_text(f"<!doctype html><meta charset=utf-8>{head}<body style='margin:0'>{''.join(body)}")
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--default-background-color=00000000",
                        "--allow-file-access-from-files", f"--user-data-dir={tmp}/profile", "--virtual-time-budget=3000",
                        f"--window-size={page_width},{y + row}", f"--screenshot={shot}", page.as_uri()],
                       check=True, capture_output=True, timeout=60)
        sheet = Image.open(shot).convert("RGBA")
    out.mkdir(parents=True, exist_ok=True)
    for name, box in places.items():
        image = sheet.crop(box)
        if image.getextrema()[3][0] == 255:
            image = image.convert("RGB")  # no transparency, so don't store any
        image.save(out / f"{name}.png", optimize=True)
