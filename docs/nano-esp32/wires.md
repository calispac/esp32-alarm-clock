# Wires to move to the Nano ESP32

Only the end on the ESP32 moves. All the other wires stay as in the [list of every wire](../breadboard/wires.md).

## Step 1: sound only, 5 wires on the Nano

| Wire | Pin of the current ESP32 | Pin of the Nano | GPIO | Other end, does not move |
|---|---|---|---|---|
| 5 V | VIN | **VBUS** |  | B rail + (column 19) |
| GND | GND | **GND** |  | B rail − (column 25) |
| Amplifier DIN | D25 | **D2** | 5 | B f9 |
| Amplifier BCLK | D27 | **D3** | 6 | B f10 |
| Amplifier LRC | D26 | **D4** | 7 | B f11 |

## Step 2: screen

| Wire | Pin of the current ESP32 | Pin of the Nano | GPIO | Other end, does not move |
|---|---|---|---|---|
| LCD RS | D19 | **D6** | 9 | B f36 |
| LCD E | D18 | **D7** | 10 | B f38 |
| LCD D4 | D5 | **D8** | 17 | B f43 |
| LCD D5 | D17 | **D9** | 18 | B f44 |
| LCD D6 | D16 | **D10** | 21 | B f45 |
| LCD D7 | D4 | **D11** | 38 | B f46 |
| Contrast (R13) | D22 | **D5** | 8 | B a32 |
| Backlight (R12) | D15 | **D13** | 48 | B a58 |

## Step 3: buttons

| Wire | Pin of the current ESP32 | Pin of the Nano | GPIO | Other end, does not move |
|---|---|---|---|---|
| 3.3 V | 3V3 | **3V3** |  | A rail + (column 18) |
| GND | GND | **GND** |  | A rail − (column 25) |
| Brightness | D13 | **RX0** | 44 | A j5 |
| Previous | D14 | **A7** | 14 | A j13 |
| Volume down | D33 | **A6** | 13 | A j21 |
| Volume up | D32 | **A5** | 12 | A j29 |
| Set | D35 | **A4** | 11 | A j37 |
| Play/Stop | D34 | **A1** | 2 | A j45 |
| Next | D23 | **A0** | 1 | A j53 |
| Snooze | VP | **A3** | 4 | A j44 |

## Step 4: temperature and humidity

| Wire | Pin of the current ESP32 | Pin of the Nano | GPIO | Other end, does not move |
|---|---|---|---|---|
| DHT22 DATA | D21 | **D12** | 47 | A e59 |
