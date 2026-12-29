#pragma once
// Reads the title that a radio station hides in its sound (the "ICY" protocol), which ESPHome does not do.
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <mutex>
#include <string>

// After every `interval` bytes of sound, the station sends one byte, then 16 times that many bytes of text, such as
// "StreamTitle='Artist - Song';". The MP3 decoder would play them as noise.
class RadioTitle {
 public:
  // Call for each new connection. 0 means that the station sends no titles.
  void start(size_t interval) {
    interval_ = sound_left_ = interval;
    text_left_ = 0;
    std::lock_guard<std::mutex> lock(mutex_);
    title_.clear();
  }

  // Takes the text out of the data, and returns how many bytes of sound are left.
  size_t filter(char *data, size_t length) {
    if (interval_ == 0)
      return length;
    size_t kept = 0;
    for (size_t i = 0; i < length;) {
      if (sound_left_ > 0) {
        size_t n = std::min(length - i, sound_left_);
        memmove(data + kept, data + i, n);
        kept += n;
        i += n;
        sound_left_ -= n;
      } else if (text_left_ > 0) {
        size_t n = std::min(length - i, text_left_);
        text_.append(data + i, std::min(n, MAX_TEXT - text_.size()));
        i += n;
        text_left_ -= n;
        if (text_left_ == 0) {
          read_title_();
          sound_left_ = interval_;
        }
      } else {
        text_left_ = size_t(uint8_t(data[i++])) * 16;
        text_.clear();
        if (text_left_ == 0)  // the title has not changed
          sound_left_ = interval_;
      }
    }
    return kept;
  }

  // shortcut: early by the length of the sound buffer. Delay it if that is annoying on the real clock.
  std::string get() {
    std::lock_guard<std::mutex> lock(mutex_);
    return title_;
  }

 protected:
  static constexpr size_t MAX_TEXT = 256;  // of the 4080 that a station may send

  void read_title_() {
    static const std::string START = "StreamTitle='";
    size_t start = text_.find(START);
    if (start == std::string::npos)
      return;
    start += START.size();
    // A title can have apostrophes. It has no end if it was too long.
    size_t end = std::min(text_.find("';", start), text_.find('\0', start));
    std::lock_guard<std::mutex> lock(mutex_);
    title_ = text_.substr(start, end == std::string::npos ? end : end - start);
  }

  size_t interval_{0}, sound_left_{0}, text_left_{0};
  std::string text_;
  // Written by the task that reads the radio, read by the screen.
  std::mutex mutex_;
  std::string title_;
};

#ifdef ESP_PLATFORM
#include <cstdlib>
#include <strings.h>
#include <esp_http_client.h>

inline RadioTitle radio_title;

// The --wrap build flags of alarm-clock.yaml make ESPHome call these functions instead of the ones of ESP-IDF.
// shortcut: for one connection at a time, and only the radio uses this HTTP client. Remove once ESPHome reads the titles.
static esp_http_client_handle_t radio_client = nullptr;
static http_event_handle_cb radio_event_handler = nullptr;

extern "C" {
esp_http_client_handle_t __real_esp_http_client_init(const esp_http_client_config_t *config);
int __real_esp_http_client_read(esp_http_client_handle_t client, char *buffer, int length);

// Asks for the titles, and finds out how often they come.
esp_http_client_handle_t __wrap_esp_http_client_init(const esp_http_client_config_t *config) {
  esp_http_client_config_t changed = *config;
  radio_event_handler = config->event_handler;
  changed.event_handler = [](esp_http_client_event_t *event) -> esp_err_t {
    if (event->event_id == HTTP_EVENT_HEADERS_SENT) {  // also after a redirect
      radio_title.start(0);
    } else if (event->event_id == HTTP_EVENT_ON_HEADER && strcasecmp(event->header_key, "icy-metaint") == 0) {
      radio_title.start(strtoul(event->header_value, nullptr, 10));
    }
    return radio_event_handler == nullptr ? ESP_OK : radio_event_handler(event);
  };
  radio_client = __real_esp_http_client_init(&changed);
  if (radio_client != nullptr)
    esp_http_client_set_header(radio_client, "Icy-MetaData", "1");
  return radio_client;
}

int __wrap_esp_http_client_read(esp_http_client_handle_t client, char *buffer, int length) {
  int received;
  do {
    received = __real_esp_http_client_read(client, buffer, length);
    if (received <= 0 || client != radio_client)
      return received;
    received = radio_title.filter(buffer, received);
  } while (received == 0);  // only text: 0 would mean that the station has nothing to send
  return received;
}
}
#endif
