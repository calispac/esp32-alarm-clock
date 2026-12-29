## Build your own clock

**Little tested: keep another alarm clock.** Read the [known issues](https://github.com/calispac/esp32-alarm-clock/blob/@TAG@/README.md#known-issues)
before you order or print anything.

- **Tried on a real Arduino Nano ESP32, powered by USB:** the radio, for about 13 minutes without a
  cut, the titles of the stations, and Music Assistant, for 34 minutes with one short cut at the start.
- **Experimental:** playing from Music Assistant (Sendspin). The sound may crackle, skip or stop.
- **Tested on a computer only:** the alarms.
- **Tried on a breadboard, on a 5 V supply:** an hour of radio without a restart, at 79 % of the volume. Full volume was only
  tried for a few minutes. The loudness went up and down, and the cause is not known.
- **Not confirmed on a real clock yet:** the 6 brightness levels, the volume and the ringing time on the screen, the sunrise
  of the RGB LED, and the slower scrolling.
- **Never made:** the two boards and the box.

**Use a 5 V supply of 2 A or more, never 6 to 9 V:** the amplifier and the screen are directly on this line and need 5 V.

This firmware runs only on the Arduino Nano ESP32. The releases up to v0.2.0-alpha.1 were for an ESP-WROOM-32 board: neither
their firmware nor their main board fits the Nano.

The [README](https://github.com/calispac/esp32-alarm-clock/blob/@TAG@/README.md) of this version has the bill of materials and the assembly steps.

### New since v0.3.0-beta.1

- **Boards:** the holes now fit common 1/4 W resistors. Do not order the boards of v0.3.0-beta.1. D1 is a 1N5817.
- **Box:** `alarm-clock-stl.zip` has one STL file per part, for print services.
- **Alarms:** the sound rises for one minute, and the RGB LED of the Nano makes a sunrise. The screen goes to full brightness
  and shows for how long the alarm has been ringing.
- **Screen:** the title sent by the radio station, one bell per alarm, the volume after a press, 6 brightness levels, a colon
  that blinks 1 second on and 1 second off, and a slower scrolling text.
- **Home Assistant:** the RGB LED of the Nano is a light.

### 1. Check the size of your parts

Print `boards-print-1-to-1.pdf` at **100 %** ("actual size", not "fit to page"). It has the front and the back of each board.
Measure one of the two pin rows of the Nano: 35.6 mm from the centre of the first pin to the centre of the last one. If it
differs, change the print settings.

Then place your real parts on the paper. The pins must fall on the holes, above all for the Nano, the LCD, the amplifier and
the push buttons. If something does not fit, do not order the boards.

### 2. Order the boards

**You can order both boards once your parts fit the paper**, but nobody has made them yet. The main board,
`pcb-esp-alarm-clock.zip`, feeds the Nano with about 4.5 V on VIN, where Arduino recommends at least 6 V. This worked for an hour
[on a breadboard](https://github.com/calispac/esp32-alarm-clock/blob/@TAG@/docs/breadboard/README.md#5-5-v-supply), but was not
tested for long at full volume.

Each `pcb-*.zip` below is one board, and you need one of each. Send each zip file, without unpacking it, to a PCB
manufacturer such as JLCPCB, PCBWay or Aisler, as a separate design. Use these settings:

- 2 layers, FR-4, 1.6 mm thick, 1 oz copper
- Surface finish: lead-free HASL
- Any colour, no stencil, no assembly: you solder all the parts by hand

Look at the preview before you pay: it must show the outline of the board, its holes and the text.

### 3. Print the box

The body and the back plate are made for the 5 V jack of the main board. Nobody has printed the box yet.

**With a print service**, unpack `alarm-clock-stl.zip` and send its 12 files, one of each: many services refuse 3MF files, or
several parts in one file. The dimensions are in millimetres.

**With your own printer**, open each `.3mf` file below in your slicer (PrusaSlicer, Bambu Studio, Cura...). PLA or PETG, 0.2 mm layers, 3 walls and
15 % infill are a good start.

| File | How to place it |
|---|---|
| `alarm-clock-Body.3mf` | Front face on the bed, open back up. Add supports for the openings if your slicer asks for them. |
| `alarm-clock-Closing.3mf` | Flat, with the engraved text up. No support. |
| `alarm-clock-Caps.3mf` | As it opens, with the logos on the bed. No support. |
| `alarm-clock-SpeakerRing.3mf` | As it opens. No support. |
| `alarm-clock-SpeakerGrille.3mf` | As it opens, flat side on the bed. No support. |

The body needs a printer bed of at least 180 x 77 mm. Print one cap first and try it on a push button.

### 4. Flash the Arduino Nano ESP32

`alarm-clock-esphome.tar.gz` has all the files of the firmware, ready for the ESPHome Device Builder of Home Assistant. It
needs ESPHome @ESPHOME_VERSION@ or newer.

1. Download `alarm-clock-esphome.tar.gz` and do not unpack it. Safari may unpack it by itself: use another browser if so.
2. In the Device Builder, choose **Create device**, **Advanced set up options**, **Import from file**, then the file.
3. Open **Secrets** in the menu at the top right and add these three lines with your own values. Keep the lines you already have.

   ```yaml
   wifi_ssid: "your-wifi-name"
   wifi_password: "your-wifi-password"
   api_key: "your-key"
   ```

   Make the key with `openssl rand -base64 32`. Until you add these lines, an error about the secrets is normal.
4. If you like, change the radio stations and the time zone at the top of `alarm-clock.yaml`.
5. On `Alarm Clock`, press the install button (an arrow pointing up), then choose **Advanced options**, **Download firmware
   binary** and **Factory image**.
6. **Unplug the 5 V supply of the clock**, then connect the Nano to your computer by USB. The first time, join its pins **B1**
   and **GND** with a wire, press its button, then remove the wire: the LED stays purple (yellow on some early boards).
7. Open [web.esphome.io](https://web.esphome.io) in Chrome or Edge, connect to the Nano and install the file you downloaded.
   Then press the button of the Nano.
8. Home Assistant finds the clock on your network. Add it with the key from step 3.

After that, the Device Builder can install over Wi-Fi. To move to a newer release, import its file in the same way and
tick all the existing files to overwrite them. This also replaces your own changes, such as the radio stations, but not your secrets.

If the Device Builder still lists `alarm`, `alarm_day` and `alarms`, they come from an older version. Delete them once the
new files are imported and `alarm-clock.yaml` has the line `alarms: !include alarm-clock/alarms.yaml`.

**Without Home Assistant**, unpack the file, write the three lines above in a new `secrets.yaml` next to `alarm-clock.yaml`,
then connect the Nano as in step 6 and run:

```sh
pip install esphome==@ESPHOME_VERSION@
esphome run alarm-clock.yaml
```
