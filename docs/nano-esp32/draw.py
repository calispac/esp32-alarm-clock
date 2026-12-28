#!/usr/bin/env python3
"""Draw the breadboard wiring for the Arduino Nano ESP32, from the drawings of the current board.

    python3 docs/nano-esp32/draw.py

Only the end of the wires on the ESP32 changes: the parts and the holes come from docs/breadboard/draw.py. Exits with an
error if a pin is used twice, or differs from esphome/alarm-clock-nano.yaml.
"""
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "breadboard"))
import draw  # noqa: E402

# Seen from above, with the USB socket on the right. Name on the board -> GPIO of the chip.
ANALOG = "D13 3V3 B0 A0 A1 A2 A3 A4 A5 A6 A7 VBUS B1 GND VIN".split()  # towards board A
DIGITAL = "D12 D11 D10 D9 D8 D7 D6 D5 D4 D3 D2 GND RST RX0 TX1".split()  # towards board B
GPIO = {"RX0": 44, "D2": 5, "D3": 6, "D4": 7, "D5": 8, "D6": 9, "D7": 10, "D8": 17, "D9": 18, "D10": 21, "D11": 38,
        "D12": 47, "D13": 48, "A0": 1, "A1": 2, "A3": 4, "A4": 11, "A5": 12, "A6": 13, "A7": 14}

# Pin of the current board -> pin of the Nano, lane of its wire, and column where it goes around the board, if it does.
MOVES = {
    "VIN": ("VBUS", 0, 19), "3V3": ("3V3", 1, None),
    "D25": ("D2", 2, None), "D27": ("D3", 3, None), "D26": ("D4", 4, None),
    "D22": ("D5", 8, None), "D19": ("D6", 7, None), "D18": ("D7", 6, None),
    "D5": ("D8", 5, None), "D17": ("D9", 4, None), "D16": ("D10", 3, None), "D4": ("D11", 2, None),
    "D15": ("D13", 0, 41.5), "D21": ("D12", 0, 42.5),
    "D13": ("RX0", 0, 22), "D14": ("A7", 3, None), "D33": ("A6", 4, None), "D32": ("A5", 5, None),
    "D35": ("A4", 5, None), "VP": ("A3", 4, None), "D34": ("A1", 3, None), "D23": ("A0", 2, None),
}
FAR_LANE = {"D15": 1, "D21": 1, "D13": 2}  # lane on the other side of the board, for the wires that go around it
STEPS = {  # file: (step of the current board, title)
    "1-sound": ("3-sound", "Step 1: sound only, 5 wires on the Nano"),
    "2-screen": ("1-screen", "Step 2: screen"),
    "3-buttons": ("2-buttons", "Step 3: buttons"),
    "4-sensor": ("4-sensor", "Step 4: temperature and humidity"),
    "complete": ("complete", "Complete wiring with the Nano ESP32"),
}


def on(self, *steps):
    """The 5 V supply is not part of this trial."""
    return self.step in steps or (self.step == "complete" and steps != ("5-supply",))


draw.Drawing.on = on


def move(wire):
    """The same wire, from the pin of the Nano."""
    (_, pin, row), to, color, via, label = wire
    up = lambda lane: draw.ESP_TOP - 1.6 - lane * 0.8
    down = lambda lane: draw.ESP_BOTTOM + 1.6 + lane * 0.7
    x2 = draw.xy(to)[0]
    if pin == "GND":
        start = ("ESP", "GND", "J5" if to[0] == "A" else "J6")
        x1 = draw.xy(start)[0]
        return start, to, color, [] if x1 == x2 else [(x1, down(1)), (x2, down(1))], label
    new, lane, side = MOVES[pin]
    start = ("ESP", new, "J5" if new in ANALOG else "J6")
    x1 = draw.xy(start)[0]
    near, far = (up, down) if start[2] == "J5" else (down, up)
    if side is None or side == x2:
        via = [(x1, near(lane)), (x2, near(lane))]
    else:
        via = [(x1, near(lane)), (side, near(lane)), (side, far(FAR_LANE[pin])), (x2, far(FAR_LANE[pin]))]
    return start, to, color, via, label


def draw_nano():
    x, y, text, rect = draw.ESP_X, draw.ESP_TOP, draw.text, draw.rect
    out = [rect(x - 1.2, y - 0.9, 17, 11.8, "#0b6e78", 0.4),
           rect(x + 13.4, y + 3.3, 3.2, 3.4, "#b9bcc2", 0.3), text(x + 15, y + 5, "USB", 12, rotate=90, bold=True),
           rect(x + 0.2, y + 2.6, 5.6, 4.8, "#c9ccd1", 0.2), text(x + 3, y + 5, "NORA-W106", 12, bold=True),
           text(x + 9.6, y + 5, "Arduino Nano ESP32", 14, "#fff", bold=True)]
    used = {new for new, *_ in MOVES.values()} | {"GND"}
    for names, py, ty in ((ANALOG, y, y + 0.55), (DIGITAL, y + 10, y + 9.45)):
        for i, n in enumerate(names):
            px = x + 14 - i
            out += [rect(px - 0.3, py - 0.3, 0.6, 0.6, "#d9b85c" if n in used else "#7f8a8c", 0.05),
                    text(px, ty, n, 11, "#fff" if n in used else "#8fb9bd", "start" if py == y else "end", 90)]
    return out


draw.draw_esp = draw_nano


def check():
    pins = [new for new, *_ in MOVES.values()]
    assert len(set(pins)) == len(pins), "a pin of the Nano is used twice"
    assert {p for p in pins if p not in ("VBUS", "3V3")} == set(GPIO), "MOVES and GPIO do not have the same pins"
    # Each function has a name in both firmware files: its pin must move as in MOVES.
    def firmware(file):
        found, item = {}, ""
        for line in (HERE.parents[1] / "esphome" / file).read_text(encoding="utf-8").splitlines():
            line = line.split("#")[0]
            if m := re.match(r"\s*(?:- )?(?:id|platform): (\w+)", line):
                item = m[1]
            if m := re.match(r"\s*(\w*pins?): (.*GPIO.*)", line):
                found[item, m[1]] = [int(n) for n in re.findall(r"GPIO(\d+)", m[2])]
        return found
    old, new = firmware("alarm-clock.yaml"), firmware("alarm-clock-nano.yaml")
    assert old.keys() == new.keys(), old.keys() ^ new.keys()
    moved = {(a, b) for k in old for a, b in zip(old[k], new[k], strict=True)}
    expected = {(36 if k == "VP" else int(k[1:]), GPIO[n]) for k, (n, *_) in MOVES.items() if n in GPIO}
    assert moved == expected, f"the firmware and the drawings differ: {moved ^ expected}"


def main():
    check()
    names = {36 if k == "VP" else int(k[1:]): n for k, (n, *_) in MOVES.items() if n in GPIO}
    drawings = {file: draw.build(step) for file, (step, _) in STEPS.items()}  # still with the pins of the current board
    draw.J5, draw.J6 = ANALOG, DIGITAL
    rows = []
    for file, (step, title) in STEPS.items():
        d = drawings[file]
        old_wires = d.wires
        d.wires = [move(w) if w[0][0] == "ESP" else w for w in old_wires]
        draw.STEPS[step] = title
        svg = re.sub(r">GPIO(\d+)<", lambda m: f">{names[int(m[1])]}<", draw.svg(d))
        (HERE / f"{file}.svg").write_text(svg, encoding="utf-8")
        if file != "complete":
            for old, new in zip(old_wires, d.wires):
                if old[0][0] != "ESP":
                    continue
                pin, start = old[0][1], new[0][1]
                line = f"| {new[4]} | {pin} | **{start}** | {GPIO.get(start, '')} | {draw.name(new[1])} |"
                if line not in [r for _, r in rows]:
                    rows.append((title, line))
    text = ["# Wires to move to the Nano ESP32", "",
            "Only the end on the ESP32 moves. All the other wires stay as in the [list of every wire](../breadboard/wires.md).", ""]
    for _, title in list(STEPS.values())[:-1]:
        text += [f"## {title}", "", "| Wire | Pin of the current ESP32 | Pin of the Nano | GPIO | Other end, does not move |",
                 "|---|---|---|---|---|", *(line for t, line in rows if t == title), ""]
    (HERE / "wires.md").write_text("\n".join(text), encoding="utf-8")
    print(f"{len(STEPS)} drawings, {len(rows)} wires to move.")


if __name__ == "__main__":
    main()
