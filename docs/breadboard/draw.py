#!/usr/bin/env python3
"""Draw the breadboard wiring (SVG) and check it against the KiCad netlists of the two boards.

    kicad-cli sch export netlist --format kicadxml -o main.xml kicad/esp-alarm-clock.kicad_sch
    kicad-cli sch export netlist --format kicadxml -o buttons.xml kicad/alarm-clock-buttons/alarm-clock-buttons.kicad_sch
    python3 docs/breadboard/draw.py main.xml buttons.xml

Exits with an error, and draws nothing, if a drawing does not match the schematic.
"""
import sys
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

P = 20  # pixels per 2.54 mm
ROWS = {r: y for r, y in zip("abcdefghij", (3, 4, 5, 6, 7, 10, 11, 12, 13, 14))}
RAILS = {"t-": 0, "t+": 1, "b+": 16, "b-": 17}
RAIL_COLS = [3 + i + i // 5 for i in range(50)]  # both halves: the rails are cut between 31 and 33
BOARD_Y = {"A": 0, "B": 46.5}
NANO_X, NANO_TOP, NANO_BOTTOM = 24, 26.5, 36.5  # column of the VIN / TX1 pins, rows of the pins
SUPPLY = {"+": (17, BOARD_Y["B"] + 21), "−": (13, BOARD_Y["B"] + 21)}
# Seen from above, with the USB socket on the right: pins 16 to 30 of A1 in the schematic, then 15 to 1.
ANALOG = "D13 3V3 B0 A0 A1 A2 A3 A4 A5 A6 A7 VBUS B1 GND VIN".split()  # towards board A
DIGITAL = "D12 D11 D10 D9 D8 D7 D6 D5 D4 D3 D2 GND RST RX0 TX1".split()  # towards board B

RED, ORANGE, BLACK, BOARD = "#d62728", "#f28e1c", "#222222", "#f7f5ef"
STEPS = {
    "1-sound": "Step 1: sound",
    "2-screen": "Step 2: screen",
    "3-buttons": "Step 3: buttons",
    "4-sensor": "Step 4: temperature and humidity",
    "5-supply": "Step 5: 5 V supply",
    "complete": "Complete wiring",
}
# In the schematic but not on the breadboard: gain resistors (none = 9 dB), cable to the buttons board, mounting holes,
# and two of the three snooze buttons, which are in parallel.
NOT_PLACED = {"SW9", "SW10", "J3", "R1", "R10", "H1", "H2", "H3", "H4"}


def xy(hole):
    """Position, in pitches, of ("A", "f12"), ("A", "b+", 25), ("NANO", "GND", "ANALOG") or ("J4", "+")."""
    if hole[0] == "J4":
        return SUPPLY[hole[1]]
    if hole[0] == "NANO":
        names, y = (ANALOG, NANO_TOP) if hole[2] == "ANALOG" else (DIGITAL, NANO_BOTTOM)
        return NANO_X + 14 - names.index(hole[1]), y
    if len(hole) == 3:
        return hole[2], BOARD_Y[hole[0]] + RAILS[hole[1]]
    return int(hole[1][1:]), BOARD_Y[hole[0]] + ROWS[hole[1][0]]


def strip(hole):
    """The metal strip a hole belongs to: holes on the same strip are connected."""
    if hole[0] == "J4":
        return hole
    if hole[0] == "NANO":
        return "GND" if hole[1] == "GND" else hole  # the Nano joins its two GND pins
    if len(hole) == 3:
        return hole[0], hole[1], hole[2] < 32
    return hole[0], int(hole[1][1:]), hole[1][0] < "f"


def name(hole):
    if hole[0] == "J4":
        return f"5 V supply {hole[1]}"
    if hole[0] == "NANO":
        return f"Nano {hole[1]}"
    if len(hole) == 3:
        return f"{hole[0]} rail {'+' if hole[1][1] == '+' else '−'} (column {hole[2]})"
    return f"{hole[0]} {hole[1]}"


class Drawing:
    def __init__(self, step):
        self.step = step
        self.pins = {}  # (ref, pin) -> hole
        self.wires = []  # (from, to, color, via points, label)
        self.links = []  # holes joined inside a part
        self.used = set()
        self.parts = []  # SVG of the parts
        self.supply = self.on("5-supply")
        for i in range(15):
            self.pins["A1", str(16 + i)] = ("NANO", ANALOG[i], "ANALOG")
            self.pins["A1", str(15 - i)] = ("NANO", DIGITAL[i], "DIGITAL")
        if not self.supply:  # on USB, VBUS takes the place of VIN
            self.pins["A1", "30"] = self.pins.pop(("A1", "27"))

    def on(self, *steps):
        return self.step == "complete" or self.step in steps

    def take(self, hole):
        assert hole not in self.used, f"{hole} is used twice"
        self.used.add(hole)
        return hole

    def place(self, ref, board, **pins):
        for pin, hole in pins.items():
            self.pins[ref, pin[1:]] = self.take((board, hole))

    def wire(self, a, b, color, via=(), label=""):
        self.wires.append((self.take(a), self.take(b), color, via, label))

    def rail(self, board, hole, rail, label):
        """Jumper from a hole to the nearest free hole of a rail."""
        col = int(hole[1:])
        free = [c for c in RAIL_COLS if (board, rail, c) not in self.used]
        color = BLACK if rail[1] == "-" else ORANGE if board == "A" else RED
        self.wire((board, hole), (board, rail, min(free, key=lambda c: abs(c - col))), color, label=label)

    def check(self, netlist):
        """Every net must be connected, and no two nets may touch."""
        parent = {}

        def find(x):
            while parent.setdefault(x, x) != x:
                x = parent[x]
            return x

        for a, b, *_ in self.wires:
            parent[find(strip(a))] = find(strip(b))
        for a, b in self.links:
            parent[find(strip(a))] = find(strip(b))
        errors, owner = [], {}
        for net, nodes in netlist.items():
            roots = {find(strip(self.pins[n])) for n in nodes if n in self.pins}
            if len(roots) > 1:
                errors.append(f"{net} is not fully connected")
            for root in roots:
                if owner.setdefault(root, net) != net:
                    errors.append(f"{net} touches {owner[root]}")
        known = {n for nodes in netlist.values() for n in nodes}
        errors += [f"{n} is not in the schematic" for n in self.pins if n not in known]
        if self.step == "complete":
            missing = {ref for ref, _ in known} - {ref for ref, _ in self.pins} - NOT_PLACED
            errors += [f"{ref} is not placed" for ref in sorted(missing)]
        return errors


# --- SVG helpers, in pitches ---------------------------------------------------

def rect(x, y, w, h, fill, r=0.2, extra=""):
    return f'<rect x="{x*P:.1f}" y="{y*P:.1f}" width="{w*P:.1f}" height="{h*P:.1f}" rx="{r*P:.1f}" fill="{fill}" {extra}/>'


def circle(x, y, r, fill, extra=""):
    return f'<circle cx="{x*P:.1f}" cy="{y*P:.1f}" r="{r*P:.1f}" fill="{fill}" {extra}/>'


def line(x1, y1, x2, y2, color, width):
    return (f'<line x1="{x1*P:.1f}" y1="{y1*P:.1f}" x2="{x2*P:.1f}" y2="{y2*P:.1f}" '
            f'stroke="{color}" stroke-width="{width}" stroke-linecap="round"/>')


def text(x, y, s, size=12, color="#222", anchor="middle", rotate=0, bold=False, halo=""):
    """`halo` is a background color, to read the text over the holes."""
    outline = f' stroke="{halo}" stroke-width="5" paint-order="stroke"' if halo else ""
    turn = f' transform="rotate({rotate} {x*P:.1f} {y*P:.1f})"' if rotate else ""
    return (f'<text x="{x*P:.1f}" y="{y*P:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}" '
            f'dy="0.35em"{" font-weight=" + chr(34) + "bold" + chr(34) if bold else ""}{outline}{turn}>{escape(s)}</text>')


def tag(x, y, s, size=12, bold=False):
    w = (len(s) * size * 0.6 + 8) / P
    return rect(x - w / 2, y - 0.45, w, 0.9, "#ffffff", 0.15, 'stroke="#bbb"') + text(x, y, s, size, bold=bold)


def route(points, color):
    """Wire with rounded corners and a white edge, so that crossings are easy to read."""
    pts = [(x * P, y * P) for x, y in points]
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for (ax, ay), (bx, by), (cx, cy) in zip(pts, pts[1:], pts[2:]):
        la, lc = abs(ax - bx) + abs(ay - by), abs(cx - bx) + abs(cy - by)
        ra, rc = min(6, la / 2) / la, min(6, lc / 2) / lc
        d += f"L{bx+(ax-bx)*ra:.1f} {by+(ay-by)*ra:.1f}Q{bx:.1f} {by:.1f} {bx+(cx-bx)*rc:.1f} {by+(cy-by)*rc:.1f}"
    d += f"L{pts[-1][0]:.1f} {pts[-1][1]:.1f}"
    ends = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{color}" stroke="#fff"/>' for x, y in (pts[0], pts[-1]))
    return (f'<path d="{d}" fill="none" stroke="#fff" stroke-width="7"/>'
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="4" stroke-linecap="round"/>{ends}')


def draw_board(board):
    y0 = BOARD_Y[board]
    out = [rect(-0.5, y0 - 1, 65, 19, BOARD, 0.4, 'stroke="#c9c5b8" stroke-width="2"'),
           rect(-0.5, y0 + 8, 65, 1, "#e2dfd4", 0)]
    for rail, y in RAILS.items():
        color, sign = ("#d62728", "+") if rail[1] == "+" else ("#1f5fbf", "−")
        side = -0.5 if rail in ("t-", "b+") else 0.5
        for x1, x2 in ((2.5, 31.5), (32.5, 61.5)):
            out.append(line(x1, y0 + y + side, x2, y0 + y + side, color, 1.5))
        out += [text(x, y0 + y, sign, 18, color, bold=True) for x in (1.3, 62.7)]
        out += [circle(c, y0 + y, 0.17, "#55524a") for c in RAIL_COLS]
    for row, y in ROWS.items():
        out += [circle(c, y0 + y, 0.17, "#55524a") for c in range(1, 64)]
        out += [text(x, y0 + y, row, 11, "#777") for x in (0, 64)]
    for c in [1, *range(5, 64, 5)]:
        out += [text(c, y0 + y, str(c), 11, "#777") for y in (2.2, 14.8)]
    volts = "3.3 V" if board == "A" else "5 V"
    return out + [text(-1.2, y0 + 8.5, f"Board {board}: + rail = {volts}", 18, ORANGE if board == "A" else RED, rotate=-90, bold=True)]


def draw_nano():
    x, y = NANO_X, NANO_TOP
    out = [rect(x - 1.2, y - 0.9, 17, 11.8, "#0b6e78", 0.4),
           rect(x + 13.4, y + 3.3, 3.2, 3.4, "#b9bcc2", 0.3), text(x + 15, y + 5, "USB", 12, rotate=90, bold=True),
           rect(x + 0.2, y + 2.6, 5.6, 4.8, "#c9ccd1", 0.2), text(x + 3, y + 5, "NORA-W106", 12, bold=True),
           text(x + 9.6, y + 5, "Arduino Nano ESP32", 14, "#fff", bold=True)]
    free = {"A2", "TX1", "B0", "B1", "RST"}
    for names, py, ty in ((ANALOG, y, y + 0.55), (DIGITAL, y + 10, y + 9.45)):
        for i, n in enumerate(names):
            px = x + 14 - i
            out += [rect(px - 0.3, py - 0.3, 0.6, 0.6, "#7f8a8c" if n in free else "#d9b85c", 0.05),
                    text(px, ty, n, 11, "#8fb9bd" if n in free else "#fff", "start" if py == y else "end", 90)]
    return out


def resistor(x1, x2, y, ref, value, label_dy=-0.75):
    colors = {"1k": ("#7a4a1e", "#111", "#d62728"), "220": ("#d62728", "#d62728", "#7a4a1e")}[value]
    mid = (x1 + x2) / 2
    out = [line(x1, y, x2, y, "#999", 3), rect(mid - 1.2, y - 0.38, 2.4, 0.76, "#e6d3a3", 0.3, 'stroke="#9c8a5a"')]
    out += [rect(mid - 0.85 + i * 0.45, y - 0.38, 0.2, 0.76, c, 0) for i, c in enumerate((*colors,))]
    out += [rect(mid + 0.7, y - 0.38, 0.2, 0.76, "#c9a227", 0), text(mid, y + label_dy, f"{ref} {value}", 11, bold=True, halo=BOARD)]
    return out


def electrolytic(minus, plus, y, radius, ref, value):
    mid, side = (minus + plus) / 2, 1 if minus > plus else -1
    return [line(minus, y, plus, y, "#999", 3), circle(mid, y, radius, "#2d3a5c", 'stroke="#141b2e"'),
            rect(mid + side * radius * 0.75 - 0.12, y - radius * 0.6, 0.24, radius * 1.2, "#dfe3ea", 0),
            text(mid, y - 0.32, ref, 11, "#fff", bold=True), text(mid, y + 0.38, value, 10, "#fff"),
            text(plus - side * 0.75, y, "+", 15, "#d62728", bold=True, halo=BOARD)]


# --- The circuit ---------------------------------------------------------------

def build(step):
    d = Drawing(step)
    ya, yb = BOARD_Y["A"], BOARD_Y["B"]
    up = lambda lane: NANO_TOP - 1.6 - lane * 0.8       # lanes between board A and the Nano
    down = lambda lane: NANO_BOTTOM + 1.6 + lane * 0.7  # lanes between the Nano and board B

    def nano(pin, to, color, lane, label, side=None, far=1):
        """Wire from the Nano to a hole: along a lane, or around the board at column `side`, back along the lane `far`."""
        row = "ANALOG" if pin in ANALOG else "DIGITAL"
        if pin == "GND":
            row = "ANALOG" if to[0] == "A" else "DIGITAL"
        start = ("NANO", pin, row)
        near, other = (up, down) if row == "ANALOG" else (down, up)
        x1, x2 = xy(start)[0], xy(to)[0]
        via = [(x1, near(lane)), (x2, near(lane))] if side is None else [
            (x1, near(lane)), (side, near(lane)), (side, other(far)), (x2, other(far))]
        d.wire(start, to, color, [] if x1 == x2 else via, label)

    def bridge(board, *rails):
        for r in rails:
            color = BLACK if r[1] == "-" else ORANGE if board == "A" else RED
            d.wire((board, r, 31), (board, r, 33), color, label="Joins the two halves of the rail")

    if d.on("2-screen", "1-sound", "5-supply"):  # 5 V board
        nano("VIN" if d.supply else "VBUS", ("B", "t+", 19), RED, 0, "5 V")
        nano("GND", ("B", "t-", 25), BLACK, 1, "GND")
        bridge("B", "t+", "t-")
    if d.on("3-buttons", "4-sensor"):  # 3.3 V board
        nano("3V3", ("A", "b+", 18), ORANGE, 1, "3.3 V")
        nano("GND", ("A", "b-", 25), BLACK, 0, "GND")
        bridge("A", "b+", "b-")

    if d.on("2-screen"):
        lcd = "VSS VDD VO RS RW E D0 D1 D2 D3 D4 D5 D6 D7 A K".split()
        c0 = 33
        d.place("DS1", "B", **{f"p{i+1}": f"j{c0+i}" for i in range(16)})
        y = yb + ROWS["j"]
        d.parts += [rect(c0 - 3.2, y - 0.6, 31.5, 14.2, "#1f6b3a", 0.3, 'stroke="#134525" stroke-width="2"'),
                    rect(c0 - 1.4, y + 2.9, 28, 8.6, "#23262b", 0.3), rect(c0 + 0.4, y + 4.1, 24.4, 6.2, "#3f62d8", 0.2),
                    text(c0 + 12.6, y + 6.1, "27/12/2026 14:30", 26, "#fff"), text(c0 + 12.6, y + 8.3, "45.0% 21.5°C", 26, "#fff"),
                    text(c0 + 21, y + 1.6, "DS1  LCD 16x2 (WC1602A)", 13, "#fff", bold=True)]
        for i, n in enumerate(lcd):
            d.parts += [circle(c0 + i, y, 0.33, "#d9b85c"), text(c0 + i, y + 0.6, n, 11, "#fff", "start", 90)]
        d.rail("B", "f34", "t+", "LCD VDD")
        d.rail("B", "f37", "t-", "LCD RW")
        d.wire(("B", "g33"), ("B", "g37"), BLACK, label="LCD VSS to LCD RW")
        for pin, col, color, lane, n in (
                ("D6", 36, "#1f77b4", 7, "RS"), ("D7", 38, "#2ca02c", 6, "E"), ("D8", 43, "#9467bd", 5, "D4"),
                ("D9", 44, "#17a2b8", 4, "D5"), ("D10", 45, "#e377c2", 3, "D6"), ("D11", 46, "#8c564b", 2, "D7")):
            nano(pin, ("B", f"f{col}"), color, lane, f"LCD {n}")
        # Contrast
        d.place("R13", "B", p2="b28", p1="b32")
        d.parts += resistor(28, 32, yb + ROWS["b"], "R13", "220", label_dy=0.75)
        d.place("C8", "B", p2="d26", p1="d28")
        d.parts += electrolytic(26, 28, yb + ROWS["d"], 1, "C8", "10µ")
        d.rail("B", "a26", "t-", "C8 −")
        nano("D5", ("B", "a32"), "#4b5fd1", 8, "Contrast (R13)")
        d.wire(("B", "e28"), ("B", "f35"), "#e0a800", [(28, yb + 8.5), (35, yb + 8.5)], "C8 + and R13 to LCD VO")
        # Backlight
        d.place("R11", "B", p1="c47", p2="c51")
        d.parts += resistor(47, 51, yb + ROWS["c"], "R11", "220")
        d.rail("B", "a51", "t+", "R11")
        d.wire(("B", "e47"), ("B", "f47"), "#bcbd22", label="R11 to LCD A")
        d.place("Q1", "B", p1="d53", p2="d54", p3="d55")
        y = yb + ROWS["d"]
        d.parts += [f'<path d="M{52.4*P} {(y+.45)*P}L{55.6*P} {(y+.45)*P}A{1.6*P} {1.4*P} 0 0 0 {52.4*P} {(y+.45)*P}Z" fill="#2b2b2b"/>',
                    *(text(53 + i, y, n, 11, "#fff", bold=True) for i, n in enumerate("EBC")), tag(59.6, y, "Q1 2N2222A", 11, True),
                    text(59.6, y + 0.85, "flat side towards row e", 11, "#555", halo=BOARD)]
        d.rail("B", "a53", "t-", "Q1 E")
        d.wire(("B", "e55"), ("B", "f48"), "#7f7f7f", [(55, yb + 8.5), (48, yb + 8.5)], "Q1 C to LCD K")
        d.place("R12", "B", p2="b54", p1="b58")
        d.parts += resistor(54, 58, yb + ROWS["b"], "R12", "1k", label_dy=-0.7)
        nano("D13", ("B", "a58"), "#b5006e", 0, "Backlight (R12)", side=41.5)

    if d.on("3-buttons"):
        for col, sw, label, pin, color, lane, side in (
                (5, 7, "Brightness", "RX0", "#8c564b", 0, 22), (13, 5, "Previous", "A7", "#e377c2", 3, None),
                (21, 4, "Volume down", "A6", "#17a2b8", 4, None), (29, 3, "Volume up", "A5", "#9467bd", 5, None),
                (37, 2, "Set", "A4", "#2ca02c", 5, None), (45, 1, "Play/Stop", "A1", "#1f77b4", 3, None),
                (53, 6, "Next", "A0", "#bcbd22", 2, None)):
            r = c = sw
            d.place(f"SW{sw}", "A", p1=f"f{col}", p2=f"f{col+2}")
            # TS-D001: the two legs across the gap are the same contact.
            d.links += [(d.take(("A", f"e{c}")), ("A", f"f{c}")) for c in (col, col + 2)]
            d.place(f"C{c}", "A", p1=f"g{col}", p2=f"g{col+2}")
            d.place(f"R{r+2}", "A", p1=f"i{col}", p2=f"i{col-4}")
            y = ya + 8.5
            d.parts += [*(line(x, ya + 7, x, ya + 10, "#aaa", 5) for x in (col, col + 2)),
                        rect(col - 0.4, y - 1.2, 2.8, 2.4, "#3a3d44", 0.2), circle(col + 1, y, 0.75, "#d9dce1"),
                        tag(col + 1, ya + 5.6, f"SW{sw} {label}", 12, True),
                        text(col + 1, ya + 4.6, pin, 11, "#555", halo=BOARD),
                        *electrolytic(col + 2, col, ya + 11, 1, f"C{c}", "1µ"),
                        *resistor(col - 4, col, ya + 13, f"R{r+2}", "1k")]
            d.rail("A", f"j{col-4}", "b+", f"R{r+2}")
            d.rail("A", f"j{col+2}", "b-", f"SW{sw}")
            nano(pin, ("A", f"j{col}"), color, lane, label, side, far=2)

        # Snooze, between Set and Play/Stop
        d.place("SW8", "A", p1="f44", p2="f42")
        d.links += [(d.take(("A", f"e{c}")), ("A", f"f{c}")) for c in (42, 44)]
        d.place("R10b", "A", p2="a44", p1="a40")
        d.place("C8b", "A", p1="b44", p2="b42")
        y = ya + 8.5
        d.parts += [*(line(x, ya + 7, x, ya + 10, "#aaa", 5) for x in (42, 44)),
                    rect(41.7, y - 1.2, 2.6, 2.4, "#3a3d44", 0.2), circle(43, y, 0.75, "#d9dce1"),
                    *resistor(40, 44, ya + ROWS["a"], "R10b", "1k"), *electrolytic(42, 44, ya + 4, 1, "C8b", "1µ"),
                    tag(41.8, ya + 5.8, "SW8 Snooze", 11, True), text(40.5, ya + 4.6, "A3", 11, "#555", halo=BOARD)]
        d.rail("A", "e40", "b+", "R10b")
        d.rail("A", "j42", "b-", "SW8")
        nano("A3", ("A", "j44"), "#e0a800", 4, "Snooze")

    if d.on("1-sound"):
        d.place("J2", "B", **{f"p{i+1}": f"j{5+i}" for i in range(7)})
        y = yb + ROWS["j"]
        d.parts += [line(7.2, y + 7, 6.2, y + 10, "#555", 3), line(8.8, y + 7, 9.8, y + 10, "#555", 3),
                    circle(8, y + 12, 2.6, "#4a4d54"), circle(8, y + 12, 1.9, "#2b2d32"), circle(8, y + 12, 0.8, "#6d7078"),
                    text(8, y + 15.1, "Speaker, 4 ohm, 3 W", 13, bold=True),
                    rect(4.2, y - 0.6, 7.6, 8.1, "#2b4f9e", 0.3, 'stroke="#1b3268" stroke-width="2"'),
                    rect(6.4, y + 5.6, 3.2, 1.8, "#3fa35b", 0.1), circle(7.2, y + 6.5, 0.4, "#c9ccd1"), circle(8.8, y + 6.5, 0.4, "#c9ccd1"),
                    text(8, y + 3.7, "J2 MAX98357A", 13, "#fff", bold=True), text(8, y + 4.7, "amplifier", 12, "#fff")]
        for i, n in enumerate("VIN GND SD GAIN DIN BCLK LRC".split()):
            d.parts += [circle(5 + i, y, 0.33, "#d9b85c"), text(5 + i, y + 0.6, n, 11, "#fff", "start", 90)]
        d.rail("B", "f5", "t+", "Amplifier VIN")
        d.rail("B", "f6", "t-", "Amplifier GND")
        for pin, col, color, lane, n in (("D2", 9, "#1f77b4", 2, "DIN"), ("D3", 10, "#2ca02c", 3, "BCLK"),
                                         ("D4", 11, "#9467bd", 4, "LRC")):
            nano(pin, ("B", f"f{col}"), color, lane, f"Amplifier {n}")

    if d.on("4-sensor"):
        d.place("U5", "A", p1="a57", p2="a58", p3="a59")
        y = ya + ROWS["a"]
        d.parts += [rect(53.7, y - 9.6, 8.6, 9, "#2b4f9e", 0.3, 'stroke="#1b3268" stroke-width="2"'),
                    rect(55.2, y - 9.2, 5.6, 5, "#f4f4f4", 0.2)]
        d.parts += [rect(55.8, y - 8.8 + i * 0.95, 4.4, 0.45, "#c4c7cc", 0.1) for i in range(5)]
        d.parts += [text(58, y - 3.1, "U5 DHT22 module", 13, "#fff", bold=True)]
        for i, n in enumerate(("GND", "VCC", "DATA")):
            d.parts += [line(57 + i, y - 0.6, 57 + i, y, "#999", 4), text(57 + i, y - 0.9, n, 11, "#fff", "start", -90)]
        d.place("R2", "A", p2="c59", p1="c63")
        d.parts += resistor(59, 63, ya + ROWS["c"], "R2", "1k", label_dy=0.8)
        d.rail("A", "e57", "b-", "DHT22 GND")
        d.rail("A", "e58", "b+", "DHT22 VCC")
        d.rail("A", "e63", "b+", "R2")
        nano("D12", ("A", "e59"), "#e377c2", 0, "DHT22 DATA", side=42.5)

    if d.on("5-supply"):
        d.pins["J4", "1"], d.pins["J4", "2"] = ("J4", "+"), ("J4", "−")
        x, y = 12.1, yb + 20.4
        d.parts += [rect(x, y, 7, 3.6, "#33363d", 0.3), text(x + 3.5, y + 1.7, "J4  5 V supply, 2 A", 13, "#fff", bold=True),
                    text(13, y + 0.6 + 2.2, "−", 16, "#fff", bold=True), text(17, y + 0.6 + 2.2, "+", 16, "#fff", bold=True),
                    text(x, y + 4.5, "Unplug it before you plug in the USB cable!", 14, RED, "start", bold=True),
                    text(x, y + 5.4, "First move the red wire of the Nano from VBUS to VIN.", 14, RED, "start", bold=True)]
        d.place("D1", "B", p2="c17", p1="c21")
        y = yb + ROWS["c"]
        d.parts += [line(17, y, 21, y, "#999", 3), rect(17.9, y - 0.4, 2.2, 0.8, "#1c1c1c", 0.1),
                    rect(19.55, y - 0.4, 0.25, 0.8, "#dfe3ea", 0),
                    text(19, y + 0.85, "D1 1N5819", 11, bold=True, halo=BOARD), text(20.3, y + 1.65, "ring at column 21", 11, "#555", halo=BOARD)]
        d.wire(("J4", "+"), ("B", "e17"), RED, label="5 V supply to D1")
        d.wire(("J4", "−"), ("B", "e13"), BLACK, label="GND of the 5 V supply")
        d.rail("B", "a13", "t-", "GND of the 5 V supply")
        d.rail("B", "a21", "t+", "D1, side with the ring")
        for ref, col in (("C9", 40), ("C10", 22)):
            d.place(ref, "B", p1=f"c{col}", p2=f"c{col+2}")
            d.parts += electrolytic(col + 2, col, yb + ROWS["c"], 1, ref, "220µ")
            d.rail("B", f"a{col}", "t+", f"{ref} +")
            d.rail("B", f"a{col+2}", "t-", f"{ref} −")
    return d


def read_netlist(main_file, buttons_file):
    """Nets of the main board, joined to those of the buttons board by the cable from J3 to J1.
    C8 and R10 exist on both boards: here, those of the buttons board are C8b and R10b."""
    def nets(file, rename={}):
        return {n.get("name"): {(rename.get(p.get("ref"), p.get("ref")), p.get("pin")) for p in n.iter("node")}
                for n in ET.parse(file).getroot().iter("net")}

    netlist = nets(main_file)
    for net, nodes in nets(buttons_file, {"J1": "J3", "C8": "C8b", "R10": "R10b"}).items():
        cable = {n for n in nodes if n[0] == "J3"}
        target = next((n for n, others in netlist.items() if cable & others), net)
        netlist[target] = netlist.get(target, set()) | nodes
    return netlist


def svg(d):
    boards = [b for b, steps in (("A", ("3-buttons", "4-sensor")), ("B", ("2-screen", "1-sound", "5-supply"))) if d.on(*steps)]
    top = -8 if d.on("4-sensor") else -1.5
    if "A" not in boards:
        top = NANO_TOP - 3.2
    bottom = BOARD_Y["B"] + (31 if d.on("1-sound") else 29) if "B" in boards else NANO_BOTTOM + 4
    top -= 3
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-2.6*P} {top*P} {68*P} {(bottom-top)*P}" '
           f'width="{68*P}" height="{(bottom-top)*P:.0f}" font-family="Helvetica, Arial, sans-serif">',
           rect(-2.6, top, 68, bottom - top, "#ffffff", 0),
           text(-0.5, top + 1.3, STEPS[d.step], 28, anchor="start", bold=True),
           text(64.5, top + 1.3, "Red: 5 V · Orange: 3.3 V · Black: GND · Other colours: signals", 14, "#555", "end")]
    for b in boards:
        out += draw_board(b)
    out += draw_nano() + d.parts
    out += [route([xy(a), *via, xy(b)], color) for a, b, color, via, _ in d.wires]
    return "\n".join(out + ["</svg>\n"])


def main():
    netlist = read_netlist(*sys.argv[1:])
    drawings = [build(step) for step in STEPS]
    errors = [f"{d.step}: {e}" for d in drawings for e in d.check(netlist)]
    if errors:
        sys.exit("\n".join(errors))
    here = Path(__file__).parent
    for d in drawings:
        (here / f"{d.step}.svg").write_text(svg(d), encoding="utf-8")
    rows = [f"| {label} | {name(a)} | {name(b)} |" for a, b, _, _, label in drawings[-1].wires]
    (here / "wires.md").write_text("# Every wire\n\n| Wire | From | To |\n|---|---|---|\n" + "\n".join(rows) + "\n", encoding="utf-8")
    print(f"{len(drawings)} drawings match the schematic, {len(rows)} wires in the complete one.")


if __name__ == "__main__":
    main()
