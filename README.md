# ESP32 Alarm Clock

A Wi-Fi radio alarm clock built around an Arduino Nano ESP32. It shows the time (NTP), temperature and
humidity on a 16x2 LCD, has two alarms, and plays Swiss web radio stations.

Work in progress: see [Known issues](#known-issues) before building one.

![The clock in 3D](docs/enclosure-3d.png)

## Repository layout

| Folder | Content |
|---|---|
| [`esphome/`](esphome) | Firmware (ESPHome), for Home Assistant |
| [`docs/breadboard/`](docs/breadboard) | Breadboard wiring, step by step |
| [`3d/`](3d) | Enclosure: FreeCAD source, printable 3MF files |
| [`kicad/`](kicad) | Main board: schematic and PCB (KiCad), see the [schematic as an image](docs/schematic-main.png) |
| [`kicad/alarm-clock-buttons/`](kicad/alarm-clock-buttons) | Buttons board, see the [schematic as an image](docs/schematic-buttons.png) |

To build one, download the files of the latest [release](https://github.com/calispac/esp32-alarm-clock/releases): boards
to order, enclosure to print and firmware, with the instructions.

## Bill of materials

Every part is through-hole, so you can solder the boards by hand.

| Qty | Part | Reference on the schematics |
|---|---|---|
| 1 | Arduino Nano ESP32, **with headers** (ABX00083). Not a Nano 33 IoT, which looks almost the same | A1 |
| 1 | 16x2 character LCD, HD44780 compatible, 5 V (WC1602A) | DS1 |
| 1 | DHT22 module, 39 x 22 mm, about 10 mm thick with its board, right-angle pins on a short side: GND, VCC, DATA from left to right, facing the sensor | U5 |
| 1 | Adafruit MAX98357A I2S amplifier breakout | J2 |
| 1 | Speaker, 4 ohm, 3 W, 50 mm in diameter, 26 mm high (JS50-1776-1) | not on the schematics |
| 10 | Push button TS-D001, 6 x 6 mm, 4 pins, **6 mm high**, round stem | SW1 to SW10 |
| 9 | 1 kohm resistor, 1/4 W, body of about 6.3 x 2.5 mm like all the resistors | R12 (main), R3 to R10 (buttons) |
| 0 or 1 | 1 kohm resistor, only for a DHT22 module without its own resistor between VCC and DATA. Otherwise leave its place empty | R2 (main) |
| 0 or 1 | 100 kohm resistor, sets the amplifier gain: R1 for 3 dB, R10 for 15 dB, neither for 9 dB | R1, R10 (main) |
| 2 | 220 ohm resistor | R11, R13 |
| 1 | 2N2222A NPN transistor, TO-92 (dims the LCD backlight) | Q1 |
| 8 | 1 uF electrolytic capacitor, 5 x 11 mm. Optional: the firmware already filters the bounces of the buttons | C1 to C8 (buttons) |
| 1 | 10 uF electrolytic capacitor, 4 x 7 mm, or 5 mm in diameter (LCD contrast) | C8 (main) |
| 2 | 220 uF electrolytic capacitor, 5 x 11 mm, 10 V or more | C9, C10 |
| 1 | 1N5817 Schottky diode, DO-41. A 1N5819 also works, but loses up to 0.15 V more | D1 |
| 2 | Thin flexible wire, about 15 cm, from the speaker to the amplifier | not on the schematics |
| 2 | 1x15 female header, 2.54 mm | A1 |
| 1 | 1x7 female header, 2.54 mm | J2 |
| 1 | 1x3 female header, 2.54 mm, and 3 male-female jumper wires, about 20 cm | U5 |
| 1 | 1x16 female header, 2.54 mm, 8.5 mm high, and 1x16 male header | DS1 |
| 2 | 1x10 female header, 2.54 mm, and 10 male-male jumper wires, about 10 cm | J3 (main), J1 (buttons) |
| 20 | M3 x 10 mm Phillips pan head screw, head of 6 mm at most: 4 for the LCD, 4 for the main board, 4 for the buttons board, 4 for the speaker, 4 for the back plate | H1 to H4 (both boards) |
| 1 | Phillips screwdriver PH1, with a shaft at least 70 mm long and at most 6 mm thick | not on the schematics |
| 1 | DC-005 barrel jack, 5.5 x 2.1 mm, about 14 x 9 x 11 mm, 3 through-hole pins | J4 |
| 1 | **5 V** power supply, 2 A or more, never 6 V or 9 V, with a 5.5 x 2.1 mm plug, plus in the centre | not on the schematics |
| 1 | 3D-printed enclosure: body, closing (back plate), 7 button caps, the snooze bar, the speaker grille and the speaker ring | `3d/*.3mf` |
| 6 | Adhesive rubber pad, 12 mm in diameter, **3 mm thick or more** | not on the schematics |

## Assembly

![Exploded view, with simplified shapes for the parts](docs/exploded.png)

The enclosure is 180 x 77 x 66 mm (width, height, depth), and the speaker grille stands out 3.5 mm at the front. The M3 screws cut their own thread in the plastic.

Before you start, [flash the Nano](#build-and-flash-the-firmware): its pins and its USB socket are easier to reach outside the
clock.

1. Solder both [boards](docs/boards.png). On the main board, the 16-pin female header of the LCD goes on the front, all the
   other parts on the back. On the buttons board, the buttons and the capacitors go on the top, the resistors and the
   connector J1 underneath. Lay these 8 capacitors flat in their rectangles, with the plus pin (the long one) at the + sign:
   standing up, they would hit the top of the enclosure. Cut the legs of the buttons to 2 mm at most under the board: the main
   board passes 3 mm below.
2. The 5 V jack (J4) sits at the edge of the main board, its opening towards the outside. **Never plug in a 6 V, 9 V or 12 V supply:**
   the plug is the same, but it can destroy the amplifier and the screen, which are directly on this line.
   Check the pins of the transistor Q1 with a multimeter, and place it by the letters E, B and C on the board. With the
   flat side facing you, a 2N2222A is E-B-C or C-B-E, depending on the maker.
3. **LCD.** Solder the 16-pin male header on its back, the long pins towards the back. Screw the LCD to the four posts behind
   its window, with the header at the top.
4. **Buttons.** Turn the clock upside down. Put the caps and the snooze bar in their holes from the inside, in the order of
   the labels on the buttons board. Seen from the front, the back row is Volume down, Volume up, Previous, Play/Stop, Next.
   The front row is Set, the snooze bar, Brightness. Slide the buttons board straight in, against the posts of the top wall,
   until its front edge enters the three slots behind the front wall. Put the screwdriver through the four
   [holes in the bottom](docs/bottom.png), and screw the board to its posts.
5. **Speaker.** Put the domed grille in its round opening from the inside: the rim of the speaker holds it, without glue.
   Solder two wires to the speaker and put the ring over its magnet, with the slot over the terminals. Push both straight
   into the round collar behind the grille. Tighten the 4 screws little by little, crosswise, until the speaker no longer moves.
6. **Main board.** Plug in the Nano (USB towards the speaker) and the amplifier, and the 10 jumper wires in J3. Slide the board
   in about 4 mm closer to the speaker than its place, until it almost touches the pins of the LCD. Move it away from the
   speaker, so that the 5 V jack comes to its hole, push it onto the pins, and screw it in.
7. Connect the wires of J3 to J1 on the buttons board, pin to pin: 3V3 to 3V3. Connect the speaker to the amplifier.
8. Connect the DHT22 module to U5 by the names of the pins: GND, VCC, DATA. Hold it against the right side, behind the
   speaker, with the sensor on the slots and the pins towards the back. Fix the edges of its board with hot glue.
9. **Back plate.** Set it into the body and screw it in.
10. **Pads.** Stick the 6 pads in the round recesses under the clock, which are 2 mm deep. Four of them hide the holes of the
    screws, the two at the front stop the clock from tipping forward.

![The caps and the snooze bar](docs/caps.png)

The caps rest on the stems of the buttons. Their holes guide them, and a collar keeps them in the enclosure and stops them
from turning. **Print one cap first** and try it in its hole. The enclosure is made for buttons of 6 mm: longer ones do not fit.

The snooze bar rests on three push buttons in parallel: pressing it anywhere closes at least one.

**Power and updates.** After the first upload by USB, ESPHome updates over Wi-Fi. For USB, **unplug the 5 V supply first**: use
one or the other, never both. Then remove the back plate. There are about 28 mm between the USB socket and the amplifier:
unplug the amplifier if your plug and its cable need more.

**Contrast.** Set it in Home Assistant, with the "Contrast" setting of the clock. There is no potentiometer.

## Build and flash the firmware

The firmware uses [ESPHome](https://esphome.io) and runs on the Arduino Nano ESP32, see the [pinout](#pinout). On a real Nano
powered by USB, the radio played for about 13 minutes without a cut, and Music Assistant for 34 minutes with one short cut at
the start. The alarms have only been tested on a computer: keep another alarm clock. The last version for the ESP-WROOM-32 board
is in the [history](https://github.com/calispac/esp32-alarm-clock/tree/9259bae) of this repository.

With the ESPHome Device Builder of Home Assistant, import `alarm-clock-esphome.tar.gz` from the
[release](https://github.com/calispac/esp32-alarm-clock/releases), which has the steps. Or, from the source code:

```sh
pip install esphome
cd esphome
cp secrets.example.yaml secrets.yaml   # then enter your own values
esphome run alarm-clock.yaml           # first time: with the board plugged in by USB
```

`secrets.yaml` is ignored by git. Never commit it.

**The first time only**, the Nano still has the program of Arduino, and must be put in download mode:

1. Connect it by USB, and join its pins **B1** and **GND** with a wire: the LED turns green.
2. Press its button, then remove the wire: the LED stays purple. On some early boards these colours are blue and yellow.
3. Install the firmware, then press the button again.

This replaces the program and the bootloader of Arduino. Arduino explains how to
[put them back](https://support.arduino.cc/hc/en-us/articles/9810414060188-Reset-the-Arduino-bootloader-on-the-Nano-ESP32).

The clock gets its time and time zone from Home Assistant. When it is down, the clock asks an internet
time server, then your router (if the router provides the time). If you live outside Switzerland, also set
`timezone` at the top of `alarm-clock.yaml`: it is used when Home Assistant is not available.

To choose your radio stations, edit the `stations` list at the top of `alarm-clock.yaml` before you flash:
one line per station, with its name and the address of its MP3 stream. The list can have any length. The screen shows
the name of the station, then the title it sends, if any: the song or the programme.

Each button has its own pin and connects it to GND:

| Button | Pin (GPIO) | Action |
|---|---|---|
| Play/Stop | A1 (2) | Start or stop the radio |
| Set | A4 (11) | Set the alarms, see [Alarms](#alarms) |
| Volume up | A5 (12) | Louder |
| Volume down | A6 (13) | Quieter |
| Previous | A7 (14) | Previous station |
| Next | A0 (1) | Next station |
| Brightness | RX0 (44) | Dim the screen: 100, 80, 60, 40, 20, 0 % (off), then 100 % again |
| Snooze bar (three buttons in parallel) | A3 (4) | Snooze while an alarm rings |

### Alarms

There are two independent alarms. Each one has a time, its own days of the week and a switch. Set them in Home
Assistant or on the clock.

On the clock, each press of **Set** shows the next page: time of alarm 1, days of alarm 1, time of alarm 2, days of
alarm 2, then the clock again. It also goes back to the clock after 15 seconds without a press.

```
Alarm 1    07:00      Alarm 1 Wed: yes
On       MTWTF--       M T[W]T F - -
```

| Button | Time page | Days page | While an alarm rings |
|---|---|---|---|
| Play/Stop | Switch the alarm on or off | Add or remove the selected day | Stop (also during a snooze) |
| Set | Next page | Next page | Snooze for 9 minutes |
| Volume up, down | Hour + or - (hold to go faster) | | Snooze |
| Previous, Next | Minute - or + (hold to go faster) | Select a day | Snooze |
| Brightness | Dim the screen | Dim the screen | Snooze |
| Snooze bar | | | Snooze |

- The alarm plays the selected station. The sound rises for one minute, up to the `Alarm volume` set in Home Assistant,
  and again after each snooze. If the radio is silent for 15 seconds, for example without Wi-Fi, the clock beeps
  instead. It stops by itself after one hour.
- While an alarm rings, the second line shows for how long, in minutes and seconds: `Wake up!   02:35`. It starts again
  from `00:00` after each snooze.
- The screen goes to full brightness while an alarm rings, then back to the level it had before, also during a snooze.
- The RGB LED of the Nano makes a small sunrise while an alarm rings: red, orange, then warm white, in the same minute as
  the sound. It stays on until you stop or snooze the alarm, then goes back to what it was before.
- On the clock screen, each alarm that is on has a bell at the bottom right: the last place is alarm 2, the one before
  it is alarm 1. A full bell means that it rings in the next 24 hours, an empty bell that it rings later. The bells are
  hidden while music plays, and while an alarm rings or is snoozed.
- The settings survive a power cut, but the time does not: the clock has no battery. After a power cut **it cannot
  ring until it gets the time** from the network. The screen then shows `Waiting for time`.
- Stopping the radio in Home Assistant does not stop the alarm: use `Stop alarm`.

The snooze time and the other delays are at the top of `alarm-clock/alarms.yaml`.

In Home Assistant, `Alarm 1 days` and `Alarm 2 days` offer the usual choices (every day, Monday to Friday, weekend), and
one switch per day makes any other choice. The clock also has two smaller devices: `Sensors` (temperature and humidity)
and `Player` (radio, station and their buttons).

`RGB light` is the RGB LED of the Nano: choose its colour and brightness in Home Assistant, or switch it off. It is off the
first time. It is one tiny LED at the back of the clock, so it only shows through a translucent enclosure. If green and blue
are swapped, as on [some early boards](https://support.arduino.cc/hc/en-us/articles/9589073738012), swap their two pins in
`alarm-clock.yaml`. The orange LED is on the same pin as the backlight of the LCD and follows it. The green one shows the
power: no program can switch it off.

The clock is also a [Sendspin](https://www.sendspin-audio.com) speaker for Music Assistant 2.11 or newer,
which finds it on the network by itself. **This is experimental:** the sound may crackle, skip or stop. The PSRAM of the Nano
gives it a buffer of 1 MB, for sound in 48 kHz. The alarms do not use it: while an alarm rings or is snoozed, the clock
disappears from Music Assistant, and comes back once the alarm stops.

The colon of the time blinks: 1 second on, 1 second off.

After a press on Volume up or down, the second line shows the volume for 3 seconds, such as `Vol 35 %`. An alarm that
raises the volume by itself does not show it: the screen keeps `Wake up!`.

While Music Assistant plays, the screen shows the time, the time left in the song, and the title, artist and album as
scrolling text. The LCD has no accents: `é` becomes `e`, and letters it does not know become `?`.

All the button pins use the internal pull-up. The resistors of the buttons board go to **3.3 V**, never 5 V.

## Tests

The tests run on your computer, without a board. You need a C++ compiler (such as g++).

```sh
cd esphome
g++ -Wall test_lcd_text.cpp -o /tmp/test && /tmp/test
g++ -Wall test_radio_title.cpp -o /tmp/test && /tmp/test
g++ -Wall test_alarm_days.cpp -o /tmp/test && /tmp/test
```

The alarms are tested on Linux with a fake radio, by pressing the buttons and waiting for the sound:

```sh
cd esphome
esphome compile test_alarms.yaml && python test_alarms.py
```

GitHub Actions runs these tests and builds the firmware on every pull request. It also runs these two
checks when the files change:

- `kicad/check.sh`: the schematics, the boards, and that both match. Needs Docker and jq.
- `freecadcmd 3d/check.py`: the enclosure rebuilds without error and matches the 3MF files. Needs FreeCAD 1.0. After a
  change to the model, run it with `EXPORT=1` to write the 3MF files again.

## Make a release

Push a new tag, with any name. A dash in the name, such as `v1.0-alpha.1`, makes a pre-release:

```sh
git switch main && git pull
git tag v1.0
git push origin v1.0
```

After about 10 minutes, GitHub Actions publishes a release with the files built from that tag: the Gerber and drill files of
each board, a PDF of the boards at real size, the enclosure (3MF files, and one STL file per part) and the firmware for the
ESPHome Device Builder. A pre-release also has a PDF of the breadboard drawings. If a check fails, nothing is published. The
instructions of the release are in [`.github/release-notes.md`](.github/release-notes.md).

## Pinout

| Function | Pin of the Nano | GPIO |
|---|---|---|
| LCD RS, EN, D4, D5, D6, D7 | D6, D7, D8, D9, D10, D11 | 9, 10, 17, 18, 21, 38 |
| LCD backlight | D13 | 48 |
| RGB LED of the Nano: red, green, blue | none | 46, 0, 45 |
| DHT22 data | D12 | 47 |
| LCD contrast | D5 | 8 |
| Amplifier DIN, BCLK, LRC | D2, D3, D4 | 5, 6, 7 |
| 5 V, from D1 | VIN | |
| Buttons | see [above](#build-and-flash-the-firmware) | |

## Known issues

**The 5 V supply has not been tested for long at full volume.** The Nano gets about 4.5 V on VIN, less than the 6 V that
Arduino recommends. [On a breadboard](docs/breadboard/README.md#5-5-v-supply), the radio played for an hour without a restart,
at 79 % of the volume, but only for a few minutes at full volume. The loudness went up and down during this test. The supply was
probably a 1 A one, and the cause is not known.

**The boards and the enclosure have not been built yet.** Before you order them, print
`boards-print-1-to-1.pdf` of the [release](https://github.com/calispac/esp32-alarm-clock/releases) at 100 % scale and place your
parts on the paper. Check above all:

- The two pin rows of the Nano, which are 15.24 mm apart.
- The amplifier: seven pins in a row, in the order Vin, GND, SD, GAIN, DIN, BCLK, LRC. Copies of the Adafruit board may differ.
- The LCD: its metal frame must stand 8.9 mm in front of its board at most, and its 4 holes must take an M3 screw.
- The push buttons: the pins must be 6.5 x 4.5 mm apart, and the buttons 6 mm high, from the board to the top of the stem.
- The 5 V jack: two pins 6 mm apart, and a third one 4.7 mm to the side between them.
- The speaker: the ring fits a rim of 2 to 4 mm and passes over a magnet of up to 46 mm in diameter.

## License

GPL v3, see [LICENSE](LICENSE).

The gear on the back plate is the [open source hardware logo](https://oshwa.org/resources/open-source-hardware-logo/)
by Macklin Chaffee, CC BY-SA.
