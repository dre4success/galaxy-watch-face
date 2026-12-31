"""Pieces of Watch Face Format XML that more than one face uses.

All faces are 480x480, the first Galaxy Watch Ultra's own resolution, so one unit is one pixel there.
"""
import pathlib
import sys

from fontTools.ttLib import TTFont

SIZE = 480
FULL = f'x="0" y="0" width="{SIZE}" height="{SIZE}"'
FONTS = pathlib.Path(__file__).parent / "fonts"

STEPS = 'numberFormat("#,##0", [STEP_COUNT])'
HAS_HEART = "round([HEART_RATE]) > 0"
HAS_WEATHER = "[WEATHER.IS_AVAILABLE]"
CHARGING = "[BATTERY_CHARGING_STATUS]"
# The last update failed, but the watch still has the reading before it.
OLD_WEATHER = "[WEATHER.IS_AVAILABLE] && [WEATHER.IS_ERROR]"
NO_READING = "\u2013"
EDGE_WIDTH = 2.5


def known(*codes, also=""):
    return f"[WEATHER.IS_AVAILABLE] && ({' || '.join(f'([WEATHER.CONDITION] == {c})' for c in codes)}){also}"


# The 16 weather conditions, grouped by the icon that shows them. Only one can be true at a time: see choose().
DAY, NIGHT = " && [WEATHER.IS_DAY]", " && ![WEATHER.IS_DAY]"
SKY = [
    ("none", "![WEATHER.IS_AVAILABLE] || ([WEATHER.CONDITION] == 0)"),
    ("clear", known(1, 8, also=DAY)), ("clear_night", known(1, 8, also=NIGHT)),
    ("partly", known(14, also=DAY)), ("partly_night", known(14, also=NIGHT)),
    ("fog", known(3, 13)), ("rain", known(4, 6, 12)), ("snow", known(5, 7, 11)),
    ("thunder", known(9)), ("sleet", known(10)), ("wind", known(15)),
    ("cloudy", None),
]


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")


def geo(x, y, w, h):
    """Position and size. The format only takes whole numbers here, so round the edges."""
    x0, y0 = round(x), round(y)
    return f'x="{x0}" y="{y0}" width="{round(x + w) - x0}" height="{round(y + h) - y0}"'


def transform(target, value):
    return f'<Transform target="{target}" value="{esc(value)}"/>'


def group(name, body, geometry=FULL, **attrs):
    extra = "".join(f' {k}="{v}"' for k, v in attrs.items())
    return f'<Group name="{name}" {geometry}{extra}>{body}</Group>'


def choose(cases):
    """cases: [(name, expression or None, xml)]. The one with None is used when nothing else matches.

    No two expressions may be true together. Samsung's software doesn't look again at one that was already true, so when an
    earlier one ends it goes to the None case. The emulator gets this right, so tools/check-overlap.py looks for it.
    """
    named = [c for c in cases if c[1]]
    default = "".join(f"<Default>{c[2]}</Default>" for c in cases if not c[1])
    names = "".join(f'<Expression name="{n}"><![CDATA[{e}]]></Expression>' for n, e, _ in named)
    return (f"<Condition><Expressions>{names}</Expressions>"
            + "".join(f'<Compare expression="{n}">{x}</Compare>' for n, _, x in named) + default + "</Condition>")


def image(resource, x, y, w, h, tint=None, body=""):
    colour = f' tintColor="{tint}"' if tint else ""
    return f'<PartImage {geo(x, y, w, h)}{colour}><Image resource="{resource}"/>{body}</PartImage>'


def icon(name, cx, cy, size, tint):
    s = size * 26 / 24  # the pictures have a margin; see render_art.icons
    return image("ic_" + name, cx - s / 2, cy - s / 2, s, s, tint)


def battery_icon(cx, cy, size, tint):
    """The pale battery with a solid one over it, cut off at the charge level."""
    u, s = size / 24, size * 26 / 24
    x, y = cx - s / 2, cy - s / 2
    # Measured on the icon: empty is y=22.8, and a full charge reaches the cap.
    level = "[BATTERY_PERCENT] / 100"
    top = f"{u:.4f} * ([BATTERY_PERCENT] > 99 ? 1 : 23.8 - 18.6 * {level})"
    solid = (f'<PartImage {geo(0, 0, s, s)} tintColor="{tint}"><Image resource="ic_battery"/></PartImage>'
             f'<PartDraw {geo(0, 0, s, s)} renderMode="MASK">'
             f'<Rectangle x="0" y="0" width="{s:.2f}" height="{s:.2f}">{transform("y", top)}<Fill color="#FFFFFF"/></Rectangle></PartDraw>')
    return icon("battery_empty", cx, cy, size, tint) + group(
        "charge", solid, geo(x, y, s, s))


def sky_icon(cx, cy, size, tint, arrow_y=1):
    """The weather, with a small refresh arrow on its left when the reading is an old one.

    arrow_y is how far the arrow's middle sits below the icon's middle.
    """
    old = icon("stale", cx - size * .5 - 8, cy + arrow_y, 15, tint)
    return choose([(n, e, icon("sky_" + n, cx, cy, size, tint)) for n, e in SKY]) + choose([("old", OLD_WEATHER, old)])


_metrics = {}


def rise(font, size):
    """How far the middle of a line of text sits above its baseline. The format positions text by that middle."""
    if font not in _metrics:
        f = TTFont(FONTS / f"{font}.ttf")
        _metrics[font] = (f["hhea"].ascent + f["hhea"].descent) / 2 / f["head"].unitsPerEm
    return _metrics[font] * size


def text(content, cx, baseline, size, font, colour, spacing=0, width=240, extra="", edge=""):
    """One centred line. The format centres text in a box, so work out the box from the baseline.

    edge: the colour of a thin outline, for text on a busy or bright picture.
    """
    assert size == int(size), size   # the watch draws other sizes as giant letters, though Google's checker accepts them
    h = round(size * 1.6)
    top = baseline - rise(font, size) - h / 2
    gap = f' letterSpacing="{spacing}"' if spacing else ""
    content = f'<Outline color="{edge}" width="{EDGE_WIDTH}">{content}</Outline>' if edge else content
    return (f'<PartText {geo(cx - width / 2, top, width, h)} pivotX="0.5" pivotY="0.5">{extra}'
            f'<Text align="CENTER"><Font family="{font}" size="{size}" color="{colour}"{gap}>{content}</Font></Text></PartText>')


def template(fmt, *expressions):
    return f"<Template>{fmt}" + "".join(f'<Parameter expression="{esc(e)}"/>' for e in expressions) + "</Template>"


# What a tap on each reading opens, on a first Galaxy Watch Ultra with Wear OS 6. The health links are
# better than naming Samsung Health's screens, which an update could rename. There is no link for the
# weather, and the format's own battery shortcut opens the main Settings page there, so those two are named.
# Write names in full: the watch doesn't expand "package/.Screen", and the tap would do nothing.
OPENS = {
    "steps": "health://steps",
    "heart": "HEALTH_HEART_RATE",
    "weather": "com.samsung.android.watch.weather/com.samsung.android.watch.weather.WeatherActivity",
    "battery": "com.samsung.android.batterysavingsettings/com.samsung.android.batterysavingsettings.battery.view.BatteryMainActivity",
    "date": "CALENDAR",
    "time": "ALARM",
}
assert not any("/." in target for target in OPENS.values())


def tap(reading, x, y, w, h):
    """An invisible area that opens the reading's app. Make it bigger than the icon, so a finger can hit it.

    The watch flashes a pale disc wherever a tap opens something, and the format can't turn that off.
    For a square, though, the disc is as wide as the square times its horizontal scale, which is
    cos(90 degrees) = 0 once the square is turned on its side. So the area is a row of turned squares.
    If a later version of the watch's software sizes the disc differently, the disc comes back; taps still work.
    """
    side = min(w, h)
    count = -(-max(w, h) // side)
    step = [round(i * (max(w, h) - side) / max(count - 1, 1)) for i in range(count)]
    return "".join(f'<PartDraw {geo(x + (d if w > h else 0), y + (d if h > w else 0), side, side)} pivotX="0.5" pivotY="0.5" angle="90">'
                   f'<Launch target="{OPENS[reading]}"/><Rectangle x="0" y="0" width="{side}" height="{side}">'
                   '<Fill color="#00000000"/></Rectangle></PartDraw>' for d in step)


def ambient(value):
    return f'<Variant mode="AMBIENT" target="alpha" value="{value}"/>'


# Fixed values for pictures and tests: make_face.py --sample
# Don't use a "? :" choice as a sample temperature. It would land inside the condition of another one,
# which stops the face loading on Wear OS 5 even though Google's checker accepts it.
SAMPLE = {
    "[STEP_COUNT]": "8412", "[STEP_PERCENT]": "84", "[BATTERY_PERCENT]": "78", "[BATTERY_CHARGING_STATUS]": "(1 == 0)", "[HEART_RATE]": "72",
    "[WEATHER.IS_AVAILABLE]": "(1 == 1)", "[WEATHER.IS_ERROR]": "(1 == 0)", "[WEATHER.IS_DAY]": "(1 == 1)", "[WEATHER.CONDITION]": "14", "[WEATHER.TEMPERATURE]": "14",
}


def write(folder, scene, metadata):
    """Writes watchface.xml. With --sample, live readings are replaced by fixed ones and it goes to the shared build folder instead."""
    xml = ('<?xml version="1.0" encoding="utf-8"?>\n<!-- Written by make_face.py. Change that file, not this one. -->\n'
           f'<WatchFace width="{SIZE}" height="{SIZE}" clipShape="CIRCLE">{metadata}<Scene backgroundColor="#FF000000">{scene}</Scene></WatchFace>\n')
    out = pathlib.Path(folder) / "res/raw/watchface.xml"
    if "--sample" in sys.argv:
        values = dict(SAMPLE)
        for pair in sys.argv[sys.argv.index("--sample") + 1:]:
            k, v = pair.split("=", 1)
            assert f"[{k}]" in values, k
            values[f"[{k}]"] = v
        for k, v in values.items():
            xml = xml.replace(k, v)
        out = pathlib.Path(folder).resolve().parent / f"build/{pathlib.Path(folder).resolve().name}-sample.xml"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(xml.replace("><", ">\n<"))
    print(out)
