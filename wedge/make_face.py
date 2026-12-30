#!/usr/bin/env python3
"""Writes res/raw/watchface.xml for Wedge (design W6).

The format has no loops or variables, and the face needs the same drawing in four
colour sets, twice. Generating the file keeps the copies identical.
"""
import math
import pathlib
import sys

here = pathlib.Path(__file__).parent
sys.path.insert(0, str(here.parent / "shared"))
from wff import (CHARGING, FULL, HAS_HEART, HAS_WEATHER, NO_READING, STEPS, ambient, battery_icon, choose, group, icon,  # noqa: E402
                 rise, sky_icon, tap, template, text, transform, write)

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


def at(angle, radius):
    a = math.radians(angle)
    return f"{240 + radius * math.sin(a):.2f}", f"{240 - radius * math.cos(a):.2f}"


def line(angle, r0, r1, width, colour, cap="ROUND"):
    (x0, y0), (x1, y1) = at(angle, r0), at(angle, r1)
    return (f'<Line startX="{x0}" startY="{y0}" endX="{x1}" endY="{y1}">'
            f'<Stroke color="{colour}" thickness="{width}" cap="{cap}"/></Line>')


def digits(ink, outline=None):
    """Hours over minutes. With an outline colour, hollow digits for the always-on view.

    Hollow digits need a transparent ink: a black one would cover the inner half of the outline.
    """
    def row(value, baseline):
        content = template("%s", value)
        if outline:
            content = f'<Outline width="3.5" color="{outline}">{content}</Outline>'
        # Don't rename this font back to "anton". On Dre's Galaxy Watch Ultra, this app drew that name in the
        # default font, even after a reinstall. The same file works there under another font or app name.
        return text(content, 240, baseline, 184, "anton_regular", ink, width=480)
    hour = choose([("is24", "[IS_24_HOUR_MODE]", row("[HOUR_0_23_Z]", 235)), ("is12", None, row("[HOUR_1_12]", 235))])
    return hour + row("[MINUTE_Z]", 403)


# The painted slice, clockwise from the hour hand to the minute hand. A stroke as thick as the
# circle's diameter fills it to the centre, which makes a pie slice.
SLICE = (f'<PartDraw {FULL} renderMode="MASK">'
         '<Arc centerX="240" centerY="240" width="250" height="250" startAngle="0" endAngle="90">'
         + transform("startAngle", HOUR) + transform("endAngle", f"{HOUR} + (({MINUTE} - {HOUR} + 360) % 360)")
         + '<Stroke color="#FFFFFF" thickness="250"/></Arc></PartDraw>')


def layer(name, mask=""):
    """One full screen in one colour set. With a mask, only the masked part shows."""
    _, ground, ink = SETS[name]
    fill = f'<Fill color="{ground}"/>'
    if name == "orange":
        fill = (f'<Fill color="{ground}"><RadialGradient centerX="240" centerY="240" radius="240" '
                'colors="#FF7436 #F24A0E" positions="0 1"/></Fill>')
    # Hour marks only where no reading sits. The one at 6 fades out while the date is there. A
    # Condition here, inside the colour sets, isn't checked again after the face loads on Wear OS 5.
    def marks(*hours):
        return f"<PartDraw {FULL}>{''.join(line(h * 30, 226, 236, 5, ink) for h in hours)}</PartDraw>"
    return group(name, f"<PartDraw {FULL}><Rectangle {FULL}>{fill}</Rectangle></PartDraw>"
                 + marks(1, 3, 5, 7, 9, 11) + group("six", transform("alpha", f"{CHARGING} ? 0 : 255") + marks(6))
                 + digits(ink) + mask)


def paint(lap, mask=""):
    return choose([(k, v[0] and v[0].format(n=lap), layer(k, mask)) for k, v in SETS.items()])


def hand(angle, *lines):
    return group("hand", transform("angle", angle) + f"<PartDraw {FULL}>{''.join(lines)}</PartDraw>", pivotX="0.5", pivotY="0.5")


# --- Readings round the edge. They keep one light colour, so the moving colour never cuts through one.
MID = 216          # radius of the middle of the readings
ICON, GAP, TEXT = 31, 8, 37
DIGIT = 16.4       # width of an average digit, with its spacing
# Curved text is centred on its circle. These circles put its baseline at 203 on the upper half and
# 229 on the lower half, where the text faces the other way, so both halves fill the same band.
RIM_OVER = round(203 + rise("barlow_condensed_600", TEXT))
RIM_UNDER = round(229 - rise("barlow_condensed_600", TEXT))


def degrees(length):
    return length / MID * 180 / math.pi


def rim(centre, colour, content, width=None, picture=None):
    """An upright icon followed by curved text, centred together on an angle.

    The text's middle never moves, whatever its length. The icon shifts to stay beside it,
    so `width` is an expression for the text's width. The icon is centred in an 80 by 40 box,
    which leaves room beside it for the arrow that marks old weather.
    """
    under = 90 < centre < 270                       # the lower half reads left to right along the bottom
    way = -1 if under else 1
    middle = centre + (way * degrees((ICON + GAP) / 2) if picture else 0)
    start, end = middle - way * 40, middle + way * 40
    radius = RIM_UNDER if under else RIM_OVER
    out = (f'<PartText {FULL}><TextCircular centerX="240" centerY="240" width="{2 * radius}" height="{2 * radius}" '
           f'startAngle="{start:.2f}" endAngle="{end:.2f}" direction="{"COUNTER_CLOCKWISE" if under else "CLOCKWISE"}" align="CENTER">'
           f'<Font family="barlow_condensed_600" size="{TEXT}" color="{colour}" letterSpacing="0.0135">{content}</Font></TextCircular></PartText>')
    if picture:
        angle = f"{centre} - {way} * (({width}) / 2 + {GAP / 2}) * {180 / math.pi / MID:.5f}"
        # Turn round the screen's centre, then turn the icon back so it stays upright.
        upright = group("upright", transform("angle", f"0 - ({angle})") + picture,
                        f'x="200" y="{240 - MID - 20}" width="80" height="40"', pivotX="0.5", pivotY="0.5")
        out += group("icon", transform("angle", angle) + upright, pivotX="0.5", pivotY="0.5")
    return out



def readings(c):
    steps = f"[STEP_COUNT] > 9999 ? {5 * DIGIT + 8} : ([STEP_COUNT] > 999 ? {4 * DIGIT + 8} : ([STEP_COUNT] > 99 ? {3 * DIGIT} : {2 * DIGIT}))"
    heart, sky = f"round([HEART_RATE]) > 99 ? {3 * DIGIT} : {2 * DIGIT}", "abs([WEATHER.TEMPERATURE]) > 99 ? 63 : (abs([WEATHER.TEMPERATURE]) > 9 ? 47 : 30)"
    charge = "[BATTERY_PERCENT] > 99 ? 78 : ([BATTERY_PERCENT] > 9 ? 62 : 46)"
    # The arrow for old weather is raised, so the tip of the minute hand passes under it.
    pulse, weather = icon("heart", 40, 20, ICON, c), sky_icon(40, 20, ICON, c, arrow_y=-6)
    date = f'<Upper>{template("%s %s", "[DAY_OF_WEEK_S]", "[DAY]")}</Upper>'
    # While charging, the watch covers 12 o'clock with its own symbol, so the date moves to 6 o'clock.
    return (choose([("charging", CHARGING, rim(180, c, date)), ("normal", None, rim(0, c, date))])
            + choose([("known", HAS_WEATHER, rim(60, c, template("%s\u00b0", "[WEATHER.TEMPERATURE]"),
                                                 f"({sky}) + ([WEATHER.TEMPERATURE] > -1 ? 0 : 12)", weather)),
                      ("unknown", None, rim(60, c, NO_READING, "14", weather))])
            + rim(120, c, template("%s%%", "[BATTERY_PERCENT]"), charge, battery_icon(40, 20, ICON, c))
            + rim(240, c, template("%s", STEPS), steps, icon("steps", 40, 20, ICON, c))
            + choose([("beating", HAS_HEART, rim(300, c, template("%s", "round([HEART_RATE])"), heart, pulse)),
                      ("still", None, rim(300, c, NO_READING, "14", pulse))]))


# A soft shadow along the minute hand. It is drawn under the new colour, so only the old side shows it.
shade = hand(MINUTE, *(line(0, 0, 240, w, "#29000000", "BUTT") for w in (22, 14, 7)))
hands = (hand(MINUTE, line(0, 0, 186, 9, "#050506"), line(0, 166, 186, 15, "#050506"))
         + hand(HOUR, line(0, 0, 108, 21, "#050506"))
         + hand(MINUTE, line(0, 0, 186, 4, "#FFFFFF"), line(0, 166, 186, 9, "#FFFFFF"))
         + hand(HOUR, line(0, 0, 108, 14, "#FFFFFF"))
         + f'<PartDraw {FULL}><Ellipse x="236" y="236" width="8" height="8"><Fill color="#050506"/></Ellipse></PartDraw>')
taps = (tap("heart", 8, 78, 104, 112) + tap("weather", 368, 78, 104, 112) + tap("steps", 8, 286, 104, 126)
        + tap("battery", 368, 286, 104, 126) + tap("time", 126, 66, 228, 346)
        + choose([("charging", CHARGING, tap("date", 170, 418, 140, 62)), ("normal", None, tap("date", 170, 0, 140, 62))]))
awake = group("awake", ambient(0) + paint(PREVIOUS) + shade + paint(LAP, SLICE) + choose([
    # A lap later than the colours, so the dim readings never sit on what is left of the bright orange.
    ("night", f"({LAP} < 5) || ({LAP} > 18)", group("dim", readings("#DCD2C3"))), ("day", None, group("bright", readings("#FFFAF0")))]) + hands + taps)


# --- Always-on: the same idea in outlines on black, to light few pixels.
def outlines(lap, mask=""):
    black = f'<PartDraw {FULL}><Rectangle {FULL}><Fill color="#000000"/></Rectangle></PartDraw>'
    return choose([(n, e, group(n, black + digits("#00000000", c) + mask))
                   for n, e, c in (("warm", f"{lap} % 2 == 1", "#FF6A2B"), ("pale", None, "#CFCABE"))])


thin = (hand(MINUTE, line(0, 0, 186, 9, "#000000")) + hand(HOUR, line(0, 0, 108, 17, "#000000"))
        + hand(MINUTE, line(0, 0, 186, 3.5, "#FFFFFF"), line(0, 166, 186, 8, "#FFFFFF")) + hand(HOUR, line(0, 0, 108, 10, "#FFFFFF")))
resting = group("alwaysOn", ambient(255) + outlines(PREVIOUS) + outlines(LAP, SLICE) + thin, alpha=0)

if __name__ == "__main__":
    write(here, awake + resting, '<Metadata key="CLOCK_TYPE" value="DIGITAL"/><Metadata key="PREVIEW_TIME" value="10:08:32"/>')
