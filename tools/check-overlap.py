#!/usr/bin/env python3
"""Checks that no two cases of a <Condition> are ever true together: tools/check-overlap.py <watchface.xml>...

Google's watch-face software uses the first case that fits. Samsung's doesn't look again at a case that was already true, so when
an earlier one ends, it falls to the default instead. The format checker and the emulator both accept overlapping cases.
"""
import itertools
import math
import re
import sys
import xml.etree.ElementTree as ET

# Every minute of the day, and values on both sides of every limit the faces use.
VALUES = {"HOUR_0_23": range(24), "HOUR_0_11": range(12), "HOUR_1_12": range(1, 13), "MINUTE": range(60), "SECOND": range(60),
          "BATTERY_PERCENT": range(101), "HEART_RATE": [0, 1, 39, 40, 72, 99, 100, 101, 180, 220], "WEATHER.CONDITION": range(16),
          "WEATHER.TEMPERATURE": [-40, -10, -9, 0, 9, 10, 99, 100, 120], "STEP_PERCENT": [0, 1, 50, 99, 100, 101, 250],
          "STEP_COUNT": [0, 1, 999, 1000, 9999, 10000, 99999, 100000, 250000]}
YES_NO = {"WEATHER.IS_AVAILABLE", "WEATHER.IS_ERROR", "WEATHER.IS_DAY", "IS_24_HOUR_MODE", "BATTERY_CHARGING_STATUS"}


def check(path):
    found, seen = [], set()
    for condition in ET.parse(path).iter("Condition"):
        cases = [(e.get("name"), " ".join(e.text.split())) for e in condition.find("Expressions")]
        if len(cases) < 2 or tuple(cases) in seen:
            continue
        seen.add(tuple(cases))
        names = sorted(set(re.findall(r"\[([A-Z0-9_.]+)\]", " ".join(e for _, e in cases))))
        code = ", ".join(re.sub(r"!(?!=)", " not ", re.sub(r"\[([A-Z0-9_.]+)\]", lambda m: m[1].replace(".", "_"), e)).replace("&&", " and ").replace("||", " or ") for _, e in cases)
        test = eval(f"lambda {', '.join(n.replace('.', '_') for n in names)}: ({code})", {"floor": math.floor, "ceil": math.ceil, "round": round})
        pairs = {}
        for values in itertools.product(*([False, True] if n in YES_NO else VALUES[n] for n in names)):
            true = [cases[i][0] for i, t in enumerate(test(*values)) if t]
            if len(true) > 1:
                pairs.setdefault(tuple(true), dict(zip(names, values)))
        found += [f"  {' and '.join(p)} are both true, for example at {v}" for p, v in pairs.items()]
    print(f"{path}: {len(seen)} sets of cases, " + ("no overlaps" if not found else f"{len(found)} overlaps"), *found, sep="\n")
    return not found


if __name__ == "__main__":
    sys.exit(0 if all([check(p) for p in sys.argv[1:]]) else 1)
