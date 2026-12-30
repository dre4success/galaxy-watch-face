#!/usr/bin/env python3
"""Draws Duet's pictures (background, dial and hands) into res/drawable-nodpi.

The drawing is the approved design D6. Everything that never moves is one picture per
colour set, because one full-screen image costs the watch less than hundreds of shapes.
"""
import math
import pathlib
import sys

here = pathlib.Path(__file__).parent
sys.path.insert(0, str(here.parent / "shared"))
from render_art import icons, render  # noqa: E402

DIAL = 0.917  # the dial's size on D6; the always-on dial is full size
RAY_R = 149 * DIAL


def mix(a, b, k):
    return "#" + "".join(f"{round(int(a[i:i+2], 16) * (1 - k) + int(b[i:i+2], 16) * k):02x}" for i in (1, 3, 5))


def ring(r, fill, stroke="none", w=1, x=0, y=0):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{w}"/>'


def path(d, fill, stroke="none", w=1):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}"/>'


def box(x, y, w, h, r, fill):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>'


def turn(a, part):
    return f'<g transform="rotate({a})">{part}</g>'


def linear(i, colours, x2, y2):
    n = len(colours) - 1
    stops = "".join(f'<stop offset="{k / n}" stop-color="{c}"/>' for k, c in enumerate(colours))
    return f'<linearGradient id="{i}" x1="0" y1="0" x2="{x2}" y2="{y2}">{stops}</linearGradient>'


def radial(i, colours, cx, cy, r):
    n = len(colours) - 1
    stops = "".join(f'<stop offset="{k / n}" stop-color="{c}"/>' for k, c in enumerate(colours))
    return f'<radialGradient id="{i}" cx="{cx}" cy="{cy}" r="{r}">{stops}</radialGradient>'


GREEN = "#105247"
METAL = ["#83592e", "#ffe3a2", "#a17743", "#fff1ca", "#c39554", "#795531"]
LOOKS = {
    "day": dict(gold="#e4bf8a", accent="#eaca92", ink="#162526", rays="#c6ffe710",
                case=lambda i: radial(i, [mix(GREEN, "#ffffd5", .18), GREEN, mix(GREEN, "#000607", .72)], .32, .23, .81),
                dial=lambda i: linear(i, ["#d9c8a1", "#fff7df", "#efddbd", "#fff2cf", "#d2bf98"], .4, 1),
                bevel=lambda i: linear(i, METAL, .75, 1), inner="#9a7b46"),
    "night": dict(gold="#b18a5a", accent="#c59765", ink="#f0c886", rays="#c6ffe705",
                  case=lambda i: radial(i, ["#0a221f", "#011211", "#000404"], .4, .22, .8),
                  dial=lambda i: radial(i, ["#112e2e", "#071a19", "#030e0e"], .33, .26, .83),
                  bevel=lambda i: linear(i, ["#533e28", "#d6ab6f", "#916237", "#3d2a19"], 1, 1), inner="#806949"),
}


def svg(w, h, view, body):
    return (w, h, f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{view}">{body}</svg>')


def markers(ink, gold):
    out = "".join(turn(i * 6, box(-(w := 1.6 if i % 5 else 3) / 2, -132, w, 6 if i % 5 else 11, .5, ink)) for i in range(60))
    for i in range(12):
        if i % 3 == 0:
            a = math.radians(i * 30)
            out += (f'<text x="{106 * math.sin(a):.2f}" y="{10 - 106 * math.cos(a):.2f}" text-anchor="middle" fill="{ink}" '
                    f'font-family="Gelasio" font-size="32" font-weight="550" letter-spacing="-1">{i or 12}</text>')
        else:
            out += turn(i * 30, path("M-4 -118H4L2 -94L0 -89L-2 -94Z", ink) + path("M0 -116L3 -116L1 -96Z", gold))
    return out


def ray_shapes():
    """Each ray of the gauges as (y, inner end, outer end), measured from the screen's centre."""
    for i in range(6):
        y = -39 + 8 * i
        yield y, math.sqrt(RAY_R ** 2 - (y + 65) ** 2) + 3, 198 + min(i, 5 - i) * 6


def face(look, i):
    c, bevel = LOOKS[look], f"url(#{i}bevel)"
    defs = f'<defs>{c["case"](i + "case")}{c["dial"](i + "dial")}{c["bevel"](i + "bevel")}</defs>'
    out = ring(240, f"url(#{i}case)")
    out += "".join(turn(k * 2, path("M-1.2 -234L0 -95L1.2 -234Z", c["rays"])) for k in range(180))
    out += ring(231, "none", bevel, 2) + ring(226, "none", "#dfc18970", 1.25)
    # The unlit gauges. make_face.py draws the lit part on top.
    out += '<g opacity=".28">' + "".join(
        box(x, y - 1.55, x1 - x0, 3.1, 1.55, c["accent"]) for y, x0, x1 in ray_shapes() for x in (x0, -x1)) + "</g>"
    dial = ring(149, "#041714", bevel, 2.5) + ring(143, f"url(#{i}dial)", bevel, 4.5) + ring(97, "none", c["inner"], .9)
    dial += "".join(ring(round(16 + k * 2.1, 2), "none", "#8e6d4126", .75) for k in range(38)) + ring(134, "none", "#97754a", 1.25)
    out += f'<g transform="translate(0 -65) scale({DIAL})">{dial}{markers(c["ink"], c["gold"])}</g>'
    return svg(480, 480, "-240 -240 480 480", defs + out + path("M-59 211H59", "none", c["gold"], 1.2))


def always_on():
    dial = ring(149, "#000", "#a49070", 2.5) + ring(143, "#000", "#000", 4.5) + markers("#95948a", "#a49070")
    return svg(480, 480, "-240 -240 480 480", ring(240, "#000") + f'<g transform="translate(0 -65)">{dial}</g>')


def hand(length, fill, edge, half, i, scale):
    """A sword hand in a 28-wide picture, from 2 above the tip to 26 below the pivot."""
    h = length + 28
    defs = f'<defs>{linear(i, ["#062633", "#244456", "#030c15"], 1, 0)}</defs>'
    body = (path(f"M0 -{length}L10 -33L4 12L0 21L-4 12L-10 -33Z", fill or f"url(#{i})", edge, 1.1)
            + path(f"M0 -{length}L0 19L-9 -33Z", half))
    return svg(round(28 * scale * 2), round(h * scale * 2), f"-14 -{length + 2} 28 {h}", defs + body)


def second(colour):
    body = box(-1, -127, 2, 162, 1, colour) + ring(5, "none", colour, 2, 0, 29)
    return svg(round(16 * DIAL * 2), round(168 * DIAL * 2), "-8 -130 16 168", body)


def cap(i):
    return svg(40, 40, "-10 -10 20 20", f"<defs>{linear(i, METAL, .75, 1)}</defs>" + ring(8.6, f"url(#{i})", "#4a3625", 1.5) + ring(3.4, "#162232"))


if __name__ == "__main__":
    font = (here.parent / "shared/fonts/Gelasio.ttf").resolve().as_uri()
    head = f"<style>@font-face{{font-family:Gelasio;font-weight:400 700;src:url({font})}}</style>"
    art = {"face_day": face("day", "d"), "face_night": face("night", "n"), "face_always_on": always_on(), "cap": cap("c")}
    for name, length in (("hour", 81), ("minute", 122)):
        art[f"{name}_day"] = hand(length, None, "#1c2627", "#476473", f"{name}d", DIAL)
        art[f"{name}_night"] = hand(length, "#f0c886", "#050705", "#c99151", f"{name}n", DIAL)
        art[f"{name}_always_on"] = hand(length, "#95948a", "#050705", "#6a6b67", f"{name}a", 1)
    art["second_day"], art["second_night"] = second("#a3542d"), second("#fb794e")
    art.update(icons())
    render(art, here / "res/drawable-nodpi", head=head)
    print(len(art), "pictures")
