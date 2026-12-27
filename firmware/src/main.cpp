// Potentiometer is connected to GPIO 34 (Analog ADC1_CH6)
#include <DHT.h>
#include "Audio.h"
#include <WiFi.h>
#include <ctime>
#include "Alarm.h"
#include "LiquidCrystal.h"
#include <cstring>
// #include <EEPROM.h>
#include "secrets.h"

// General configuration
constexpr int BAUD_RATE = 9600;
constexpr int KEYS_PIN = 34;
constexpr char ON_SYMBOL = 0b11111111;
constexpr char OFF_SYMBOL = ' ';

// Screen
constexpr int LCD_ROWS = 2;
constexpr int LCD_COLS = 16;
constexpr int LCD_RS_PIN = 19;
constexpr int LCD_EN_PIN = 18;
constexpr int LCD_D4_PIN = 5;
constexpr int LCD_D5_PIN = 17;
constexpr int LCD_D6_PIN = 16;
constexpr int LCD_D7_PIN = 4;
constexpr int LCD_LED_PIN = 15;
LiquidCrystal Lcd(LCD_RS_PIN, LCD_EN_PIN, LCD_D4_PIN, LCD_D5_PIN, LCD_D6_PIN, LCD_D7_PIN);
constexpr int BRIGHTNESS_STEP = 256 / 8;
int brightness = 255;

// DHT Sensors
constexpr int DHT_PIN = 21;
constexpr int DHT_TYPE = 22;
DHT Dht(DHT_PIN, DHT_TYPE);
float humidity = 35.0;
float temperature = 25.0;

// Light sensor
constexpr int LUMINOSITY_PIN = 35;
constexpr int LUMINOSITY_MIN = 0;
constexpr int LUMINOSITY_MAX = 4095;
int luminosity = 0;

// Speaker configuration
#define SPKR_I2S_DOUT  25
#define SPKR_I2S_BCLK  27
#define SPKR_I2S_LRC   26
constexpr int SPKR_MAX_VOLUME = 10;
constexpr int SPKR_MIN_VOLUME = 1;
Audio Speaker;

const String radio_links[] = {
    "http://stream.srg-ssr.ch/la-1ere/aacp_96.m3u",
    "http://stream.srg-ssr.ch/espace-2/aacp_96.m3u",
    "http://stream.srg-ssr.ch/couleur3/aacp_96.m3u",
    "http://stream.srg-ssr.ch/option-musique/aacp_96.m3u",
    "http://stream.srg-ssr.ch/rsc_fr/aacp_96.m3u",
    "http://stream.srg-ssr.ch/rsj/aacp_96.m3u",
    "http://stream.srg-ssr.ch/rsp/aacp_96.m3u"
};

const String radio_names[] = {
    "Premiere   ",
    "Espace 2   ",
    "Couleur 3  ",
    "Option Musique",
    "Swiss Classic",
    "Swiss Jazz ",
    "Swiss Pop  "
};

char radio_name[LCD_COLS + 2 - 7];
char radio_title[255] = "?";
const uint MAX_RADIOS = sizeof(radio_links) / sizeof(radio_links[0]);


// Wifi configuration

WiFiClass WiFiConnection;
const String WIFI_SSID = SECRET_WIFI_SSID;
const String WIFI_PWD = SECRET_WIFI_PWD;

// NTP configuration
const char *ntpServer = "ch.pool.ntp.org";
constexpr long gmtOffset_sec = 3600;
constexpr int daylightOffset_sec = 3600;
tm currentTime;
unsigned long timeLastUpdate = 0.0;

enum Key : signed int {
    NONE = 2, CONNECT = 350, VOLUME_UP = 800, VOLUME_DOWN = 1218,
    TUNE_UP = 1570, TUNE_DOWN = 1973, PRESET = 2402, SCAN = 2816, SOURCE = 3335, PLAY = 3845,
    SNOOZE = 4095
};

// States configuration
enum State { OFF = 0, READY = 1, PLAYING = 2, PAUSED = 3, RINGING = 4, SETTING = 5 };

int state = OFF;
int prev_state = OFF;
Key newKey = NONE;
int lastADC = 0;
constexpr int DEBOUNCE_TOLERANCE = 50;

int volume = 4;
u_int8_t station = 0;
unsigned long triggTime = 0.0;
unsigned long playTime = 0.0;
unsigned long ringTime = 0.0;
unsigned long tempTime = 0.0;
unsigned int cursor_low = 0;

// Alarm configuration

Alarm Alarm1(13, 30);
Alarm Alarm2(13, 24);
constexpr unsigned long RINGING_INTERVAL = 30 * 60 * 1000;
unsigned int selectedAlarm = 0;

bool setRadioChannel(const u_int8_t channel) {
    Serial.println("Setting radio channel " + String(channel));
    sprintf(radio_name, "%s", radio_names[channel].c_str());
    return Speaker.connecttohost(radio_links[channel].c_str());
}

void displayClock() {
    char buffer[LCD_COLS + 1];
    strftime(buffer, LCD_COLS + 1, "%d/%m/%Y %H:%M", &currentTime);
    Lcd.setCursor(0, 0);
    Lcd.print(buffer);
}

void setBrightness(const int brightness) {

    int newBrightness = (brightness > 255) ? 255 : brightness;
    analogWrite(LCD_LED_PIN, newBrightness);
}

void increaseBrightness(const int step) {
    brightness = (brightness + step) % 256;
    setBrightness(brightness);
}

void adapatBrightness() {
    luminosity = analogRead(LUMINOSITY_PIN);
    Serial.println("Luminosity: " + String(luminosity));
    brightness = (luminosity + 1) / 512 ;
    brightness = brightness * 32;

    Serial.println("Brightness: " + String(brightness));
    setBrightness(brightness);
}

void displaySecond() {
    Lcd.setCursor(13, 0);
    const unsigned long nowTime = millis();
    const unsigned long delay = nowTime - timeLastUpdate;
    if ((delay <= 800.0) and ( delay >= 0.0)) {
        Lcd.print(":");
    }
    else if ( (delay <= 1000.0) and ( delay > 800.0)) {
        Lcd.print(" ");
    }

    else {
        timeLastUpdate = nowTime;
    }
}

void displayAlarmSetting() {

    char buffer[LCD_COLS + 1];
    unsigned char weakday;
    Lcd.setCursor(0, 0);
    if (selectedAlarm == 0) {
        weakday = Alarm1.weekday;
        sprintf(buffer, "Alarm %d    %02d:%02d", selectedAlarm + 1, Alarm1.hour, Alarm1.minute);
    }
    else if (selectedAlarm == 1) {
        weakday = Alarm2.weekday;
        sprintf(buffer, "Alarm %d    %02d:%02d", selectedAlarm + 1, Alarm2.hour, Alarm2.minute);
    }

    else {
        Serial.println("Unknown Alarm " + String(selectedAlarm));
        return;
    }


    Lcd.print(buffer);

    int day = 0;

    for (int i = 0; i < 7; i++) {
        Lcd.setCursor(i, 1);
        day = (i + 1) % 7;
        if (weakday & (1 << day)) {
            Lcd.print(ON_SYMBOL);
        }
        else {
            Lcd.print(OFF_SYMBOL);
        }
    }
    sprintf(buffer, "%s", radio_names[selectedAlarm].c_str());
}

void displayTemperature() {
    char buffer[9];
    Lcd.setCursor(0, 1);
    sprintf(buffer, "%2.1f%% %2.1f%s", humidity, temperature, "\xDF""C");
    Lcd.print(buffer);
}

void displayAlarm() {
    char buffer = Alarm1.enabled ? ON_SYMBOL : OFF_SYMBOL;
    Lcd.setCursor(LCD_COLS - 2, 1);
    Lcd.print(buffer);

    buffer = Alarm2.enabled ? ON_SYMBOL : OFF_SYMBOL;
    Lcd.setCursor(LCD_COLS - 1, 1);
    Lcd.print(buffer);
}

void displayRadio() {
    radio_name[LCD_COLS - 6] = 0;
    Lcd.setCursor(0, 0);
    Lcd.print(radio_name);
}

void displayTitle() {

    const unsigned long nowTime = millis();

    if (nowTime - playTime >= 1000) {

        uint8_t k = 0;

        if (strlen(radio_title) > LCD_COLS) {
            for (u_int8_t i = 0; i < LCD_COLS; i++) {
                Lcd.setCursor(i, 1);
                k = (i + cursor_low) % strlen(radio_title);
                Lcd.print(radio_title[k]);
            }
        }
        else {

            Lcd.setCursor(0, 1);
            Lcd.print("                ");
            Lcd.print(radio_title);
        }
        cursor_low = (cursor_low + 1) % strlen(radio_title);
        playTime = nowTime;
    }


}

void displayVolume() {
    char buffer[6];
    Lcd.setCursor(LCD_COLS - 5, 0);
    sprintf(buffer, "V. %02d", volume);
    Lcd.print(buffer);
}

void displayTimer() {

    char buffer[6];
    const unsigned long delay = (millis() - ringTime) / 1000;
    Serial.println(delay);
    const unsigned long time_m = delay / 60;
    const unsigned long time_s = delay - time_m * 60;
    Lcd.setCursor(0, 1);
    sprintf(buffer, "%02d:%02d", time_m, time_s);
    Lcd.print(buffer);


}

Key detectKey(const int adc_value) {
    Key current_key;

    if (millis() - triggTime < 200) {
        current_key = NONE;
        return current_key;
    }
    if (abs(adc_value - CONNECT) < DEBOUNCE_TOLERANCE) current_key = CONNECT;
    else if (abs(adc_value - VOLUME_UP) < DEBOUNCE_TOLERANCE) current_key = VOLUME_UP;
    else if (abs(adc_value - VOLUME_DOWN) < DEBOUNCE_TOLERANCE) current_key = VOLUME_DOWN;
    else if (abs(adc_value - TUNE_UP) < DEBOUNCE_TOLERANCE) current_key = TUNE_UP;
    else if (abs(adc_value - TUNE_DOWN) < DEBOUNCE_TOLERANCE) current_key = TUNE_DOWN;
    else if (abs(adc_value - PRESET) < DEBOUNCE_TOLERANCE) current_key = PRESET;
    else if (abs(adc_value - SCAN) < DEBOUNCE_TOLERANCE) current_key = SCAN;
    else if (abs(adc_value - SOURCE) < DEBOUNCE_TOLERANCE) current_key = SOURCE;
    else if (abs(adc_value - PLAY) < DEBOUNCE_TOLERANCE) current_key = PLAY;
    else if (abs(adc_value - SNOOZE) < DEBOUNCE_TOLERANCE) current_key = SNOOZE;
    else current_key = NONE;


    if (current_key != NONE) {
        Serial.println(current_key);
    }
    triggTime = millis();

    return current_key;
}

void exitReady() {
    Lcd.clear();
}

void setupReady() {
    Serial.println("State changed to READY");
    Speaker.stopSong();
    displayClock();
    displayTemperature();
    displayAlarm();
}

void loopReady(const Key &key, const tm &nowTime) {

    displaySecond();

    if (key == SOURCE) {
        state = PLAYING;
    } else if (key == PRESET) {
        state = SETTING;
    } else if (key == VOLUME_DOWN) {
        Alarm1.toggle();
        displayAlarm();
    } else if (key == VOLUME_UP) {
        Alarm2.toggle();
        displayAlarm();
    } else if (key == SNOOZE) {
        increaseBrightness(BRIGHTNESS_STEP);
    }

    if (Alarm1.isActive(nowTime) or Alarm2.isActive(nowTime)) {
        state = RINGING;
    }

    if (nowTime.tm_sec == 0) {
        displayClock();
        temperature = Dht.readTemperature();
        humidity = Dht.readHumidity();
        displayTemperature();
    }
}

void exitPlaying() {
    Lcd.clear();
    cursor_low = 0;
}

void setupPlaying() {

    Serial.println("State changed to PLAYING");
    setRadioChannel(station);
    Speaker.setVolume(volume);
    Lcd.clear();
    displayVolume();
    displayRadio();
    displayTitle();
    cursor_low = 0;
}

void loopPlaying(const Key &key, const tm &nowTime) {
    Speaker.loop();
    displayTitle();

    if (key == SOURCE) {
        state = READY;
    } else if (key == PLAY) {
        state = PAUSED;
    } else if (key == PRESET) {
        state = SETTING;
    } else if (key == VOLUME_UP) {
        volume += 1;
        volume = min(SPKR_MAX_VOLUME, volume);
        Speaker.setVolume(volume);
        displayVolume();
    } else if (key == VOLUME_DOWN) {
        volume -= 1;
        volume = max(SPKR_MIN_VOLUME, volume);
        Speaker.setVolume(volume);
        displayVolume();
    } else if (key == TUNE_UP) {
        if (station + 1 < MAX_RADIOS) {
            station += 1;
        } else {
            station = 0;
        }

        setRadioChannel(station);
        displayRadio();
    } else if (key == TUNE_DOWN) {
        if (station - 1 >= 0) {
            station -= 1;
        } else {
            station = MAX_RADIOS - 1;
        }

        setRadioChannel(station);
        displayRadio();
    } else if (key == SNOOZE) {
        increaseBrightness(BRIGHTNESS_STEP);
    }

    if (Alarm1.isActive(nowTime) or Alarm2.isActive(nowTime)) {
        state = RINGING;
    }
}

void exitPaused() {
    Lcd.clear();
}

void setupPaused() {
    Serial.println("State changed to PAUSED");
    Speaker.pauseResume();
}

void loopPaused(const Key &key, const tm &nowTime) {
    if (key == SOURCE) {
        state = READY;
    } else if (key == PLAY) {
        state = PLAYING;
    } else if (key == SNOOZE) {
        increaseBrightness(BRIGHTNESS_STEP);
    } else if (Alarm1.isActive(nowTime) or Alarm2.isActive(nowTime)) {
        state = RINGING;
    }
}

void exitRinging() {
    ringTime = 0.0;
    Lcd.clear();
    Speaker.stopSong();
}

void setupRinging() {
    Serial.println("State changed to RINGING");
    displayClock();
    ringTime = millis();
    displayTimer();
    Speaker.setVolume(SPKR_MAX_VOLUME);
    setRadioChannel(station);
}

void loopRinging(const Key &key) {
    Speaker.loop();
    displayTimer();

    if (key == SOURCE) {
        state = READY;
    }
    if ((millis() - ringTime) >= RINGING_INTERVAL) {
        state = READY;
    }

    if (currentTime.tm_sec == 0) {
        displayClock();
    }


}

void exitSetting() {
    Lcd.clear();
}

void setupSetting() {
    displayAlarmSetting();
}

void loopSetting(const Key &key, const tm &nowTime) {

    displayAlarmSetting();

    int minuteAlarm = 0;
    int hourAlarm = 0;

    switch (selectedAlarm) {
        case 0: minuteAlarm = Alarm1.minute; hourAlarm = Alarm1.hour; break;
        case 1: minuteAlarm = Alarm2.minute; hourAlarm = Alarm2.hour; break;
        default: break;
    }

    if (key == SOURCE or key == PRESET) {
        state = READY;
    }
    else if (key == SNOOZE) {
        increaseBrightness(BRIGHTNESS_STEP);
    }

    else if (key == VOLUME_UP) {
        selectedAlarm = 1;
    }

    else if (key == VOLUME_DOWN) {
        selectedAlarm = 0;
    }

    else if (key == TUNE_DOWN) {

        hourAlarm = (hourAlarm + 1) % 24;

    }

    else if (key == TUNE_UP) {

        minuteAlarm = (minuteAlarm + 1) % 60;


    }

    if (Alarm1.isActive(nowTime) or Alarm2.isActive(nowTime)) {
        state = RINGING;
    }

    switch (selectedAlarm) {
        case 0: Alarm1.setTime(hourAlarm, minuteAlarm); break;
        case 1: Alarm2.setTime(hourAlarm, minuteAlarm); break;
        default: break;
    }
}



void connect() {

    WiFiConnection.disconnect();
    WiFiClass::mode(WIFI_STA);
    WiFiConnection.begin(WIFI_SSID, WIFI_PWD);

    while (WiFiClass::status() != WL_CONNECTED) {
        Serial.print(".");
        delay(1000);
    }

    Serial.println("\nConnected to the WiFi network");
    Serial.print("Local ESP32 IP: ");
    Serial.println(WiFi.localIP());

    configTime(gmtOffset_sec, daylightOffset_sec, ntpServer);
    getLocalTime(&currentTime);
    displayClock();

}

void setup() {

    Serial.begin(BAUD_RATE);
    delay(1000);

    connect();

    pinMode(LUMINOSITY_PIN, INPUT);
    luminosity = analogRead(LUMINOSITY_PIN);

    pinMode(LCD_LED_PIN, OUTPUT);
    analogWrite(LCD_LED_PIN, brightness);

    Lcd.begin(LCD_COLS, LCD_ROWS);
    Lcd.setCursor(0, 0);

    Dht.begin();
    temperature = Dht.readTemperature();
    humidity = Dht.readHumidity();

    Alarm1.setWeekday(0b00111110); // working days
    Alarm2.setWeekday(0b01000001); // weekend
    Alarm1.disable();
    Alarm2.disable();
;
    Speaker.setPinout(SPKR_I2S_BCLK, SPKR_I2S_LRC, SPKR_I2S_DOUT);
    Speaker.setVolume(SPKR_MIN_VOLUME);

    state = READY;
    prev_state = OFF;
}


void loop() {

    lastADC = analogRead(KEYS_PIN);
    newKey = detectKey(lastADC);

    Serial.println(temperature);
    Serial.println(humidity);
    // adapatBrightness();

    getLocalTime(&currentTime);

    switch (state) {
        case SETTING: loopSetting(newKey, currentTime);
            break;
        case RINGING: loopRinging(newKey);
            break;
        case PAUSED: loopPaused(newKey, currentTime);
            break;
        case PLAYING: loopPlaying(newKey, currentTime);
            break;
        case READY: loopReady(newKey, currentTime);
            break;
        case OFF: break;
        default: Serial.println("Invalid state");
            break;
    }

    if (prev_state != state) {
        switch (prev_state) {
            case SETTING: exitSetting();
                break;
            case RINGING: exitRinging();
                break;
            case PAUSED: exitPaused();
                break;
            case PLAYING: exitPlaying();
                break;
            case READY: exitReady();
                break;
            case OFF: break;
            default: Serial.println("Invalid state");
                break;
        }

        switch (state) {
            case SETTING: setupSetting();
                break;
            case RINGING: setupRinging();
                break;
            case PAUSED: setupPaused();
                break;
            case PLAYING: setupPlaying();
                break;
            case READY: setupReady();
                break;
            case OFF: break;
            default: Serial.println("Invalid state");
                break;
        }
    }

    prev_state = state;

}

// ***
// EVENTS
// ***

void audio_showstreamtitle(const char *info) {
    if (state == PLAYING) {

        if (strcmp(radio_title, info) != 0) {
            sprintf(radio_title, "%s", info);
            cursor_low = 0;
        }

    }
}
