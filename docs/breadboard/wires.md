# Every wire

| Wire | From | To |
|---|---|---|
| 5 V | ESP32 VIN | B rail + (column 19) |
| GND | ESP32 GND | B rail − (column 25) |
| Joins the two halves of the rail | B rail + (column 31) | B rail + (column 33) |
| Joins the two halves of the rail | B rail − (column 31) | B rail − (column 33) |
| 3.3 V | ESP32 3V3 | A rail + (column 18) |
| GND | ESP32 GND | A rail − (column 25) |
| Joins the two halves of the rail | A rail + (column 31) | A rail + (column 33) |
| Joins the two halves of the rail | A rail − (column 31) | A rail − (column 33) |
| LCD VDD | B f34 | B rail + (column 34) |
| LCD RW | B f37 | B rail − (column 37) |
| LCD VSS to LCD RW | B g33 | B g37 |
| LCD RS | ESP32 D19 | B f36 |
| LCD E | ESP32 D18 | B f38 |
| LCD D4 | ESP32 D5 | B f43 |
| LCD D5 | ESP32 D17 | B f44 |
| LCD D6 | ESP32 D16 | B f45 |
| LCD D7 | ESP32 D4 | B f46 |
| C8 − | B a26 | B rail − (column 27) |
| Contrast (R13) | ESP32 D22 | B a32 |
| C8 + and R13 to LCD VO | B e28 | B f35 |
| R11 | B a51 | B rail + (column 51) |
| R11 to LCD A | B e47 | B f47 |
| Q1 E | B a53 | B rail − (column 53) |
| Q1 C to LCD K | B e55 | B f48 |
| Backlight (R12) | ESP32 D15 | B a58 |
| R9 | A j1 | A rail + (column 3) |
| SW7 | A j7 | A rail − (column 7) |
| Brightness | ESP32 D13 | A j5 |
| R7 | A j9 | A rail + (column 9) |
| SW5 | A j15 | A rail − (column 15) |
| Previous | ESP32 D14 | A j13 |
| R6 | A j17 | A rail + (column 17) |
| SW4 | A j23 | A rail − (column 23) |
| Volume down | ESP32 D33 | A j21 |
| R5 | A j25 | A rail + (column 25) |
| SW3 | A j31 | A rail − (column 30) |
| Volume up | ESP32 D32 | A j29 |
| R4 | A j33 | A rail + (column 34) |
| SW2 | A j39 | A rail − (column 39) |
| Set | ESP32 D35 | A j37 |
| R3 | A j41 | A rail + (column 41) |
| SW1 | A j47 | A rail − (column 47) |
| Play/Stop | ESP32 D34 | A j45 |
| R8 | A j49 | A rail + (column 49) |
| SW6 | A j55 | A rail − (column 55) |
| Next | ESP32 D23 | A j53 |
| R10b | A e40 | A rail + (column 40) |
| SW8 | A j42 | A rail − (column 42) |
| Snooze | ESP32 VP | A j44 |
| Amplifier VIN | B f5 | B rail + (column 5) |
| Amplifier GND | B f6 | B rail − (column 6) |
| Amplifier DIN | ESP32 D25 | B f9 |
| Amplifier BCLK | ESP32 D27 | B f10 |
| Amplifier LRC | ESP32 D26 | B f11 |
| DHT22 GND | A e57 | A rail − (column 57) |
| DHT22 VCC | A e58 | A rail + (column 58) |
| R2 | A e63 | A rail + (column 61) |
| DHT22 DATA | ESP32 D21 | A e59 |
| 5 V supply to D1 | 5 V supply + | B e17 |
| GND of the 5 V supply | 5 V supply − | B e13 |
| GND of the 5 V supply | B a13 | B rail − (column 13) |
| D1, side with the ring | B a21 | B rail + (column 21) |
| C9 + | B a40 | B rail + (column 40) |
| C9 − | B a42 | B rail − (column 42) |
| C10 + | B a22 | B rail + (column 22) |
| C10 − | B a24 | B rail − (column 24) |
