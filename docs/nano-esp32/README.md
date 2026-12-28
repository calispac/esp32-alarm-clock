# Trial of the Arduino Nano ESP32

The Nano ESP32 has 8 MB of PSRAM, which the current board lacks. That leaves room for Music Assistant (Sendspin) in
48 kHz with a buffer of 1 MB, instead of 16 kHz and 32 kB. This is a trial on the breadboard: the boards and the
enclosure do not change.

**It may not stop the cuts in the sound.** On the current board the direct radio cuts too, and the cause is not
known: Wi-Fi, power supply and wiring are still possible. Step 1 tells quickly, with only five wires to move.

Not tried on the real board yet: keep another alarm clock.

## Before you start

- **The name on the board must be "Nano ESP32".** A Nano 33 IoT has almost the same shape, but does not work here.
- **Power: the USB socket of the Nano only.** Leave the 5 V supply of the breadboard unplugged during the whole trial.
  VBUS then gives the 5 V of the USB cable to the screen and the amplifier. VIN would not: it is an input.
- **3.3 V only on the other pins.** 5 V on any of them can destroy the board.
- Unplug the current ESP32 before you move wires, and leave it unplugged while the Nano runs.
- Follow the names printed on the Nano. In the drawings, its USB socket is on the right.

The [list of the wires to move](wires.md) has one table per step. Only their end on the ESP32 moves, so you can go back to
the current board by moving the same wires back.

## Flash the Nano

1. Compile `alarm-clock-nano.yaml` in the ESPHome Device Builder, and download the **Factory image**. It uses the same secrets
   as the current clock.
2. With no wire on the Nano, connect it to the computer by USB.
3. Join **B1** and **GND** with a wire: the LED turns green. Press the button of the board, then remove the wire: the LED
   stays purple. On some early boards these colours are blue and yellow.
4. Open [web.esphome.io](https://web.esphome.io) in Chrome or Edge, connect, and install the file.
5. Press the button of the board. Home Assistant finds a new device, "Alarm Clock Nano", next to the current one.

This replaces the program and the bootloader of Arduino. Arduino explains how to
[put them back](https://support.arduino.cc/hc/en-us/articles/9810414060188-Reset-the-Arduino-bootloader-on-the-Nano-ESP32).

## 1. Sound only

Move the 5 wires of the first table. Also take out the wire between LCD VDD (B f34) and the + rail: the screen is not
connected to the Nano yet, and must stay off.

![Sound wiring](1-sound.svg)

Use the **same USB charger, cable and place** as the current clock, so that only the board changes. Play a station for
30 minutes, then Music Assistant for 30 minutes, with the log open.

| Result | What it means |
|---|---|
| Both play without a cut | The Nano helps: go on with step 2 |
| Both cut | The board is probably not the cause. Try another charger and cable, then a place closer to the router |
| Only Music Assistant cuts | Look at Sendspin or the Music Assistant server |

At each start, the log says why the board last restarted (`Reset Reason`). A brownout there means that the power supply is too weak.

## 2. Screen

Put the wire of LCD VDD back.

![Screen wiring](2-screen.svg)

The yellow LED of the Nano is on the same pin as the backlight (D13), so it may light up with it.

## 3. Buttons

![Button wiring](3-buttons.svg)

## 4. Temperature and humidity

![DHT22 wiring](4-sensor.svg)

## Complete

![Complete wiring](complete.svg)

## Why these pins

The clock needs 20 pins and the Nano has 22. The two left free are A2 (GPIO3), read by the chip when it starts, and TX1 (GPIO43),
where the chip writes messages when it starts. B0 and B1 (GPIO46 and GPIO0) also choose how it starts, so nothing is connected
to them. The PSRAM, the flash memory and USB use pins that are not on the headers.

## Later: power from the 5 V supply of the clock

To decide before the main board is drawn again. Nothing here is tested.

- **USB-C, the simplest:** power the clock through the socket of the Nano, with VBUS for the screen and the amplifier, as in this trial.
- **VIN:** Arduino recommends 6 to 21 V. The shop page also gives 5 to 18 V, and the converter of the board needs at least 4.5 V.
  A 5 V supply may therefore work, but with little margin, and even less after the diode D1. The screen and the amplifier would take their
  5 V from the supply, because VBUS gives nothing when the board runs on VIN.
- **Not the VBUS pin:** Arduino describes it only as an output.

Sources: [datasheet](https://docs.arduino.cc/resources/datasheets/ABX00083-datasheet.pdf),
[VBUS on the Nano boards](https://support.arduino.cc/hc/en-us/articles/360014779679-Supply-USB-power-via-the-VUSB-VBUS-or-5V-pin-on-Nano-boards),
[B0 and B1](https://support.arduino.cc/hc/en-us/articles/9625819325212-About-the-B1-and-B0-pins-on-the-Nano-ESP32),
[shop page](https://store-usa.arduino.cc/nano-esp32),
[minimum voltage of the converter](https://forum.arduino.cc/t/could-esp32-be-powered-by-less-than-5v/1190430).

## Change the drawings

[`draw.py`](draw.py) makes the drawings and the list of wires from those of the [current board](../breadboard). It stops if a pin
differs from [`alarm-clock-nano.yaml`](../../esphome/alarm-clock-nano.yaml).
