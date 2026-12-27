# ESP32 Alarm Clock

A Wi-Fi radio alarm clock built around an ESP32. It shows the time (NTP), temperature and
humidity on a 16x2 LCD, has two alarms, and plays Swiss web radio stations.

Work in progress: see [Known issues](#known-issues) before building one.

## Repository layout

| Folder | Content |
|---|---|
| [`firmware/`](firmware) | Source code (PlatformIO, Arduino framework) |
| [`esphome/`](esphome) | ESPHome prototype for Home Assistant (no alarms yet) |
| [`3d/`](3d) | Enclosure: FreeCAD source, printable 3MF files, STEP export |
| [`kicad/`](kicad) | Schematic and PCB (KiCad) |

## Bill of materials

| Qty | Part | Reference on the schematic |
|---|---|---|
| 1 | ESP32-S NodeMCU development board (ESP-WROOM-32, USB-C) | J5, J6 |
| 1 | 16x2 character LCD, HD44780 compatible, 5 V (WC1602A) | DS1 |
| 1 | DHT22 (AM2302) temperature and humidity sensor | U5 |
| 1 | Adafruit MAX98357A I2S amplifier breakout | J2 |
| 1 | Small 4 to 8 ohm speaker | not on the schematic |
| 7 | Push button, C&K PVA1 series | SW1 to SW7 |
| 1 | 10 kohm potentiometer, Alps RK09 (LCD contrast) | RV1 |
| 8 | 1 kohm resistor | R2 to R9 |
| 2 | 100 kohm resistor | R1, R10 |
| 1 | 220 ohm resistor | R11 |
| 7 | 0.1 uF ceramic capacitor | C1 to C7 |
| 2 | 1x16 female header, 2.54 mm | J5, J6 |
| 1 | 1x7 female header, 2.54 mm | J2 |
| 4 | M2 screw | H1 to H4 |
| 1 | 5 V USB power supply and USB-C cable | not on the schematic |
| 1 | 3D-printed enclosure: body, closing, speaker grid | `3d/*.3mf` |

The current firmware also expects an analog keypad and a light sensor, which are not on the PCB.

## Build and flash the firmware

You need [PlatformIO](https://platformio.org/install/cli).

```sh
cd firmware
cp include/secrets.example.h include/secrets.h   # then enter your Wi-Fi name and password
pio run -t upload
pio device monitor
```

`secrets.h` is ignored by git. Never commit it.

## Try the ESPHome prototype

This prototype may replace the C++ firmware. It tests the sound, screen, buttons and
DHT22 on the ESP-WROOM-32 board. It has no alarms yet. The wiring is the same as the
[C++ firmware](#firmware-pinout), except the buttons below.

```sh
pip install esphome
cd esphome
cp secrets.example.yaml secrets.yaml   # then enter your own values
esphome run alarm-clock.yaml           # first time: with the board plugged in by USB
```

`secrets.yaml` is ignored by git. Never commit it.

The clock gets its time and time zone from Home Assistant. When it is down, the clock asks an internet
time server, then your router (if the router provides the time). If you live outside Switzerland, also set
`timezone` at the top of `alarm-clock.yaml`: it is used when Home Assistant is not available.

Each button has its own pin and connects it to GND:

| Button | GPIO | Action |
|---|---|---|
| On/Off | 34 | Start or stop the radio |
| Set | 35 | None yet, reserved for the alarms |
| Volume up | 32 | Louder |
| Volume down | 33 | Quieter |
| Previous | 14 | Previous station |
| Next | 23 | Next station |
| Brightness | 13 | Dim the screen |

The clock is also a [Sendspin](https://www.sendspin-audio.com) speaker for Music Assistant 2.11 or newer,
which finds it on the network by itself. This is experimental on the ESP-WROOM-32: without PSRAM the buffer
is very small, so the sound is limited to 24 kHz and may still skip.

GPIO 34 and 35 need an external pull-up resistor to **3.3 V** (never 5 V), such as 10 kohm. The other
pins use the internal pull-up.

## Tests

Unit tests run on your computer, without a board. You need a C++ compiler (such as g++).

```sh
cd firmware
pio test -e native
```

GitHub Actions runs these tests and builds the firmware and the ESPHome prototype on every
pull request.

## Firmware pinout

| Function | GPIO |
|---|---|
| LCD RS, EN, D4, D5, D6, D7 | 19, 18, 5, 17, 16, 4 |
| LCD backlight | 15 |
| DHT22 data | 21 |
| Amplifier DOUT, BCLK, LRC | 25, 27, 26 |
| Analog keypad | 34 |
| Light sensor | 35 |

## Known issues

**Do not manufacture the PCB as it is.**

- The PCB does not follow the schematic yet. In the schematic, the buttons are pulled up to 3.3 V and Next
  (SW6) is on GPIO 23. On the PCB, they are still pulled up to 5 V, which ESP32 pins do not accept, and
  Next is still on GPIO 12, which can stop the ESP32 from starting.
- The DHT22 data line (R2) is still pulled up to 5 V.
- Pin 3 of J5 is connected to 5 V. On common 30-pin ESP32 boards, this pin is GPIO39 (VN).
- The amplifier connector J2 is not connected on the PCB.
- The C++ firmware reads one analog keypad, while the schematic and the ESPHome prototype use one pin per
  button.
- BCLK and LRC of the amplifier are swapped between the schematic (26, 27) and both firmwares (27, 26).
- `kicad/alarm-clock-buttons` is an empty project.

## License

GPL v3, see [LICENSE](LICENSE). The libraries in `firmware/lib/` and the Adafruit files in
`kicad/adafruit/` keep their own licenses.
