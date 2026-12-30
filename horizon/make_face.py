#!/usr/bin/env python3
"""Writes res/raw/watchface.xml for Horizon (design H6)."""
import math
import pathlib
import sys

here = pathlib.Path(__file__).parent
sys.path.insert(0, str(here.parent / "shared"))
from make_art import CLOUD_H, CLOUD_W, VALLEY_TOP  # noqa: E402
from wff import (FULL, HAS_HEART, HAS_WEATHER, NO_READING, OLD_WEATHER, STEPS, ambient, battery_icon, choose, geo,  # noqa: E402
                 group, icon, image, tap, template, text, transform, write)

C = 240
NOW = "([HOUR_0_23] * 60 + [MINUTE])"      # minutes since midnight
WHITE, PEACH = "#FFFCF1", "#FFCEAA"


# --- The sky and valley fade from one moment's picture to the next. Between fades there is only one to draw.
def between(kind, y, h):
    def fade(name, start, end, a, b):
        over = transform("alpha", f"clamp(255 * ({NOW} - {start}) / {end - start}, 0, 255)")
        return (name, f"({NOW} >= {start}) && ({NOW} < {end})",
                image(f"{kind}_{a}", 0, y, 480, h) + image(f"{kind}_{b}", 0, y, 480, h, body=over))
    return choose([fade("dawning", 240, 360, "night", "dawn"), fade("morning", 360, 480, "dawn", "day"),
                   ("day", f"({NOW} >= 480) && ({NOW} < 900)", image(f"{kind}_day", 0, y, 480, h)),
                   fade("evening", 900, 1080, "day", "dusk"), fade("nightfall", 1080, 1200, "dusk", "night"),
                   ("night", None, image(f"{kind}_night", 0, y, 480, h))])


# --- The sun crosses the sky from 5:30 to 18:30. Outside those hours the moon is up, and it doesn't move.
MOON = f"({NOW} < 330) || ({NOW} > 1110)"
MOON_X, MOON_Y = -73, -135
SUN_X = f"round(294 * ({NOW} - 330) / 780 - 147)"
SUN_Y = f"round(-33 - 115 * sin({math.pi:.6f} * ({NOW} - 330) / 780))"


def sun_y(minute):
    return round(-33 - 115 * math.sin(math.pi * (minute - 330) / 780))


# While the sun is high the temperature is written on it. Near the hills it sits above the sun instead.
HIGH = [m for m in range(330, 1111) if sun_y(m) < -85]
WHERE = [("moon", MOON), ("high", f"({NOW} >= {HIGH[0]}) && ({NOW} <= {HIGH[-1]})"), ("rising", f"{NOW} < 720"), ("setting", None)]
CLOUDS = [("partly", "14"), ("cloudy", "2"), ("fog", "3"), ("fog", "13"), ("rain", "4"), ("rain", "6"), ("rain", "12"),
          ("snow", "5"), ("snow", "7"), ("snow", "11"), ("thunder", "9"), ("sleet", "10"), ("wind", "15")]


def in_sky(where, body, half):
    """Something `half` wide each way that travels with the sun or stays with the moon."""
    if where == "moon":
        return group("sky", body, geo(C + MOON_X - half, C + MOON_Y - half, 2 * half, 2 * half))
    return group("sky", transform("x", f"{C - half} + {SUN_X}") + transform("y", f"{C - half} + {SUN_Y}") + body,
                 geo(C - half, C - half, 2 * half, 2 * half))


def ball(r, colour, at):
    return f'<PartDraw {geo(at - r, at - r, 2 * r, 2 * r)}><Ellipse x="0" y="0" width="{2 * r}" height="{2 * r}"><Fill color="{colour}"/></Ellipse></PartDraw>'


def sky_reading(where):
    """The temperature, a cloud for the weather, and an arrow when the reading is an old one."""
    o = 120
    # text x, baseline, size, colour | cloud x, y, scale, colour | arrow x, y
    (tx, ty, ts, tc), (cx, cy, k, cc), (ax, ay) = {
        "moon": ((58, 9, 36, "#FFF8E2"), (-12, 20, .85, "#8F9CC4"), (102, -4)),
        "high": ((2, 11, 31, "#3A2308"), (36, 34, 1, "#F3F6FA"), (0, -22)),
        "rising": ((0, -46, 34, "#FFF8E2"), (62, -54, .85, "#FFE9D6"), (0, -82)),
        "setting": ((0, -46, 34, "#FFF8E2"), (-62, -54, .85, "#FFE9D6"), (0, -82)),
    }[where]
    # The second cloud goes on the side away from the number.
    pictures = {"cloudy": "cloudy_left"} if where == "setting" else {}
    squeeze = transform("scaleX", "([WEATHER.TEMPERATURE] > 99) ? 0.88 : 1")
    w, h = CLOUD_W * k, CLOUD_H * k
    return (text(template("%s\u00b0", "[WEATHER.TEMPERATURE]"), o + tx, o + ty, ts, "arimo_600" if where == "moon" else "arimo_700", tc, width=110, extra=squeeze)
            + choose([(f"c{code}", f"[WEATHER.CONDITION] == {code}", image("cloud_" + pictures.get(n, n), o + cx - w / 2, o + cy - h / 2, w, h, cc)) for n, code in CLOUDS])
            + choose([("old", OLD_WEATHER, icon("stale", o + ax, o + ay, 15, tc))]))


def light(where, known):
    """The sun or moon itself. The sun is bigger when the temperature is written on it."""
    if where == "moon":
        return in_sky(where, image("moon_glow", 60, 60, 120, 120) + image("moon", 95, 95, 50, 50), 120)
    return in_sky(where, image("sun_glow", 14, 14, 212, 212) + ball(37 if known else 25, "#FFF3C5", 120), 120)


def everywhere(part):
    return choose([(n, e, part(n)) for n, e in WHERE])


lights = choose([("known", HAS_WEATHER, everywhere(lambda w: light(w, True))), ("unknown", None, everywhere(lambda w: light(w, False)))])
stars = choose([("night", MOON, image("stars", 0, 0, 480, 480, body=transform("alpha", "230"))),
                ("twilight", f"({NOW} < 420) || ({NOW} > 960)", image("stars", 0, 0, 480, 480, body=transform(
                    "alpha", f"107 * (clamp((420 - {NOW}) / 30, 0, 1) + clamp(({NOW} - 960) / 60, 0, 1))")))])


# --- The hands fade where a reading sits, so a reading is never hidden.
def hands(kind=""):
    def geometry(length):
        x, y = C - 10, C - length - 2
        return f'{geo(x, y, 20, length + 20)} pivotX="0.5" pivotY="{(length + 2) / (length + 20):.5f}"'
    clock = (f'<AnalogClock {FULL}><HourHand resource="hour{kind}" {geometry(127)}/>'
             f'<MinuteHand resource="minute{kind}" {geometry(204)}/></AnalogClock>')
    return clock + f'<PartImage {FULL} renderMode="MASK"><Image resource="fade{kind}"/></PartImage>'


# The area round the temperature as x, y, width, height, corner. With an old reading it also takes in
# the arrow, which is beside the number at night and above it by day. On a high sun both fit inside.
AREA = {"moon": (26, -22, 64, 38, 10), "high": (-37, -37, 74, 74, 37), "rising": (-32, -76, 64, 36, 10), "setting": (-32, -76, 64, 36, 10)}
AREA_OLD = {"moon": (26, -22, 86, 38, 10), "high": AREA["high"], "rising": (-32, -93, 64, 53, 10), "setting": (-32, -93, 64, 53, 10)}


def zone(where, area, outside):
    """A mask: the area itself, or everything but the area."""
    x, y, w, h, r = area[where]
    paint, o, edge = '<Fill color="#FFFFFF"/>', 480, 0
    if outside:
        # An outline 400 thick, whose inner edge is the edge of the area.
        paint, edge = '<Stroke color="#FFFFFF" thickness="400"/>', 200
    shape = (f'<RoundRectangle x="{o + x - edge}" y="{o + y - edge}" width="{w + 2 * edge}" height="{h + 2 * edge}" '
             f'cornerRadiusX="{r + edge}" cornerRadiusY="{r + edge}">{paint}</RoundRectangle>')
    if where == "moon":
        return f'<PartDraw {geo(C + MOON_X - o, C + MOON_Y - o, 2 * o, 2 * o)} renderMode="MASK">{shape}</PartDraw>'
    return (f'<PartDraw {geo(C - o, C - o, 2 * o, 2 * o)} renderMode="MASK">{transform("x", f"{C - o} + {SUN_X}")}'
            f'{transform("y", f"{C - o} + {SUN_Y}")}{shape}</PartDraw>')


def fading_hands(area):
    def fade(where):
        return (group("clear", group("whole", hands()) + zone(where, area, True))
                + group("faint", group("whole", hands()) + zone(where, area, False), alpha=36))
    return everywhere(fade)


def digital(baseline, size, colour):
    def line(hour):
        return text(template("%s:%s", hour, "[MINUTE_Z]"), C, baseline, size, "arimo_600", colour, -.035, 300)
    return choose([("is24", "[IS_24_HOUR_MODE]", line("[HOUR_0_23_Z]")), ("is12", None, line("[HOUR_1_12]"))])


def value(content, x, baseline, size, extra=""):
    return text(content, C + x, C + baseline, size, "arimo_600", WHITE, width=130, extra=extra)


def heart(content, width):
    # The heart and its number are centred together, so their places depend on the number's width.
    left = -(25 + 8 + width) / 2
    return icon("heart", C + left + 12.5, C + 152, 25, PEACH) + value(content, left + 33 + width / 2, 162, 29)


beats = template("%s", "round([HEART_RATE])")
panel = (icon("steps", C - 136, C + 82, 29, PEACH) + value(template("%s", STEPS), -136, 119.7, 27)
         + battery_icon(C + 136, C + 82, 28, PEACH) + value(template("%s%%", "[BATTERY_PERCENT]"), 136, 119.2, 27)
         + choose([("three", "round([HEART_RATE]) > 99", heart(beats, 48)), ("two", HAS_HEART, heart(beats, 32)), ("none", None, heart(NO_READING, 16))])
         + text(f'<Upper>{template("%s · %s %s", "[DAY_OF_WEEK_S]", "[DAY]", "[MONTH_S]")}</Upper>', C, C + 190, 22, "arimo_600", PEACH, .068))
second = group("second", transform("angle", "[SECOND] * 6") + f'<PartDraw {FULL}><Ellipse x="235" y="18" width="10" height="10">'
               '<Fill color="#FF9769"/></Ellipse></PartDraw>', pivotX="0.5", pivotY="0.5")

# The weather's tap area travels with it: left, top, width and height from the middle of the sun or moon.
WEATHER_TAP = {"moon": (-34, -42, 146, 90), "high": (-46, -46, 122, 118), "rising": (-42, -100, 138, 137), "setting": (-96, -100, 138, 137)}


def weather_tap(where):
    x, y, w, h = WEATHER_TAP[where]
    return in_sky(where, tap("weather", 120 + x, 120 + y, w, h), 120)


taps = (everywhere(weather_tap) + tap("steps", 50, 302, 100, 82) + tap("battery", 330, 302, 100, 82)
        + tap("time", 156, 306, 168, 62) + tap("heart", 156, 370, 168, 42) + tap("date", 130, 412, 220, 62))
awake = group("awake", ambient(0) + between("sky", 0, 480) + stars + lights + between("valley", VALLEY_TOP, 480 - VALLEY_TOP)
              + image("ticks", 0, 0, 480, 480) + digital(C + 123, 66, WHITE) + panel
              # The weather is in front of the mountains, or a low cloud would vanish behind them.
              + choose([("known", HAS_WEATHER, everywhere(lambda w: in_sky(w, sky_reading(w), 120))
                         + choose([("old", OLD_WEATHER, fading_hands(AREA_OLD)), ("current", None, fading_hands(AREA))])),
                        ("unknown", None, group("whole", hands()))])
              + second + image("cap", C - 14, C - 14, 28, 28) + taps)
resting = group("alwaysOn", ambient(255) + image("ticks_always_on", 0, 0, 480, 480) + digital(C + 130, 77, "#AAB0BA")
                + group("whole", hands("_always_on")) + image("cap_always_on", C - 14, C - 14, 28, 28), alpha=0)

if __name__ == "__main__":
    write(here, awake + resting, '<Metadata key="CLOCK_TYPE" value="ANALOG"/><Metadata key="PREVIEW_TIME" value="10:08:32"/>')
