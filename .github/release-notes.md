## Build your own clock

**Not tested on real hardware yet.** Read the [known issues](https://github.com/calispac/esp32-alarm-clock/blob/@TAG@/README.md#known-issues)
before you order or print anything, and keep another alarm clock.

The [README](https://github.com/calispac/esp32-alarm-clock/blob/@TAG@/README.md) of this version has the bill of materials and the assembly steps.

### 1. Check the size of your parts

Print `boards-print-1-to-1.pdf` at **100 %** ("actual size", not "fit to page"). It has the front and the back of each board.
Measure one of the two ESP32 pin rows: 35.6 mm from the centre of the first pin to the centre of the last one. If it
differs, change the print settings.

Then place your real parts on the paper. The pins must fall on the holes, above all for the ESP32, the LCD, the amplifier and
the push buttons. If something does not fit, do not order the boards.

### 2. Order the boards

Each `pcb-*.zip` below is one board, and you need one of each. Send each zip file, without unpacking it, to a PCB
manufacturer such as JLCPCB, PCBWay or Aisler, as a separate design. Use these settings:

- 2 layers, FR-4, 1.6 mm thick, 1 oz copper
- Surface finish: lead-free HASL
- Any colour, no stencil, no assembly: you solder all the parts by hand

Look at the preview before you pay: it must show the outline of the board, its holes and the text.

### 3. Print the box

Open each `.3mf` file below in your slicer (PrusaSlicer, Bambu Studio, Cura...). PLA or PETG, 0.2 mm layers, 3 walls and
15 % infill are a good start.

| File | How to place it |
|---|---|
| `alarm-clock-Body.3mf` | Front face on the bed, open back up. Add supports for the openings if your slicer asks for them. |
| `alarm-clock-Closing.3mf` | Flat, with the engraved text up. No support. |
| `alarm-clock-Caps.3mf` | As it opens, with the logos on the bed. No support. |
| `alarm-clock-SpeakerRing.3mf` | As it opens. No support. |
| `alarm-clock-Spacer.3mf` | As it opens, standing on its closed end. No support; add a brim if it does not stick. |

The body needs a printer bed of at least 180 x 70 mm. Print one cap first and try it on a push button.

### 4. Flash the ESP32

Unpack `esphome.zip`, which has all the files of the firmware. You need them all, not only `alarm-clock.yaml`.

1. Install Python, then ESPHome: `pip install esphome==@ESPHOME_VERSION@`
2. Copy `secrets.example.yaml` to `secrets.yaml`. Enter your Wi-Fi name, its password and a key made with `openssl rand -base64 32`.
3. If you like, change the radio stations and the time zone at the top of `alarm-clock.yaml`.
4. **Unplug the 5 V supply of the clock**, then connect the ESP32 to your computer by USB.
5. In the unpacked folder, run `esphome run alarm-clock.yaml` and choose the USB port. If it does not connect, hold the BOOT
   button of the ESP32 while it tries.
6. Home Assistant finds the clock on your network. Add it with the key from step 2.

The next updates can go over Wi-Fi, with the same command.

With the ESPHome Device Builder of Home Assistant, copy the files to its `esphome` folder instead. If you already have a
`secrets.yaml` there, add the three lines to it.
