# Radio-réveil ESP32

Radio-réveil Wi-Fi à base d'ESP32 : heure par NTP, deux alarmes, radios web de la SSR,
température et humidité, écran LCD 16x2. Le projet est en cours de développement.

## Contenu

- `src/` : firmware (PlatformIO, framework Arduino)
- `lib/` : bibliothèques tierces, sans les exemples et fichiers de test d'ESP32-audioI2S
- `kicad/` : schéma et circuit imprimé, plus une carte pour les boutons
- `freecad/` : boîtier, avec exports 3MF et STEP

## Compiler

1. Copier `include/secrets.example.h` en `include/secrets.h` et y mettre ses identifiants
   Wi-Fi. Ce fichier est ignoré par git.
2. Lancer `pio run -t upload`, puis `pio device monitor`.

## Brochage du firmware

| Fonction | GPIO |
|---|---|
| Clavier analogique | 34 |
| Capteur de lumière | 35 |
| DHT22 | 21 |
| LCD RS, EN, D4, D5, D6, D7 | 19, 18, 5, 17, 16, 4 |
| Rétroéclairage du LCD | 15 |
| Ampli I2S DOUT, BCLK, LRC | 25, 27, 26 |

## État connu

- Le firmware lit un clavier analogique, alors que le circuit KiCad prévoit des boutons séparés.

## Licence

GPL v3, voir `LICENSE`. Les bibliothèques de `lib/` et le module Adafruit de
`kicad/adafruit/` gardent leurs propres licences.
