# Breadboard wiring

Two 830-point breadboards, with the ESP32 between them. **Board A runs on 3.3 V, board B on 5 V:** never
join their + rails. They share GND through the ESP32.

Build one step at a time, with the USB cable and the 5 V supply unplugged. Parts and wires keep the same holes in every drawing,
so each step adds to the previous one. The [list of every wire](wires.md) gives the exact holes.

## Before you start

- **Firmware:** this wiring is for the [ESPHome prototype](../../README.md#try-the-esphome-prototype). The C++ firmware
  still expects an analog keypad and does not set the contrast.
- **Power:** use USB **or** the 5 V supply of step 5, never both. Unplug the 5 V supply before you plug in the USB
  cable: some ESP32 boards would send its current to the computer.
- **ESP32:** it covers almost every hole of a breadboard, so it sits next to the boards. Use female jumper wires
  on its pins, or an ESP32 expansion board. Follow the names printed on your board.
- **Rails:** some breadboards cut the power rails in the middle. The short jumpers at columns 31 to 33 join both halves.
- **Buttons:** TS-D001, 6 x 6 mm. Their legs must come out towards rows *e* and *f*, across the gap. Turned by a quarter,
  a button would always be pressed.
- **DHT22:** drawn as the bare sensor with four pins. A module with three pins may have another order, and often
  has its own resistor: then leave R2 out.
- **Amplifier:** drawn as the Adafruit board. Other MAX98357A boards may have another pin order: follow the names. GAIN and SD stay
  free (9 dB gain).

## 1. Screen

There is no potentiometer: set the contrast in Home Assistant, with the "Contrast" setting of the clock.
C8 has a direction: the stripe is the minus side.

![Screen wiring](1-screen.svg)

## 2. Buttons

The snooze bar of the clock presses three buttons in parallel. One is enough here (SW8), on the pin marked **VP** (GPIO 36).
R10b and C8b are R10 and C8 of the buttons board: the main board has its own R10 and C8.

![Button wiring](2-buttons.svg)

## 3. Sound

![Amplifier wiring](3-sound.svg)

## 4. Temperature and humidity

![DHT22 wiring](4-sensor.svg)

## 5. 5 V supply

Not needed while the clock runs on USB. Check three things before you plug in the supply:

- With a multimeter, which wire is +5 V.
- The ring of D1 is at column 21.
- The stripe (minus side) of C9 is at column 42. A capacitor of this size can burst when it is the wrong way round.

![5 V supply wiring](5-supply.svg)

## Complete

![Complete wiring](complete.svg)

## Change the drawings

[`draw.py`](draw.py) makes the drawings and the wire list. It needs only Python, and stops if a drawing does not
match the schematics of the two boards. Its first lines give the commands.
