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
ESP_X, ESP_TOP, ESP_BOTTOM = 24, 26.5, 36.5  # column of the VIN / 3V3 pins, rows of J5 and J6
SUPPLY = {"+": (17, BOARD_Y["B"] + 21), "−": (13, BOARD_Y["B"] + 21)}
J5 = "EN VP VN D34 D35 D32 D33 D25 D26 D27 D14 D12 D13 GND VIN".split()
J6 = "D23 D22 TX0 RX0 D21 D19 D18 D5 D17 D16 D4 D2 D15 GND 3V3".split()

RED, ORANGE, BLACK, BOARD = "#d62728", "#f28e1c", "#222222", "#f7f5ef"
STEPS = {
    "1-screen": "Step 1: screen",
    "2-buttons": "Step 2: buttons",
    "3-sound": "Step 3: sound",
    "4-sensor": "Step 4: temperature and humidity",
    "5-supply": "Step 5: 5 V supply",
    "complete": "Complete wiring",
}
# In the schematic but not on the breadboard: gain resistors (none = 9 dB), cable to the buttons board, mounting holes,
# and two of the three snooze buttons, which are in parallel.
NOT_PLACED = {"SW9", "SW10", "J3", "R1", "R10", "H1", "H2", "H3", "H4"}


def xy(hole):
    """Position, in pitches, of ("A", "f12"), ("A", "b+", 25), ("ESP", "D34", "J5") or ("J4", "+")."""
    if hole[0] == "J4":
        return SUPPLY[hole[1]]
    if hole[0] == "ESP":
        names, y = (J5, ESP_TOP) if hole[2] == "J5" else (J6, ESP_BOTTOM)
        return ESP_X + 14 - names.index(hole[1]), y
    if len(hole) == 3:
        return hole[2], BOARD_Y[hole[0]] + RAILS[hole[1]]
    return int(hole[1][1:]), BOARD_Y[hole[0]] + ROWS[hole[1][0]]


def strip(hole):
    """The metal strip a hole belongs to: holes on the same strip are connected."""
    if hole[0] == "J4":
        return hole
    if hole[0] == "ESP":
        return "GND" if hole[1] == "GND" else hole  # the ESP32 joins its two GND pins
    if len(hole) == 3:
        return hole[0], hole[1], hole[2] < 32
    return hole[0], int(hole[1][1:]), hole[1][0] < "f"


def name(hole):
    if hole[0] == "J4":
        return f"5 V supply {hole[1]}"
    if hole[0] == "ESP":
        return f"ESP32 {hole[1]}"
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
        for ref, names in (("J5", J5), ("J6", J6)):
            for i, n in enumerate(names):
                self.pins[ref, str(i + 1)] = ("ESP", n, ref)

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
            f'dominant-baseline="central"{" font-weight=" + chr(34) + "bold" + chr(34) if bold else ""}{outline}{turn}>{escape(s)}</text>')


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


def draw_esp():
    x, y = ESP_X, ESP_TOP
    out = [rect(x - 3.7, y - 0.7, 20.3, 11.4, "#1d1f24", 0.4),
           rect(x - 4.4, y + 3.3, 3, 3.4, "#b9bcc2", 0.3), text(x - 2.9, y + 5, "USB", 12, rotate=-90, bold=True),
           rect(x + 6.4, y + 1.9, 7, 6.2, "#c9ccd1", 0.2), rect(x + 13.4, y + 1.6, 3.1, 6.8, "#33363d", 0.1),
           text(x + 9.9, y + 5, "ESP-WROOM-32", 13, bold=True), text(x + 2.6, y + 5, "ESP32 DevKit V1", 13, "#fff", bold=True)]
    for names, py, ty in ((J5, y, y + 0.55), (J6, y + 10, y + 9.45)):
        for i, n in enumerate(names):
            px = x + 14 - i
            out += [rect(px - 0.3, py - 0.3, 0.6, 0.6, "#d9b85c", 0.05),
                    text(px, ty, n, 11, "#fff", "start" if py == y else "end", 90)]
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
    up = lambda lane: ESP_TOP - 1.6 - lane * 0.8       # lanes between board A and the ESP32
    down = lambda lane: ESP_BOTTOM + 1.6 + lane * 0.7  # lanes between the ESP32 and board B
    esp = lambda pin, ref: ("ESP", pin, ref)

    def signal(pin, ref, to, color, lane, label, side=None):
        """Wire from the ESP32 to a hole: along a lane, or around the board at column `side`."""
        (x1, _), (x2, _) = xy(esp(pin, ref)), xy(to)
        first, other = (up, down) if ref == "J5" else (down, up)
        via = [(x1, first(lane)), (x2, first(lane))] if side is None else [
            (x1, first(lane)), (side, first(lane)), (side, other(lane)), (x2, other(lane))]
        d.wire(esp(pin, ref), to, color, via, label)

    def bridge(board, *rails):
        for r in rails:
            color = BLACK if r[1] == "-" else ORANGE if board == "A" else RED
            d.wire((board, r, 31), (board, r, 33), color, label="Joins the two halves of the rail")

    if d.on("1-screen", "3-sound", "5-supply"):  # 5 V board
        d.wire(esp("VIN", "J5"), ("B", "t+", 19), RED, [(24, up(0)), (19, up(0))], "5 V")
        d.wire(esp("GND", "J6"), ("B", "t-", 25), BLACK, label="GND")
        bridge("B", "t+", "t-")
    if d.on("2-buttons", "4-sensor"):  # 3.3 V board
        d.wire(esp("3V3", "J6"), ("A", "b+", 18), ORANGE, [(24, down(0)), (18, down(0))], "3.3 V")
        d.wire(esp("GND", "J5"), ("A", "b-", 25), BLACK, label="GND")
        bridge("A", "b+", "b-")

    if d.on("1-screen"):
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
                ("D19", 36, "#1f77b4", 2, "RS"), ("D18", 38, "#2ca02c", 3, "E"), ("D5", 43, "#9467bd", 4, "D4"),
                ("D17", 44, "#17a2b8", 5, "D5"), ("D16", 45, "#e377c2", 6, "D6"), ("D4", 46, "#8c564b", 7, "D7")):
            signal(pin, "J6", ("B", f"f{col}"), color, lane, f"LCD {n}")
        # Contrast
        d.place("R13", "B", p2="b28", p1="b32")
        d.parts += resistor(28, 32, yb + ROWS["b"], "R13", "220", label_dy=0.75)
        d.place("C8", "B", p2="d26", p1="d28")
        d.parts += electrolytic(26, 28, yb + ROWS["d"], 1, "C8", "10µ")
        d.rail("B", "a26", "t-", "C8 −")
        signal("D22", "J6", ("B", "a32"), "#4b5fd1", 9, "Contrast (R13)")
        d.wire(("B", "e28"), ("B", "f35"), "#e0a800", [(28, yb + 8.5), (35, yb + 8.5)], "C8 + and R13 to LCD VO")
        # Backlight
        d.place("R11", "B", p1="c47", p2="c51")
        d.parts += resistor(47, 51, yb + ROWS["c"], "R11", "220")
        d.rail("B", "a51", "t+", "R11")
        d.wire(("B", "e47"), ("B", "f47"), "#bcbd22", label="R11 to LCD A")
        d.place("Q1", "B", p1="d53", p2="d54", p3="d55")
        y = yb + ROWS["d"]
        d.parts += [f'<path d="M{52.4*P} {(y+.45)*P}L{55.6*P} {(y+.45)*P}A{1.6*P} {1.4*P} 0 0 0 {52.4*P} {(y+.45)*P}Z" fill="#2b2b2b"/>',
                    *(text(53 + i, y, n, 11, "#fff", bold=True) for i, n in enumerate("EBC")), tag(59.6, y, "Q1 2N3904", 11, True),
                    text(59.6, y + 0.85, "flat side towards row e", 11, "#555", halo=BOARD)]
        d.rail("B", "a53", "t-", "Q1 E")
        d.wire(("B", "e55"), ("B", "f48"), "#7f7f7f", [(55, yb + 8.5), (48, yb + 8.5)], "Q1 C to LCD K")
        d.place("R12", "B", p2="b54", p1="b58")
        d.parts += resistor(54, 58, yb + ROWS["b"], "R12", "1k", label_dy=-0.7)
        signal("D15", "J6", ("B", "a58"), "#b5006e", 8, "Backlight (R12)")

    if d.on("2-buttons"):
        for col, sw, label, pin, ref, color, lane, side in (
                (5, 7, "Brightness", "D13", "J5", "#8c564b", 4, None), (13, 5, "Previous", "D14", "J5", "#e377c2", 5, None),
                (21, 4, "Volume down", "D33", "J5", "#17a2b8", 6, None), (29, 3, "Volume up", "D32", "J5", "#9467bd", 7, None),
                (37, 2, "Set", "D35", "J5", "#2ca02c", 5, None), (45, 1, "Play/Stop", "D34", "J5", "#1f77b4", 3, None),
                (53, 6, "Next", "D23", "J6", "#bcbd22", None, 41.5)):
            r = c = sw
            d.place(f"SW{sw}", "A", p1=f"f{col}", p2=f"f{col+2}")
            # TS-D001: the two legs across the gap are the same contact.
            d.links += [(d.take(("A", f"e{c}")), ("A", f"f{c}")) for c in (col, col + 2)]
            d.place(f"C{c}", "A", p2=f"g{col}", p1=f"g{col+2}")
            d.place(f"R{r+2}", "A", p1=f"i{col}", p2=f"i{col-4}")
            y = ya + 8.5
            d.parts += [*(line(x, ya + 7, x, ya + 10, "#aaa", 5) for x in (col, col + 2)),
                        rect(col - 0.4, y - 1.2, 2.8, 2.4, "#3a3d44", 0.2), circle(col + 1, y, 0.75, "#d9dce1"),
                        tag(col + 1, ya + 5.6, f"SW{sw} {label}", 12, True),
                        text(col + 1, ya + 4.6, f"GPIO{pin[1:]}", 11, "#555", halo=BOARD),
                        line(col, ya + 11, col + 2, ya + 11, "#999", 3),
                        f'<ellipse cx="{(col+1)*P}" cy="{(ya+11)*P}" rx="13" ry="7.5" fill="#d98b2b" stroke="#935a12"/>',
                        text(col + 1, ya + 11, f"C{c}", 10, "#fff", bold=True),
                        *resistor(col - 4, col, ya + 13, f"R{r+2}", "1k")]
            d.rail("A", f"j{col-4}", "b+", f"R{r+2}")
            d.rail("A", f"j{col+2}", "b-", f"SW{sw}")
            if side is None:
                signal(pin, ref, ("A", f"j{col}"), color, lane, label)
            else:
                d.wire(esp(pin, ref), ("A", f"j{col}"), color,
                       [(38, down(0)), (side, down(0)), (side, up(2)), (col, up(2))], label)

        # Snooze, between Set and Play/Stop
        d.place("SW8", "A", p1="f44", p2="f42")
        d.links += [(d.take(("A", f"e{c}")), ("A", f"f{c}")) for c in (42, 44)]
        d.place("R10b", "A", p2="a44", p1="a40")
        d.place("C8b", "A", p1="b44", p2="b42")
        y = ya + 8.5
        d.parts += [*(line(x, ya + 7, x, ya + 10, "#aaa", 5) for x in (42, 44)),
                    rect(41.7, y - 1.2, 2.6, 2.4, "#3a3d44", 0.2), circle(43, y, 0.75, "#d9dce1"),
                    *resistor(40, 44, ya + ROWS["a"], "R10b", "1k"), line(42, ya + 4, 44, ya + 4, "#999", 3),
                    f'<ellipse cx="{43*P}" cy="{(ya+4)*P}" rx="15" ry="7.5" fill="#d98b2b" stroke="#935a12"/>',
                    text(43, ya + 4, "C8b", 10, "#fff", bold=True),
                    tag(41.8, ya + 5.8, "SW8 Snooze", 11, True), text(40.5, ya + 4.6, "GPIO36", 11, "#555", halo=BOARD)]
        d.rail("A", "e40", "b+", "R10b")
        d.rail("A", "j42", "b-", "SW8")
        signal("VP", "J5", ("A", "j44"), "#e0a800", 4, "Snooze")

    if d.on("3-sound"):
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
        for pin, col, color, lane, side, n in (("D25", 9, "#1f77b4", 3, 15.4, "DIN"), ("D27", 10, "#2ca02c", 2, 16.2, "BCLK"),
                                               ("D26", 11, "#9467bd", 1, 17, "LRC")):
            x = xy(esp(pin, "J5"))[0]
            low = down(6 - lane)
            d.wire(esp(pin, "J5"), ("B", f"f{col}"), color,
                   [(x, up(lane)), (side, up(lane)), (side, low), (col, low)], f"Amplifier {n}")

    if d.on("4-sensor"):
        d.place("U5", "A", p1="a57", p2="a58", p3="a59", p4="a60")
        y = ya + ROWS["a"]
        d.parts += [rect(55.5, y - 9.6, 6, 9, "#f4f4f4", 0.3, 'stroke="#999" stroke-width="2"')]
        d.parts += [rect(56.3, y - 8.8 + i * 0.95, 4.4, 0.45, "#c4c7cc", 0.1) for i in range(5)]
        d.parts += [text(58.5, y - 3.4, "U5 DHT22", 13, bold=True)]
        for i, n in enumerate(("VDD", "DATA", "NC", "GND")):
            d.parts += [line(57 + i, y - 0.6, 57 + i, y, "#999", 4), text(57 + i, y - 0.9, n, 11, "#222", "start", -90)]
        d.place("R2", "A", p2="c58", p1="c62")
        d.parts += resistor(58, 62, ya + ROWS["c"], "R2", "1k", label_dy=0.8)
        d.rail("A", "e57", "b+", "DHT22 VDD")
        d.rail("A", "e59", "b-", "DHT22 pin 3")
        d.rail("A", "e60", "b-", "DHT22 GND")
        d.rail("A", "e62", "b+", "R2")
        d.wire(esp("D21", "J6"), ("A", "e58"), "#e377c2",
               [(34, down(1)), (42.5, down(1)), (42.5, up(1)), (58, up(1))], "DHT22 DATA")

    if d.on("5-supply"):
        d.pins["J4", "1"], d.pins["J4", "2"] = ("J4", "+"), ("J4", "−")
        x, y = 12.1, yb + 20.4
        d.parts += [rect(x, y, 7, 3.6, "#33363d", 0.3), text(x + 3.5, y + 1.7, "J4  5 V supply, 2 A", 13, "#fff", bold=True),
                    text(13, y + 0.6 + 2.2, "−", 16, "#fff", bold=True), text(17, y + 0.6 + 2.2, "+", 16, "#fff", bold=True),
                    text(x, y + 4.5, "Unplug it before you plug in the USB cable!", 14, RED, "start", bold=True)]
        d.place("D1", "B", p2="c17", p1="c21")
        y = yb + ROWS["c"]
        d.parts += [line(17, y, 21, y, "#999", 3), rect(17.9, y - 0.4, 2.2, 0.8, "#1c1c1c", 0.1),
                    rect(19.55, y - 0.4, 0.25, 0.8, "#dfe3ea", 0),
                    text(19, y + 0.85, "D1 1N5819", 11, bold=True, halo=BOARD), text(20.3, y + 1.65, "ring at column 21", 11, "#555", halo=BOARD)]
        d.wire(("J4", "+"), ("B", "e17"), RED, label="5 V supply to D1")
        d.wire(("J4", "−"), ("B", "e13"), BLACK, label="GND of the 5 V supply")
        d.rail("B", "a13", "t-", "GND of the 5 V supply")
        d.rail("B", "a21", "t+", "D1, side with the ring")
        d.place("C9", "B", p1="c40", p2="c42")
        d.parts += electrolytic(42, 40, yb + ROWS["c"], 1.55, "C9", "470µ")
        d.rail("B", "a40", "t+", "C9 +")
        d.rail("B", "a42", "t-", "C9 −")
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
    boards = [b for b, steps in (("A", ("2-buttons", "4-sensor")), ("B", ("1-screen", "3-sound", "5-supply"))) if d.on(*steps)]
    top = -8 if d.on("4-sensor") else -1.5
    if "A" not in boards:
        top = ESP_TOP - 3.2
    bottom = BOARD_Y["B"] + (31 if d.on("3-sound") else 29) if "B" in boards else ESP_BOTTOM + 4
    top -= 3
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-2.6*P} {top*P} {68*P} {(bottom-top)*P}" '
           f'width="{68*P}" height="{(bottom-top)*P:.0f}" font-family="Helvetica, Arial, sans-serif">',
           rect(-2.6, top, 68, bottom - top, "#ffffff", 0),
           text(-0.5, top + 1.3, STEPS[d.step], 28, anchor="start", bold=True),
           text(64.5, top + 1.3, "Red: 5 V · Orange: 3.3 V · Black: GND · Other colours: signals", 14, "#555", "end")]
    for b in boards:
        out += draw_board(b)
    out += draw_esp() + d.parts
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
