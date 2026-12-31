#!/usr/bin/env python3
"""Writes res/raw/watchface.xml for Horizon (design H6, laid out as "Four corners")."""
import math
import pathlib
import sys

here = pathlib.Path(__file__).parent
sys.path.insert(0, str(here.parent / "shared"))
from make_art import CLOUD_H, CLOUD_W, DATE_H, DATE_W, VALLEY_TOP  # noqa: E402
from wff import (FULL, HAS_HEART, HAS_WEATHER, NO_READING, OLD_WEATHER, STEPS, ambient, battery_icon, choose, geo,  # noqa: E402
                 group, icon, image, tap, template, text, transform, write)
C = 240
NOW = "([HOUR_0_23] * 60 + [MINUTE])"      # minutes since midnight
WHITE, PEACH, INK = "#FFFCF1", "#FFCEAA", "#081329"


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
# No hand ever hides the temperature. It stays out of the minute hand's reach, except when the sun is low. The hand is
# elsewhere on the dial then, so check every minute of the day again after changing the numbers below.
# The number keeps to an arc near the rim. The sun starts below it, climbs to meet it, and drops away again before it sets.
MOON = f"({NOW} < 330) || ({NOW} > 1110)"
AWAY = f"(({NOW} - 720) / 390)"     # -1 at sunrise, 0 at noon, 1 at sunset
ARC, SWING, DROP = 181, .605, 135   # the arc's radius, how far it swings each way in radians, and how low the sun starts
NUMBER_X, NUMBER_Y = f"round({ARC} * sin({SWING} * {AWAY}))", f"round(-{ARC} * cos({SWING} * {AWAY}))"
SUN_Y = f"round(-{ARC} * cos({SWING} * {AWAY}) + {DROP} * pow(clamp((abs({AWAY}) - 0.48) / 0.52, 0, 1), 2))"

# From 7:00 to 17:00 the number is written on the sun and moves with it. Before and after, it sits above the sun.
WHERE = [("moon", MOON), ("rising", f"{NOW} < 420"), ("morning", f"{NOW} < 720"), ("afternoon", f"{NOW} <= 1020"), ("setting", None)]
CLOUDS = [("partly", "14"), ("cloudy", "2"), ("fog", "3"), ("fog", "13"), ("rain", "4"), ("rain", "6"), ("rain", "12"),
          ("snow", "5"), ("snow", "7"), ("snow", "11"), ("thunder", "9"), ("sleet", "10"), ("wind", "15")]
MOON_AT, MOON_NUMBER = (-58, -164), (10, -175)


def in_sky(where, body, half, sun=False):
    """Something `half` wide each way, centred on the temperature, or on the sun or moon itself."""
    if where == "moon":
        x, y = MOON_AT if sun else MOON_NUMBER
        return group("sky", body, geo(C + x - half, C + y - half, 2 * half, 2 * half))
    y = SUN_Y if sun or where in ("morning", "afternoon") else NUMBER_Y
    return group("sky", transform("x", f"{C - half} + {NUMBER_X}") + transform("y", f"{C - half} + {y}") + body,
                 geo(C - half, C - half, 2 * half, 2 * half))


def ball(r, colour, at):
    return f'<PartDraw {geo(at - r, at - r, 2 * r, 2 * r)}><Ellipse x="0" y="0" width="{2 * r}" height="{2 * r}"><Fill color="{colour}"/></Ellipse></PartDraw>'


def sky_reading(where):
    """The temperature, a cloud for the weather, and an arrow when the reading is an old one."""
    o = 100
    on_sun = where in ("morning", "afternoon")
    # The cloud keeps to the middle of the sky, away from the heart rate and the battery: x, y, scale, colour | arrow x, y
    (cx, cy, k, cc), (ax, ay) = {
        "moon": ((-66, 34, .85, "#8F9CC4"), (45, 0)),
        "rising": ((63, 0, .85, "#FFE9D6"), (-44, 0)),
        "morning": ((34, 35, .86, "#F3F6FA"), (0, -21)),
        "afternoon": ((-34, 35, .86, "#F3F6FA"), (0, -21)),
        "setting": ((-63, 0, .85, "#FFE9D6"), (44, 0)),
    }[where]
    size, colour, font, edge = (28, "#3A2308", "arimo_700", "") if on_sun else (31, "#FFF8E2", "arimo_600", INK)
    # The second cloud goes on the side away from the number.
    pictures = {"cloudy": "cloudy_left"} if cx < 0 else {}
    squeeze = transform("scaleX", "([WEATHER.TEMPERATURE] > 99) ? 0.88 : 1")
    w, h = CLOUD_W * k, CLOUD_H * k
    return (text(template("%s\u00b0", "[WEATHER.TEMPERATURE]"), o + 1, o + size * .36, size, font, colour, width=110, extra=squeeze, edge=edge)
            + choose([(f"c{code}", f"[WEATHER.CONDITION] == {code}", image("cloud_" + pictures.get(n, n), o + cx - w / 2, o + cy - h / 2, w, h, cc)) for n, code in CLOUDS])
            + choose([("old", OLD_WEATHER, icon("stale", o + ax, o + ay, 15, colour))]))


def light(where, known):
    """The sun or moon itself. The sun is bigger when there is a temperature to write on it."""
    if where == "moon":
        return in_sky(where, image("moon_glow", 60, 60, 120, 120) + image("moon", 95, 95, 50, 50), 120, sun=True)
    return in_sky(where, image("sun_glow", 14, 14, 212, 212) + ball(32 if known else 25, "#FFF3C5", 120), 120, sun=True)


def everywhere(part):
    return choose([(n, e, part(n)) for n, e in WHERE])


lights = choose([("known", HAS_WEATHER, everywhere(lambda w: light(w, True))), ("unknown", None, everywhere(lambda w: light(w, False)))])
stars = choose([("night", MOON, image("stars", 0, 0, 480, 480, body=transform("alpha", "230"))),
                ("twilight", f"({NOW} < 420) || ({NOW} > 960)", image("stars", 0, 0, 480, 480, body=transform(
                    "alpha", f"107 * (clamp((420 - {NOW}) / 30, 0, 1) + clamp(({NOW} - 960) / 60, 0, 1))")))])


# --- The hands. Every reading is outside the circle they sweep, so nothing has to give way to anything.
def hands(kind=""):
    # Not the format's own clock element: its minute hand glides, so late in a minute it points at the next one while
    # the digits still show this one. These step on the minute, together with the digits.
    def hand(name, length, angle):
        return group(name, transform("angle", angle) + image(name + kind, C - 12, C - length - 2, 24, length + 20),
                     pivotX="0.5", pivotY="0.5")
    return hand("hour", 102, "[HOUR_0_11] * 30 + [MINUTE] * 0.5") + hand("minute", 146, "[MINUTE] * 6")


def digital(colour):
    def line(hour):
        return text(template("%s:%s", hour, "[MINUTE_Z]"), C, C + 185, 32, "arimo_600", colour)
    return choose([("is24", "[IS_24_HOUR_MODE]", line("[HOUR_0_23_Z]")), ("is12", None, line("[HOUR_1_12]"))])


# --- Four readings in fixed places round the hands: heart rate and battery in the sky, steps at 9 o'clock and the date at 3.
SIDE, UPPER = 166, -70   # how far out the upper two sit, and their baseline


def value(content, x, baseline, size, **more):
    return text(content, C + x, C + baseline, size, "arimo_600", WHITE, width=130, **more)


def shadow(name, x, y, size):
    s = size * 26 / 24 * 96 / 64    # the picture has a wider margin than the icon it goes behind
    return image("shadow_" + name, C + x - s / 2, C + y - s / 2, s, s)


# The sky is bright behind the upper two, so darken its edges a little.
shade = (f'<PartDraw {FULL}><Rectangle x="0" y="0" width="480" height="480"><Fill color="#000000"><LinearGradient startX="0" startY="0" endX="480" endY="0" '
         'colors="#7D0B1223 #000B1223 #000B1223 #7D0B1223" positions="0 0.25 0.75 1"/></Fill></Rectangle></PartDraw>')
# The date sits in a window at 3 o'clock, as on a mechanical watch, between the hands and the ticks.
DATE_X, DATE_Y = 180, 0


def on_wheel(source, baseline, size, colour, width=""):
    return text(template("%s", source), C + DATE_X, C + DATE_Y + baseline, size, "arimo_600", colour, width=80, extra=transform("scaleX", width) if width else "")


# After dark the pale wheel dims with the sky, or it would be the brightest thing on the dial.
dim = transform("alpha", f"255 - 55 * (clamp((360 - {NOW}) / 120, 0, 1) + clamp(({NOW} - 1080) / 120, 0, 1))")
date_window = (image("date_window", C + DATE_X - DATE_W / 2, C + DATE_Y - DATE_H / 2, DATE_W, DATE_H, body=dim)
               # Squeezed a little, so that "Wed" and "Mon" fit the frame.
               + on_wheel("[DAY_OF_WEEK_S]", -18, 19, "#34211A", "0.92") + on_wheel("[DAY]", 10, 28, "#101622") + on_wheel("[MONTH_S]", 29, 19, "#34211A", "0.92"))
beats = value(template("%s", "round([HEART_RATE])"), -SIDE, UPPER, 27, edge=INK)
panel = (shadow("heart", -SIDE, -107, 28) + icon("heart", C - SIDE, C - 107, 28, PEACH)
         + choose([("some", HAS_HEART, beats), ("none", None, value(NO_READING, -SIDE, UPPER, 27, edge=INK))])
         + shadow("battery", SIDE, -107, 28) + battery_icon(C + SIDE, C - 107, 28, PEACH)
         + value(template("%s%%", "[BATTERY_PERCENT]"), SIDE, UPPER, 25, spacing=-.018, edge=INK)
         # The 9 o'clock mark points between the icon and the number. Five digits only fit between it and the hand at 21.
         + icon("steps", C - 180, C - 16, 28, PEACH)
         + choose([("many", "[STEP_COUNT] > 9999", value(template("%s", STEPS), -181, 25, 21, spacing=-.016)),
                   ("few", None, value(template("%s", STEPS), -181, 26, 25, spacing=-.016))])
         + date_window)
second = group("second", transform("angle", "[SECOND] * 6") + f'<PartDraw {FULL}><Ellipse x="234" y="12" width="12" height="12"><Fill color="{INK}"/></Ellipse>'
               '<Ellipse x="235" y="13" width="10" height="10"><Fill color="#FF9769"/></Ellipse></PartDraw>', pivotX="0.5", pivotY="0.5")

# The weather's tap area travels with it: left, top, width and height from the middle of the number.
WEATHER_TAP = {"moon": (-108, -26, 154, 88), "rising": (-40, -26, 140, 88), "morning": (-42, -40, 118, 108), "afternoon": (-76, -40, 118, 108), "setting": (-100, -26, 140, 88)}


def weather_tap(where):
    x, y, w, h = WEATHER_TAP[where]
    return in_sky(where, tap("weather", 110 + x, 110 + y, w, h), 110)


# The fixed areas come last, so they win where the weather's area reaches into one.
taps = (everywhere(weather_tap) + tap("heart", 22, 106, 106, 92) + tap("battery", 352, 106, 106, 92)
        + tap("steps", 10, 200, 114, 88) + tap("date", 356, 200, 114, 88) + tap("time", 150, 378, 180, 78))
awake = group("awake", ambient(0) + between("sky", 0, 480) + stars + lights + between("valley", VALLEY_TOP, 480 - VALLEY_TOP) + shade
              + image("ticks", 0, 0, 480, 480) + digital(WHITE) + panel
              # The weather is in front of the mountains, or a low cloud would vanish behind them.
              + choose([("known", HAS_WEATHER, everywhere(lambda w: in_sky(w, sky_reading(w), 100)))])
              + group("whole", hands()) + second + image("cap", C - 14, C - 14, 28, 28) + taps)
resting = group("alwaysOn", ambient(255) + image("ticks_always_on", 0, 0, 480, 480) + digital("#AAB0BA")
                + group("whole", hands("_always_on")) + image("cap_always_on", C - 14, C - 14, 28, 28), alpha=0)

if __name__ == "__main__":
    write(here, awake + resting, '<Metadata key="CLOCK_TYPE" value="ANALOG"/><Metadata key="PREVIEW_TIME" value="10:08:32"/>')
