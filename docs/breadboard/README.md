# Breadboard wiring

Two 830-point breadboards, with the Arduino Nano ESP32 between them. **Board A runs on 3.3 V, board B on 5 V:** never
join their + rails. They share GND through the Nano.

Build one step at a time, with the USB cable and the 5 V supply unplugged. Parts and wires keep the same holes in every drawing,
so each step adds to the previous one. One wire moves, in step 5. The [list of every wire](wires.md) gives the exact holes.

## Before you start

- **Board:** the name printed on it must be "Nano ESP32". A Nano 33 IoT has almost the same shape, but does not work here.
- **Firmware:** [flash the Nano](../../README.md#build-and-flash-the-firmware) first, over USB, with no wire on it.
- **Power, steps 1 to 4:** the USB socket of the Nano only. The pin VBUS then gives the 5 V of the USB cable to the screen and the
  amplifier.
- **3.3 V only on the other pins of the Nano.** 5 V on any of them can destroy it.
- **Nano:** it sits next to the boards, on female jumper wires, or on a small breadboard of its own. In the drawings its
  USB socket is on the right. Follow the names printed on it.
- **Rails:** some breadboards cut the power rails in the middle. The short jumpers at columns 31 to 33 join both halves.
- **Buttons:** TS-D001, 6 x 6 mm. Their legs must come out towards rows *e* and *f*, across the gap. Turned by a quarter,
  a button would always be pressed.
- **Q1:** drawn with the pins E, B, C from left to right, the flat side facing you. Some 2N2222A are C, B, E: check yours with a
  multimeter, and turn it around if needed. The base stays in the middle.
- **DHT22:** drawn as a module with three pins: GND, VCC, DATA from left to right, with the sensor facing you. Follow the
  names if yours has another order. Most modules have their own resistor: then leave R2 out.
- **Amplifier:** drawn as the Adafruit board. Other MAX98357A boards may have another pin order: follow the names. GAIN and SD stay
  free (9 dB gain).

## 1. Sound

Only five wires on the Nano: play a radio station for a while before you go on. If the sound cuts, try another charger and
cable, then a place closer to the router. If the screen is already on the breadboard, take out the wire between LCD VDD (B f34) and the
+ rail until step 2: without its signals, the screen must stay off.

![Amplifier wiring](1-sound.svg)

## 2. Screen

There is no potentiometer: set the contrast in Home Assistant, with the "Contrast" setting of the clock.
C8 has a direction: the stripe is the minus side. It is the same for every capacitor of the clock.
The yellow LED of the Nano is on the same pin as the backlight (D13), so it lights up with it.

![Screen wiring](2-screen.svg)

## 3. Buttons

The snooze bar of the clock presses three buttons in parallel. One is enough here (SW8).
The capacitors are optional: the firmware already filters the bounces of the buttons. R10b and C8b are R10 and C8 of the buttons board: the main board has its own R10 and C8.

![Button wiring](3-buttons.svg)

## 4. Temperature and humidity

![DHT22 wiring](4-sensor.svg)

## 5. 5 V supply

The main board feeds the Nano in this way, on VIN. Arduino recommends 6 to 21 V there, and here it gets about 4.5 V,
measured at full volume with a supply of 5.12 V. Its converter, an MP2322, is
[made for 3 to 22 V](https://www.monolithicpower.com/en/mp2322.html).

**Tested so far:** an hour of radio without a restart, at 79 % of the volume, with a 1N5819 for D1. Full volume was only tried
for a few minutes at a time. The loudness went up and down, and the cause is not known: the supply was probably a 1 A one.

**Use a 5 V supply of 2 A or more, never 6 to 9 V:** the amplifier and the screen are directly on this line and need 5 V. For
D1, a 1N5819 instead of a 1N5817 goes in the same way and loses a little more voltage.

With the supply and the USB cable unplugged:

1. **Move the red wire of the Nano from VBUS to VIN.** Never put a supply on VBUS: it would send current to the computer.
2. Find the +5 V wire of the supply with a multimeter.
3. Check that the ring of D1 is at column 21, and the stripes (minus side) of C9 and C10 at columns 42 and 24. A capacitor can burst when it is
   the wrong way round.
4. Plug in the supply, and measure between the + rail of board B and GND, with the radio at full volume: about 4.5 V. If it
   is much lower, try another supply or shorter wires. The screen may turn pale before the Nano has any trouble.
5. Let the radio play for an hour at full volume, and follow the log over Wi-Fi. Every 10 seconds it has a `diag` line such as
   `Up 3600 s (reset reason 1)`. The time after `Up` must never start again from 0. If it does and the reason is 9, the
   voltage fell too low.

Use the supply **or** the USB cable, never both.

![5 V supply wiring](5-supply.svg)

## Complete

![Complete wiring](complete.svg)

## Why these pins

The clock needs 20 pins and the Nano has 22. The two left free are A2 (GPIO3), read by the chip when it starts, and TX1 (GPIO43),
where the chip writes messages when it starts. B0 and B1 (GPIO46 and GPIO0) also choose
[how it starts](https://support.arduino.cc/hc/en-us/articles/9625819325212-About-the-B1-and-B0-pins-on-the-Nano-ESP32), so nothing
is connected to them.

## Change the drawings

[`draw.py`](draw.py) makes the drawings and the wire list. It needs only Python, and stops if a drawing does not
match the schematics of the two boards. Its first lines give the commands.
