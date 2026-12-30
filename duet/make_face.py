#!/usr/bin/env python3
"""Writes res/raw/watchface.xml for Duet (design D6)."""
import pathlib
import sys

here = pathlib.Path(__file__).parent
sys.path.insert(0, str(here.parent / "shared"))
from make_art import DIAL, ray_shapes  # noqa: E402
from wff import (FULL, HAS_HEART, HAS_WEATHER, NO_READING, STEPS, ambient, battery_icon, choose, group, icon, image,  # noqa: E402
                 sky_icon, tap, template, text, transform, write)

C = 240                # the screen's centre
DIAL_Y = C - 65        # the dial's centre
LOOKS = {"night": ("([HOUR_0_23] >= 20) || ([HOUR_0_23] < 6)", "#F0C886", "#C59765"),
         "day": (None, "#FFF4D9", "#EACA92")}


def clock(look, scale, second=True):
    """The hands. Pictures are 28 wide, from 2 above the tip to 26 below the pivot; see make_art.hand."""
    def box(w, above, below):
        x, y = round(C - w * scale / 2), round(DIAL_Y - above * scale)
        return x, y, 2 * (C - x), round((above + below) * scale)

    # Hour and minute hands step on the minute, together with the digits. The format's own ones glide, so late in a
    # minute they point at the next one while the digits still show this one.
    def hand(name, above, angle):
        return group(name, transform("angle", angle) + image(f"{name}_{look}", *box(28, above, 26)),
                     pivotX="0.5", pivotY=f"{DIAL_Y / 480:.6f}")
    out = hand("hour", 83, "[HOUR_0_11] * 30 + [MINUTE] * 0.5") + hand("minute", 124, "[MINUTE] * 6")
    if second:
        x, y, w, h = box(16, 130, 38)
        # Five small moves a second, like a mechanical watch, and lighter on the battery than a smooth sweep.
        # The box is rounded to whole numbers, so place the pivot by its true position inside that box.
        out += (f'<AnalogClock {FULL}><SecondHand resource="second_{look}" x="{x}" y="{y}" width="{w}" height="{h}" '
                f'pivotX="0.5" pivotY="{(DIAL_Y - y) / h:.5f}"><Sweep frequency="5"/></SecondHand></AnalogClock>')
    r = 10 * scale
    return out + image("cap", C - r, DIAL_Y - r, 2 * r, 2 * r)


def digital(baseline, size, colour):
    # Plain text rather than the format's own clock element, which can't tighten the letter spacing
    # and would write 6:32 as 06:32 in 12-hour mode. The watch's own setting picks the version.
    def line(hour):
        return text(template("%s:%s", hour, "[MINUTE_Z]"), C, baseline, size, "tinos", colour, -.022, 300)
    return choose([("is24", "[IS_24_HOUR_MODE]", line("[HOUR_0_23_Z]")), ("is12", None, line("[HOUR_1_12]"))])


def gauge(side, fraction, colour):
    """Six rays that fill from the bottom one up. Each stands for a sixth, and the last can be part lit."""
    rays = ""
    for i, (y, x0, x1) in enumerate(ray_shapes()):
        lit = f"clamp(6 * {fraction} - {5 - i}, 0, 1) * {x1 - x0:.2f}"
        start = f"{C + x0:.2f}" if side > 0 else f"{C - x0:.2f} - {lit}"
        rays += (f'<RoundRectangle x="0" y="{C + y - 1.55:.2f}" width="0" height="3.1" cornerRadiusX="1.55" cornerRadiusY="1.55">'
                 f'{transform("x", start)}{transform("width", lit)}<Fill color="{colour}"/></RoundRectangle>')
    return f"<PartDraw {FULL}>{rays}</PartDraw>"


def readings(cream, accent):
    def value(content, x, y, size, shrink=None):
        # Long numbers are squeezed a little, so they never reach the dial or the edge.
        extra = transform("scaleX", shrink) if shrink else ""
        return text(content, C + x, C + y + 15 + size * .35, size, "arimo_600", cream, -.015, 130, extra)
    heart = choose([("beating", HAS_HEART, value(template("%s", "round([HEART_RATE])"), -170, -80, 30)),
                    ("still", None, value(NO_READING, -170, -80, 30))])
    weather = choose([("known", HAS_WEATHER, value(template("%s\u00b0", "[WEATHER.TEMPERATURE]"), 173, -80, 30,
                                                   "([WEATHER.TEMPERATURE] < -9) || ([WEATHER.TEMPERATURE] > 99) ? 0.89 : 1")),
                      ("unknown", None, value(NO_READING, 173, -80, 30))])
    return (gauge(-1, "[STEP_PERCENT] / 100", accent) + gauge(1, "[BATTERY_PERCENT] / 100", accent)
            + icon("heart", C - 170, C - 97, 28, accent) + heart
            + sky_icon(C + 173, C - 97, 33, accent) + weather
            + icon("steps", C - 158, C + 25, 32, accent)
            + value(template("%s", STEPS), -158, 42, 31, "[STEP_COUNT] > 9999 ? 0.856 : 1")
            + battery_icon(C + 158, C + 25, 29, accent)
            + value(template("%s%%", "[BATTERY_PERCENT]"), 158, 42, 31, "[BATTERY_PERCENT] > 99 ? 0.924 : 1"))


def look(name):
    _, cream, accent = LOOKS[name]
    date = text(f'<Upper>{template("%s · %s %s", "[DAY_OF_WEEK_S]", "[DAY]", "[MONTH_S]")}</Upper>', C, C + 197, 23, "arimo_550", accent, .07)
    return group(name, image("face_" + name, 0, 0, 480, 480) + readings(cream, accent) + digital(C + 155, 91, cream) + date + clock(name, DIAL))


# The steps and battery areas take in their gauges, and reach well below the numbers: real fingers land low.
taps = (tap("heart", 22, 118, 92, 78) + tap("weather", 366, 118, 92, 78) + tap("steps", 24, 196, 108, 134)
        + tap("battery", 348, 196, 108, 134) + tap("time", 130, 332, 220, 80) + tap("date", 130, 412, 220, 62))
awake = group("awake", ambient(0) + choose([(n, LOOKS[n][0], look(n)) for n in LOOKS]) + taps)
resting = group("alwaysOn", ambient(255) + image("face_always_on", 0, 0, 480, 480) + digital(C + 161, 90, "#95948A")
                + clock("always_on", 1, second=False), alpha=0)

if __name__ == "__main__":
    write(here, awake + resting, '<Metadata key="CLOCK_TYPE" value="ANALOG"/><Metadata key="PREVIEW_TIME" value="10:08:42"/>')
