#!/usr/bin/env python3
"""Writes res/raw/watchface.xml for Horizon (design H6, laid out as "Quiet sky")."""
import math
import pathlib
import sys

here = pathlib.Path(__file__).parent
sys.path.insert(0, str(here.parent / "shared"))
from make_art import BATTERY_H, BATTERY_W, CLOUD_H, CLOUD_W, DATE_H, DATE_W, VALLEY_TOP  # noqa: E402
from wff import (FULL, HAS_HEART, HAS_WEATHER, NO_READING, OLD_WEATHER, STEPS, ambient, choose, geo,  # noqa: E402
                 group, icon, image, tap, template, text, transform, write)
C = 240
WHITE, PEACH, INK = "#FFFCF1", "#FFCEAA", "#081329"


# --- The sky follows the seasons. It has a clock of its own, which always reads 5:30 when the sun really rises and 18:30 when it sets,
# and runs faster or slower in between. So everything below is laid out once, for one day, and suits every day of the year.
# A face isn't told the time of sunrise or where it is, so this is for London: curves fitted to NOAA's formula, usually within about 10 minutes.
NOON = ("(720.5 + 7.4 * cos(0.0172 * [DAY_OF_YEAR] - 1.638) + 9.9 * cos(0.0344 * [DAY_OF_YEAR] - 1.244)"
        " + ([IS_DAYLIGHT_SAVING_TIME] ? 60 : 0))")                   # when the sun is highest, in minutes since midnight
HALF = "(368.2 + 127.3 * cos(0.0172 * [DAY_OF_YEAR] - 2.976))"      # half the time from sunrise to sunset
FROM_NOON = f"([HOUR_0_23] * 60 + [MINUTE] - {NOON})"
# Daylight becomes 390 minutes each side of noon and the rest of the night 330. A whole number, so no moment falls between two parts of the day.
NOW = (f"floor((2160 + clamp({FROM_NOON}, 0 - {HALF}, {HALF}) * (390 / {HALF} - 330 / (720 - {HALF})) + {FROM_NOON} * 330 / (720 - {HALF})) % 1440)")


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


# --- By the sky's clock, the sun crosses from 5:30 to 18:30 and the moon crosses it by night, from behind one ridge to behind the other.
# They keep to an arc between the hands and the ticks, and the weather with them, so a hand never covers any of it.
SUN = f"(({NOW} - 720) / 390)"                          # -1 as it rises, 0 at the top, 1 as it sets
MOON = f"((({NOW} + 330) % 1440 - 330) / 330)"
SWING, R = 1.35, 28                                     # how far the arc goes each way in radians, and the sun's own radius
# Low in the sky, the ridge hides part of the sun, so the temperature waits beside it. Once it's clear, the number is on the sun.
# name, first minute, the minute after its last, which light, side of the sky, low or not
WHERE = [("sinking", 0, 279, MOON, 1, False), ("moonset", 279, 330, MOON, 1, True),
         ("sunrise", 330, 390, SUN, -1, True), ("morning", 390, 720, SUN, -1, False),
         ("afternoon", 720, 1051, SUN, 1, False), ("sunset", 1051, 1111, SUN, 1, True),
         ("moonrise", 1111, 1161, MOON, -1, True), ("climbing", 1161, 1440, MOON, -1, False)]
CLOUDS = [("partly", "14"), ("cloudy", "2"), ("fog", "3"), ("fog", "13"), ("rain", "4"), ("rain", "6"), ("rain", "12"),
          ("snow", "5"), ("snow", "7"), ("snow", "11"), ("thunder", "9"), ("sleet", "10"), ("wind", "15")]


def on_arc(angle, body, half, radius):
    """Something `half` wide each way, centred on the arc at an angle from the top."""
    return group("sky", transform("x", f"{C - half} + round({radius} * sin({angle}))") + transform("y", f"{C - half} - round({radius} * cos({angle}))") + body,
                 geo(C - half, C - half, 2 * half, 2 * half))


def track(light):
    """The light's angle, and its distance from the middle: a little less near the top, so the watch's own badges don't hide the number."""
    angle = f"{SWING} * {light}"
    return angle, f"(181 - 17 * pow(cos(clamp(2.6 * {angle}, -1.57, 1.57)), 2))"


def ball(r, colour, at):
    return f'<PartDraw {geo(at - r, at - r, 2 * r, 2 * r)}><Ellipse x="0" y="0" width="{2 * r}" height="{2 * r}"><Fill color="{colour}"/></Ellipse></PartDraw>'


def sky_light(light):
    angle, radius = track(light)
    body = (image("moon_glow", 60, 60, 120, 120) + image("moon", 120 - R, 120 - R, 2 * R, 2 * R) if light == MOON
            else image("sun_glow", 14, 14, 212, 212) + ball(R, "#FFF3C5", 120))
    return on_arc(angle, body, 120, radius)


def sky_reading(light, side, low):
    """The temperature, a cloud for the weather, and an arrow when the reading is an old one."""
    o = 60
    squeeze = transform("scaleX", "([WEATHER.TEMPERATURE] > 99) ? 0.88 : 1")
    degrees = template("%s\u00b0", "[WEATHER.TEMPERATURE]")
    if low:
        (at, radius), beside, colour = (f"{side * .74}", "181"), f"{side * .4}", "#FFF8E2"
        number = text(degrees, o + 1, o + 11, 31, "arimo_600", colour, width=110, extra=squeeze, edge=INK)
        arrow = icon("stale", o + side * 42, o, 15, colour)
    else:
        at, radius = track(light)
        beside, colour = f"({at} - {side * .35})", "#3A2308" if light == SUN else "#1B2547"
        number = text(degrees, o + 1, o + 9.5, 26, "arimo_700", colour, width=110, extra=squeeze)
        arrow = icon("stale", o, o - 19, 12, colour)
    tint = "#A9B4D8" if light == MOON else "#FFE9D6" if low else "#F3F6FA"
    pictures = {"cloudy": "cloudy_left"} if side > 0 else {}     # the second cloud goes on the side away from the sun
    w, h = CLOUD_W * .86, CLOUD_H * .86
    clouds = choose([(f"c{code}", f"[WEATHER.CONDITION] == {code}", image("cloud_" + pictures.get(n, n), o - w / 2, o - h / 2, w, h, tint)) for n, code in CLOUDS])
    return on_arc(beside, clouds, o, f"(176 - 9 * pow(cos({beside}), 8))") + on_arc(at, number + choose([("old", OLD_WEATHER, arrow)]), o, radius)


def everywhere(part):
    return choose([(n, f"({NOW} >= {start}) && ({NOW} < {end})", part(*more)) for n, start, end, *more in WHERE])


lights = choose([("day", f"({NOW} >= 330) && ({NOW} <= 1110)", sky_light(SUN)), ("night", None, sky_light(MOON))])
stars = choose([("night", f"({NOW} < 330) || ({NOW} > 1110)", image("stars", 0, 0, 480, 480, body=transform("alpha", "230"))),
                ("twilight", f"(({NOW} >= 330) && ({NOW} < 420)) || (({NOW} > 960) && ({NOW} <= 1110))", image("stars", 0, 0, 480, 480, body=transform(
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


# --- The readings, just outside the hands: the date at 3, heart rate at 4, the time at 6, steps at 8 and the battery at 9.
# Nothing goes at 12. The watch covers that spot with its own badges, for charging and for Do Not Disturb, and a face can't tell.
def value(content, x, baseline, size, **more):
    return text(content, C + x, C + baseline, size, "arimo_600", WHITE, width=130, **more)


# A battery on its side, filled to the charge level, with the number in it.
CELL_X, CELL_Y = -181, 0
inside = BATTERY_W - 6
battery = (image("battery_window", C + CELL_X - BATTERY_W / 2, C + CELL_Y - BATTERY_H / 2, BATTERY_W + 4, BATTERY_H)
           + f'<PartDraw {geo(C + CELL_X - inside / 2, C + CELL_Y - BATTERY_H / 2 + 3, inside, BATTERY_H - 6)}><Rectangle x="0" y="0" width="{inside}" height="{BATTERY_H - 6}">'
           + transform("width", f"{inside} * [BATTERY_PERCENT] / 100") + '<Fill color="#B26F4F"/></Rectangle></PartDraw>'
           + value(template("%s", "[BATTERY_PERCENT]"), CELL_X, CELL_Y + 8, 22))

# The date sits in a window, as on a mechanical watch, in place of the 3 o'clock mark. The seconds dot passes over its edge, not its digits.
DATE_X = 186


def on_wheel(source, x, size, colour, width):
    """Squeezed a little, so that "Wed" and "Mon" fit."""
    return text(template("%s", source), C + DATE_X + x, C + 7, size, "arimo_600", colour, width=80, extra=transform("scaleX", width))


# After dark the pale wheel dims with the sky, or it would be the brightest thing on the dial.
dim = transform("alpha", f"255 - 55 * (clamp((360 - {NOW}) / 120, 0, 1) + clamp(({NOW} - 1080) / 120, 0, 1))")
date_window = (image("date_window", C + DATE_X - DATE_W / 2, C - DATE_H / 2, DATE_W, DATE_H, body=dim)
               + on_wheel("[DAY_OF_WEEK_S]", -13, 19, "#34211A", "0.86") + on_wheel("[DAY]", 19, 20, "#101622", "0.95"))

# Steps and heart rate, lower down on either side: how far out, the middle of the icon, and the number's baseline.
LOW_X, ICON_Y, LOW_Y = 149, 74, 114


def heart_rate(x):
    def line(content):
        return value(content, x, LOW_Y, 28)
    return icon("heart", C + x, C + ICON_Y, 28, PEACH) + choose([("some", HAS_HEART, line(template("%s", "round([HEART_RATE])"))), ("none", None, line(NO_READING))])


def steps(x):
    # Between the hands and the seconds dot there's only room for five digits at a smaller size, and six smaller still.
    def line(size):
        return value(template("%s", STEPS), x, LOW_Y, size, spacing=-.016)
    return icon("steps", C + x, C + ICON_Y, 29, PEACH) + choose([("six", "[STEP_COUNT] > 99999", line(19)), ("five", "([STEP_COUNT] > 9999) && ([STEP_COUNT] <= 99999)", line(22)), ("few", None, line(25))])


panel = battery + date_window + steps(-LOW_X) + heart_rate(LOW_X)
second = group("second", transform("angle", "[SECOND] * 6") + f'<PartDraw {FULL}><Ellipse x="234" y="12" width="12" height="12"><Fill color="{INK}"/></Ellipse>'
               '<Ellipse x="235" y="13" width="10" height="10"><Fill color="#FF9769"/></Ellipse></PartDraw>', pivotX="0.5", pivotY="0.5")


def weather_tap(light, side, low):
    """Travels with the weather, halfway between the number and the cloud."""
    if low:     # the number has left the sun, so cover both, down to where the date's and battery's areas start
        return tap("weather", 30 if side < 0 else 270, 47, 180, 149)
    return on_arc(f"({track(light)[0]} - {side * .17})", tap("weather", 40, 45, 120, 110), 100, "172")


# The fixed areas come last, so they win where the weather's area reaches into one.
taps = (everywhere(weather_tap) + tap("date", 356, 196, 114, 92) + tap("battery", 10, 196, 114, 92)
        + tap("steps", 20, 288, 125, 92) + tap("heart", 335, 288, 125, 92) + tap("time", 150, 380, 180, 78))
awake = group("awake", ambient(0) + between("sky", 0, 480) + stars + lights + between("valley", VALLEY_TOP, 480 - VALLEY_TOP)
              + image("ticks", 0, 0, 480, 480) + digital(WHITE) + panel
              # The weather is in front of the mountains, or a low cloud would vanish behind them.
              + choose([("known", HAS_WEATHER, everywhere(sky_reading))])
              + group("whole", hands()) + second + image("cap", C - 14, C - 14, 28, 28) + taps)
resting = group("alwaysOn", ambient(255) + image("ticks_always_on", 0, 0, 480, 480) + digital("#AAB0BA")
                + group("whole", hands("_always_on")) + image("cap_always_on", C - 14, C - 14, 28, 28), alpha=0)

if __name__ == "__main__":
    write(here, awake + resting, '<Metadata key="CLOCK_TYPE" value="ANALOG"/><Metadata key="PREVIEW_TIME" value="10:08:32"/>')
