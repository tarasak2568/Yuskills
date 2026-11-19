#!/usr/bin/env python3
"""Check WCAG contrast between text and background colours.

Usage:
    python contrast.py "#111827:#FFFFFF" "#FFFFFF:#2563EB"
    python contrast.py --name "text on bg" "#111827:#FFFFFF"

Each pair is  FOREGROUND:BACKGROUND  in hex (#RGB or #RRGGBB).
Exit code is 1 if any pair fails AA for normal-size text (ratio < 4.5).

Thresholds (WCAG 2.x):
    AA  normal text  >= 4.5      AA  large text / UI parts  >= 3.0
    AAA normal text  >= 7.0
"Large" means >= 24px regular, or >= 18.66px bold.
"""

import sys


def parse_hex(value):
    v = value.strip().lstrip("#")
    if len(v) == 3:
        v = "".join(ch * 2 for ch in v)
    if len(v) != 6:
        raise ValueError(f"not a hex colour: {value!r}")
    return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))


def luminance(rgb):
    def channel(c):
        c = c / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(fg, bg):
    l1, l2 = luminance(parse_hex(fg)), luminance(parse_hex(bg))
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def verdict(r):
    if r >= 7:
        return "AAA"
    if r >= 4.5:
        return "AA"
    if r >= 3:
        return "LARGE-ONLY"
    return "FAIL"


def main(argv):
    pairs = [a for a in argv if ":" in a and not a.startswith("--")]
    if not pairs:
        print(__doc__)
        return 2

    failed = False
    print(f"{'foreground':<12}{'background':<12}{'ratio':>7}  result")
    for pair in pairs:
        fg, bg = pair.split(":", 1)
        try:
            r = ratio(fg, bg)
        except ValueError as err:
            print(f"{pair}: {err}")
            failed = True
            continue
        v = verdict(r)
        if r < 4.5:
            failed = True
        print(f"{fg:<12}{bg:<12}{r:>7.2f}  {v}")

    print()
    print("AAA/AA = ok for body text | LARGE-ONLY = headings >=24px, icons, borders only | FAIL = do not use")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
