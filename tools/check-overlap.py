#!/usr/bin/env python3
"""Checks that no two cases of a <Condition> are true together: tools/check-overlap.py [watchface.xml ...], or all the faces.

Google's watch-face software uses the first case that fits. Samsung's doesn't look again at a case that was already true, so when
an earlier one ends, it falls to the default instead. The format checker and the emulator both accept overlapping cases.

Times, battery and weather conditions are tried in full. The date is sampled, about one day a month with and without daylight saving.
Steps, heart rate and temperature are sampled too: a few usual values, and every limit in the cases with the numbers either side
of it. Anything it can't read is an error, never a pass.
"""
import ast
import itertools
import math
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

YES_NO = [False, True]
FULL = {"HOUR_0_23": range(24), "HOUR_0_11": range(12), "HOUR_1_12": range(1, 13), "MINUTE": range(60), "SECOND": range(60),
        "BATTERY_PERCENT": range(101), "WEATHER.CONDITION": range(16), "WEATHER.IS_AVAILABLE": YES_NO, "WEATHER.IS_ERROR": YES_NO,
        "WEATHER.IS_DAY": YES_NO, "IS_24_HOUR_MODE": YES_NO, "BATTERY_CHARGING_STATUS": YES_NO,
        "DAY_OF_YEAR": (1, 32, 60, 80, 121, 152, 172, 213, 244, 264, 305, 335, 366), "IS_DAYLIGHT_SAVING_TIME": YES_NO}
SAMPLED = {"HEART_RATE": [0, 72, 220], "WEATHER.TEMPERATURE": [-40, 0, 14, 120], "STEP_PERCENT": [0, 84, 250], "STEP_COUNT": [0, 8412, 250000]}
FUNCTIONS = {"floor": math.floor, "ceil": math.ceil, "round": round, "sin": math.sin, "cos": math.cos, "clamp": lambda v, low, high: max(low, min(high, v))}
ROUNDING = {"floor", "ceil", "round"}      # a sampled reading can go through these and its limit is still known
ALLOWED = (ast.Expression, ast.BoolOp, ast.And, ast.Or, ast.UnaryOp, ast.Not, ast.Invert, ast.USub, ast.BinOp, ast.Add, ast.Sub, ast.Mult,
           ast.Div, ast.Mod, ast.Compare, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Call, ast.IfExp, ast.Name, ast.Load, ast.Constant)


class Unsupported(Exception):
    pass


def number(node):
    """The value of a plain number, or None."""
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        value = number(node.operand)
        return None if value is None else -value
    return node.value if isinstance(node, ast.Constant) and type(node.value) in (int, float) else None


def read(text):
    """The expression as a function of the readings, the readings it uses, and the limits it sets on the sampled ones."""
    names, limits = {}, {}

    def name(match):
        if match[1] not in FULL and match[1] not in SAMPLED:
            raise Unsupported(f"[{match[1]}] has no values to try. Add some to this script: {text}")
        names["r_" + match[1].replace(".", "_")] = match[1]
        return " r_" + match[1].replace(".", "_") + " "
    # "!" binds tightly and Python's "not" doesn't, so it goes in as "~" and is swapped below.
    code = re.sub(r"!(?!=)", "~", re.sub(r"\[([A-Z0-9_.]+)\]", name, text)).replace("&&", " and ").replace("||", " or ")
    code = re.sub(r"\(([^()?:]+)\?([^()?:]+):([^()?:]+)\)", r"((\2) if (\1) else (\3))", code)      # a simple choice, in brackets of its own
    try:
        tree = ast.parse(code.strip(), mode="eval")
    except SyntaxError:
        raise Unsupported(f"can't read: {text}") from None
    called = {id(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)}
    direct = set()      # where a sampled reading is compared with a plain number, so its limits are known
    for n in ast.walk(tree):
        ok = isinstance(n, ALLOWED)
        if isinstance(n, ast.Call):
            ok = isinstance(n.func, ast.Name) and n.func.id in FUNCTIONS and len(n.args) == (3 if n.func.id == "clamp" else 1) and not n.keywords
        elif isinstance(n, ast.Name):
            ok = id(n) in called or n.id in names
        elif isinstance(n, ast.Constant):
            ok = type(n.value) in (int, float)
        elif isinstance(n, ast.Compare):
            ok = len(n.ops) == 1
            for side, other in ((n.left, n.comparators[0]), (n.comparators[0], n.left)):
                rounded = isinstance(side, ast.Call) and isinstance(side.func, ast.Name) and side.func.id in ROUNDING and len(side.args) == 1
                inner = side.args[0] if rounded else side
                if isinstance(inner, ast.Name) and names.get(inner.id) in SAMPLED and number(other) is not None:
                    direct.add(id(inner))
                    limits.setdefault(names[inner.id], set()).add(number(other))
        if not ok:
            raise Unsupported(f"{type(n).__name__} isn't supported here: {text}")
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Invert):
            n.op = ast.Not()
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and names.get(n.id) in SAMPLED and id(n) not in direct:
            raise Unsupported(f"[{names[n.id]}] is only sampled, so it must be compared with a plain number: {text}")
    compiled = compile(tree, "<expression>", "eval")
    return lambda readings: eval(compiled, {"__builtins__": {}, **FUNCTIONS}, {k: readings[v] for k, v in names.items()}), set(names.values()), limits


def check(path):
    found, seen = [], set()
    for condition in ET.parse(path).iter("Condition"):
        cases = tuple((e.get("name"), " ".join((e.text or "").split())) for e in condition.iterfind("Expressions/Expression"))
        if cases in seen:
            continue
        seen.add(cases)
        tests = [(name, *read(text)) for name, text in cases]
        names = sorted(set().union(*(used for _, _, used, _ in tests)))
        values = {n: FULL[n] if n in FULL else sorted({*SAMPLED[n], *(limit + d for *_, limits in tests for limit in limits.get(n, ()) for d in (-1, 0, 1))}) for n in names}
        pairs = {}
        for combination in itertools.product(*(values[n] for n in names)):
            readings = dict(zip(names, combination))
            true = tuple(name for name, test, *_ in tests if test(readings))
            if len(true) > 1:
                pairs.setdefault(true, readings)
        found += [f"  {' and '.join(p)} are true together, for example at {v}" for p, v in pairs.items()]
    if not seen:
        raise Unsupported("no conditions in this file")
    print(f"{path}: tried {len(seen)} sets of cases, " + (f"{len(found)} overlaps" if found else "no overlaps found"), *found, sep="\n")
    return not found


def main(paths):
    paths = paths or sorted(pathlib.Path(__file__).resolve().parent.parent.glob("*/res/raw/watchface.xml"))
    if not paths:
        print("no watch faces found", file=sys.stderr)
        return 2
    result = 0
    for path in paths:
        try:
            result = max(result, 0 if check(path) else 1)
        except (Unsupported, OSError, ET.ParseError, ZeroDivisionError) as problem:
            print(f"{path}: NOT CHECKED, {problem}", file=sys.stderr)
            result = 2
    return result


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
