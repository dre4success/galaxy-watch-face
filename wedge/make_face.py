#!/usr/bin/env python3
"""Writes res/raw/watchface.xml for Wedge.

The format has no loops or variables, and the face needs the same drawing in four
colour sets, twice. Generating the file keeps the eight copies identical.
"""
import math
import pathlib

# The hands meet 22 times a day. "Lap" counts those meetings since midnight. Each lap paints
# a new colour over the last one, so the screen always shows this lap over the previous lap.
LAP = "floor(([HOUR_0_23] * 60 + [MINUTE]) * 11 / 720)"
PREVIOUS = f"(({LAP} + 21) % 22)"

# Laps alternate orange and black. Laps 18 to 4 (19:39 to 5:27) use dimmer night colours.
SETS = {
    "orange": ("({n} % 2 == 1) && ({n} > 4) && ({n} < 18)", "#F24A0E", "#0A0605"),
    "black": ("({n} % 2 == 0) && ({n} > 4) && ({n} < 18)", "#050506", "#F1EEE7"),
    "nightOrange": ("({n} % 2 == 1) && (({n} < 5) || ({n} > 17))", "#3A1206", "#FF7A45"),
    "nightBlack": (None, "#050506", "#A39D92"),
}
HOUR = "([HOUR_0_11] * 30 + [MINUTE] * 0.5)"
MINUTE = "([MINUTE] * 6)"
FULL = 'x="0" y="0" width="480" height="480"'


def at(angle, radius):
    a = math.radians(angle)
    return f"{240 + radius * math.sin(a):.2f}", f"{240 - radius * math.cos(a):.2f}"


def line(angle, r0, r1, width, colour):
    (x0, y0), (x1, y1) = at(angle, r0), at(angle, r1)
    return (f'<Line startX="{x0}" startY="{y0}" endX="{x1}" endY="{y1}">'
            f'<Stroke color="{colour}" thickness="{width}" cap="ROUND"/></Line>')


def digits(ink):
    def row(fmt, y):
        return (f'<TimeText format="{fmt}" align="CENTER" x="0" y="{y}" width="480" height="200">'
                f'<Font family="anton" size="184" color="{ink}"/></TimeText>')
    return f'<DigitalClock {FULL}>{row("hh", 56)}{row("mm", 225)}</DigitalClock>'


def layer(name, colours, mask=""):
    """One full screen in one colour set. With a mask, only the masked part shows."""
    _, ground, ink = colours
    fill = f'<Fill color="{ground}"/>'
    if name == "orange":
        fill = (f'<Fill color="{ground}"><RadialGradient centerX="240" centerY="240" radius="240" '
                f'colors="#FF7436 #F24A0E" positions="0 1"/></Fill>')
    marks = "".join(line(h * 30, 226, 236, 5, ink) for h in (1, 3, 5, 6, 7, 9, 11))
    return (f'<Group name="{name}" {FULL}>'
            f'<PartDraw {FULL}><Rectangle {FULL}>{fill}</Rectangle></PartDraw>'
            f'<PartDraw {FULL}>{marks}</PartDraw>{digits(ink)}{mask}</Group>')


def choose(lap, mask=""):
    tests = [(k, v) for k, v in SETS.items() if v[0]]
    last = next((k, v) for k, v in SETS.items() if not v[0])
    names = "".join(f'<Expression name="{k}"><![CDATA[{v[0].format(n=lap)}]]></Expression>' for k, v in tests)
    cases = "".join(f'<Compare expression="{k}">{layer(k, v, mask)}</Compare>' for k, v in tests)
    return f'<Condition><Expressions>{names}</Expressions>{cases}<Default>{layer(*last, mask)}</Default></Condition>'


# The painted slice, clockwise from the hour hand to the minute hand. A stroke as thick as the
# circle's diameter fills it to the centre, which makes a pie slice.
SLICE = (f'<PartDraw {FULL} renderMode="MASK">'
         '<Arc centerX="240" centerY="240" width="250" height="250" startAngle="0" endAngle="90">'
         f'<Transform target="startAngle" value="{HOUR}"/>'
         f'<Transform target="endAngle" value="{HOUR} + (({MINUTE} - {HOUR} + 360) % 360)"/>'
         '<Stroke color="#FFFFFF" thickness="250"/></Arc></PartDraw>')


def hand(angle, *lines):
    return (f'<Group name="hand" {FULL} pivotX="0.5" pivotY="0.5"><Transform target="angle" value="{angle}"/>'
            f'<PartDraw {FULL}>{"".join(lines)}</PartDraw></Group>')


# A soft shadow along the minute hand. It is drawn under the new colour, so only the old side shows it.
shade = hand(MINUTE, *(line(0, 0, 240, w, "#29000000").replace("ROUND", "BUTT") for w in (22, 14, 7)))

hands = (hand(MINUTE, line(0, 0, 186, 9, "#050506"), line(0, 166, 186, 15, "#050506"))
         + hand(HOUR, line(0, 0, 108, 21, "#050506"))
         + hand(MINUTE, line(0, 0, 186, 4, "#FFFFFF"), line(0, 166, 186, 9, "#FFFFFF"))
         + hand(HOUR, line(0, 0, 108, 14, "#FFFFFF"))
         + f'<PartDraw {FULL}><Ellipse x="236" y="236" width="8" height="8"><Fill color="#050506"/></Ellipse></PartDraw>')

face = ('<?xml version="1.0" encoding="utf-8"?>\n<!-- Written by make_face.py. Change that file, not this one. -->\n'
        '<WatchFace width="480" height="480" clipShape="CIRCLE">'
        '<Metadata key="CLOCK_TYPE" value="DIGITAL"/><Metadata key="PREVIEW_TIME" value="10:08:32"/>'
        f'<Scene backgroundColor="#FF000000">{choose(PREVIOUS)}{shade}{choose(LAP, SLICE)}{hands}</Scene></WatchFace>\n')
out = pathlib.Path(__file__).parent / "res/raw/watchface.xml"
out.write_text(face.replace("><", ">\n<"))
print(out, len(face))
