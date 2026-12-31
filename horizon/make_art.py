#!/usr/bin/env python3
"""Draws Horizon's pictures into res/drawable-nodpi. The drawing started as design H6, and "Four corners" set where things go.

The design mixes its colours by the hour. This format can't change a colour while it runs, but
fading one picture over another gives the same result, so there is a sky and a valley for each of
four moments, and make_face.py fades between them. The sun goes between the sky and the valley.
"""
import math
import pathlib
import sys

here = pathlib.Path(__file__).parent
sys.path.insert(0, str(here.parent / "shared"))
from render_art import icons, render  # noqa: E402

# Sky top, sky, glow at the horizon, far mountains, near mountains, hills, forest
MOMENTS = {
    "night": ["#070a22", "#162550", "#61518e", "#263360", "#131e43", "#080b20", "#03040d"],
    "dawn": ["#332e65", "#db707c", "#ffd597", "#a65e77", "#643b66", "#2b2047", "#0b0c22"],
    "day": ["#0b366c", "#3887ba", "#ffcf95", "#71859a", "#395979", "#142d50", "#030a1c"],
    "dusk": ["#211342", "#d24664", "#ffb35b", "#af4d60", "#51264f", "#241c40", "#080819"],
}
VALLEY_TOP = 150       # the valley's pictures start here, to save memory
NAVY = "#0a1525"


def mix(a, b, k):
    return "#" + "".join(f"{round(int(a[i:i+2], 16) * (1 - k) + int(b[i:i+2], 16) * k):02x}" for i in (1, 3, 5))


def svg(w, h, view, body):
    return w, h, f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{view}">{body}</svg>'


def path(d, fill, more=""):
    return f'<path d="{d}" fill="{fill}" {more}/>'


def circle(r, fill, x=0, y=0, more=""):
    return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{fill}" {more}/>'


def box(x, y, w, h, r, fill, more=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" {more}/>'


def gradient(i, stops):
    return f'<linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1">' + "".join(
        f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops) + "</linearGradient>"


def randoms(seed=9247):
    while True:
        seed = seed * 16807 % 2147483647
        yield seed / 2147483647


def sky(c, i):
    return svg(480, 480, "-240 -240 480 480", gradient(i, [(0, c[0]), (.28, c[1]), (.51, c[2]), (1, c[4])])
               + box(-240, -240, 480, 480, 0, f"url(#{i})"))


def stars():
    r = randoms()
    dots = [(next(r), next(r), next(r)) for _ in range(66)]
    return svg(480, 480, "-240 -240 480 480", "".join(
        circle(.55 + a * 1.15, "#fff9db", b * 420 - 210, -d * 193 - 32) for a, b, d in dots))


def valley(c, i):
    def edge(u):
        return 54 - abs(u) * .29 + math.sin(u * .032) * 4 + math.sin(u * .07) * 2
    tree = "M0 -1L.14 -.6L.06 -.62L.22 -.37L.1 -.39L.29 -.11L.04 -.13V0H-.04V-.13L-.29 -.11L-.1 -.39L-.22 -.37L-.06 -.62L-.14 -.6Z"
    out = (path("M-247 -45L-191 -68L-153 -46L-130 -60L-86 -27L-67 -37L-17 -16L19 -33L43 -26L97 -80L110 -72L121 -82L171 -45L188 -56L251 -14V245H-247Z", c[3])
           + path("M58 -41L97 -80L110 -72L121 -82L165 -50L134 -62L127 -60L122 -70L105 -55L98 -63L89 -52L82 -55Z", mix(c[2], c[3], .45))
           + path("M-245 -27L-213 -19L-184 -35L-159 -23L-115 -53L-98 -33L-83 -39L-25 3L8 12L45 -15L69 -7L88 -23L121 -1L158 -33L178 -29L243 -65V249H-245Z", c[4])
           + path("M-150 -30L-115 -53L-98 -33L-83 -39L-57 -20L-86 -31L-101 -15L-116 -40Z", c[3])
           + path("M-250 -24Q-206 -16 -160 7L-119 16L-97 10L-58 30L-11 38L17 33L87 9L117 15L143 5L164 2L202 -27L252 -35V247H-250Z", c[5]))
    r = randoms()
    for k in range(92):
        u = k * 5.4 - 246
        size = next(r) * 20 + abs(u) * .16
        out += f'<g transform="translate({u:.2f} {edge(u) + 3:.2f}) scale({size * .74:.3f} {size:.3f})">{path(tree, c[6])}</g>'
    ground = "M-246 249" + "".join(f"L{k * 6 - 246} {edge(k * 6 - 246):.2f}" for k in range(83)) + "V249Z"
    out += path(ground, f"url(#{i})")
    h = 480 - VALLEY_TOP
    return svg(480, h, f"-240 {VALLEY_TOP - 240} 480 {h}", gradient(i, [(0, c[6]), (.46, c[6]), (1, "#03040a")]) + out)


def aura(i, r):
    stops = "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in
                    ((0, "#fff4bb", .65), (.5, "#ffeec9", .24), (1, "#fff5c0", 0)))
    return svg(2 * r, 2 * r, f"{-r} {-r} {2 * r} {2 * r}", f'<radialGradient id="{i}">{stops}</radialGradient>' + circle(r, f"url(#{i})"))


def ticks(awake):
    out = ""
    for i in range(60):
        if i % 5 == 0:
            w, length = (4, 16) if i % 15 else (6, 22)
            part = box(-w / 2, -232, w, length, 2, "#fffcf1" if awake else "#aab0ba")
        elif awake:
            part = box(-.85, -231, 1.7, 6, 1, "#ffffff", 'opacity=".667"')
        else:
            continue
        out += f'<g transform="rotate({i * 6})">{part}</g>'
    return svg(480, 480, "-240 -240 480 480", out)


def hand(length, w, fill):
    """A picture 24 wide, from 2 above the tip to 18 below the pivot."""
    return svg(48, 2 * (length + 20), f"-12 {-length - 2} 24 {length + 20}",
               box(-w / 2, -length, w, length + 16, w / 2, fill, f'stroke="{NAVY}" stroke-width="2.8"'))


def cap(fill, middle):
    return svg(56, 56, "-14 -14 28 28", circle(12, "#12182a", more=f'stroke="{fill}" stroke-width="2.5"') + circle(5, middle))


def shadow(icon):
    """A soft dark shape to put behind an icon that sits on the sky, or it would fade into a bright sunrise."""
    w, h, drawing = icon
    parts = '<feMorphology operator="dilate" radius="1.5"/><feGaussianBlur stdDeviation="3" result="b"/><feFlood flood-color="#071428"/><feComposite in2="b" operator="in"/>'
    return svg(w + 32, h + 32, f"0 0 {w + 32} {h + 32}", f'<filter id="sh{len(drawing)}" x="-40%" y="-40%" width="180%" height="180%">{parts}</filter>'
               f'<g filter="url(#sh{len(drawing)})"><g transform="translate(16 16)">{drawing}</g></g>')


# --- The date window: a pale wheel behind a metal frame, as on a mechanical watch.
DATE_W, DATE_H = 46, 74


def date_window():
    """The frame and the wheel in it. The wheel is lit in the middle and darker where it curves away at the top and bottom."""
    w, h = DATE_W, DATE_H
    frame = gradient("df", [(0, "#87766a"), (.22, "#caa687"), (.48, "#8a6d55"), (.93, "#d4b497"), (1, "#ffe9d0")])
    wheel = gradient("dw", [(0, "#8b8175"), (.07, "#d9c9b3"), (.22, "#fff4dc"), (.75, "#ffefd6"), (.93, "#d9c7ad"), (1, "#a08f79")])
    lines = "".join(box(2.45, y, w - 4.9, .8, 0, "#483125", 'opacity=".35"') for y in (h / 2 - 13.8, h / 2 + 13))
    return svg(2 * w, 2 * h, f"0 0 {w} {h}", frame + wheel + box(0, 0, w, h, 4.6, "url(#df)") + box(1.35, 1.35, w - 2.7, h - 2.7, 3.4, "#060914")
               + box(2.45, 2.45, w - 4.9, h - 4.9, 2.4, "url(#dw)") + lines)


# --- The weather beside the sun or moon, in white. make_face.py tints it.
CLOUD = "M-22 12A11 11 0 0 1 -23 -10A15 15 0 0 1 5 -13A11 11 0 0 1 23 -8A10.500 10.500 0 0 1 22 12Z"
BOLT = "M4 -4L-9 14H-1L-4 29L11 9H3L8 -4Z"
CLOUD_W, CLOUD_H = 88, 72   # the box round a cloud, which sits at its centre


def cloud(i, under="", behind=0):
    """behind: 1 for a second cloud showing on the right, -1 for the left."""
    out = f'<path d="{CLOUD}" fill="#fff"/>' + under
    if behind:
        x = 'x="-44" y="-36" width="88" height="72"'
        out = (f'<mask id="{i}" maskUnits="userSpaceOnUse" {x}><rect {x} fill="#fff"/><path d="{CLOUD}" stroke="#000" stroke-width="5"/></mask>'
               f'<g mask="url(#{i})" opacity=".62"><path d="{CLOUD}" fill="#fff" transform="translate({17 * behind} -11) scale(.72)"/></g>') + out
    return svg(2 * CLOUD_W, 2 * CLOUD_H, f"{-CLOUD_W / 2} {-CLOUD_H / 2} {CLOUD_W} {CLOUD_H}", out)


def drops(*xs):
    return "".join(f'<path d="M{x} 18l-4 11" stroke="#fff" stroke-width="4" stroke-linecap="round"/>' for x in xs)


def flakes(*xys):
    return "".join(circle(2.9, "#fff", x, y) for x, y in xys)


def strokes(*ds):
    return f'<g fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round">{"".join(f"""<path d="{d}"/>""" for d in ds)}</g>'


def weather():
    gap = 'x="-44" y="-36" width="88" height="72"'
    thunder = (f'<mask id="bolt" maskUnits="userSpaceOnUse" {gap}><rect {gap} fill="#fff"/><path d="{BOLT}" stroke="#000" stroke-width="5"/></mask>'
               f'<path d="{CLOUD}" fill="#fff" opacity=".72" mask="url(#bolt)"/><path d="{BOLT}" fill="#fff"/>')
    box_ = f"{-CLOUD_W / 2} {-CLOUD_H / 2} {CLOUD_W} {CLOUD_H}"
    return {
        "partly": cloud("wp"),
        "cloudy": cloud("wc", behind=1),
        "cloudy_left": cloud("wd", behind=-1),
        "rain": cloud("wr", drops(-14, 0, 14)),
        "snow": cloud("ws", flakes((-14, 20), (0, 27), (14, 20))),
        "sleet": cloud("wl", drops(-13, 15) + flakes((0, 24))),
        "thunder": svg(2 * CLOUD_W, 2 * CLOUD_H, box_, thunder),
        "fog": cloud("wf", strokes("M-24 20H24", "M-15 28H15")),
        "wind": svg(2 * CLOUD_W, 2 * CLOUD_H, box_, strokes("M-30 -4H8A7.500 7.500 0 1 0 1 -14", "M-30 6H20A7.500 7.500 0 1 1 13 16", "M-22 16H-2")),
    }


if __name__ == "__main__":
    white = "#fffcf1"
    art = {f"sky_{n}": sky(c, f"s{n}") for n, c in MOMENTS.items()}
    art.update({f"valley_{n}": valley(c, f"v{n}") for n, c in MOMENTS.items()})
    art.update(stars=stars(), sun_glow=aura("sg", 106), moon_glow=aura("mg", 60), ticks=ticks(True), ticks_always_on=ticks(False),
               moon=svg(100, 100, "-25 -25 50 50", path("M11 -18A22 22 0 1 0 22 6A20 20 0 0 1 11 -18Z", "#fff8e2")),
               cap=cap(white, "#ff9873"), cap_always_on=cap("#aab0ba", "#aab0ba"))
    for name, length, w in (("hour", 102, 17), ("minute", 146, 12)):
        art[name], art[name + "_always_on"] = hand(length, w, white), hand(length, w, "#aab0ba")
    art.update({"cloud_" + n: a for n, a in weather().items()})
    ours = {n: a for n, a in icons().items() if "_sky_" not in n}   # the sky itself shows the weather
    art.update(ours, shadow_heart=shadow(ours["ic_heart"]), shadow_battery=shadow(ours["ic_battery"]), date_window=date_window())
    render(art, here / "res/drawable-nodpi")
    print(len(art), "pictures")
