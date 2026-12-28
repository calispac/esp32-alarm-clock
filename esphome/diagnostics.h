#pragma once
// Finds out why the sound cuts: the Wi-Fi link, a blocked program, or the server.
// shortcut: pings the router every second, all the time. Remove this file once the cause of the cuts is known.
#include <algorithm>
#include <atomic>
#include <cstdint>
#include <ping/ping_sock.h>

struct Diagnostics {
  // Written by the ping task.
  std::atomic<uint32_t> pings{0}, lost{0}, lost_in_a_row{0}, worst_row{0};
  // Written by the main loop.
  uint32_t last_check{0}, worst_block{0};
  uint32_t silent_since{0}, cuts{0}, worst_cut{0};
  bool cutting{false};

  void start_ping(const ip_addr_t &router) {
    static esp_ping_handle_t session = nullptr;
    if (session != nullptr)
      return;
    esp_ping_config_t config = ESP_PING_DEFAULT_CONFIG();
    config.target_addr = router;
    config.count = ESP_PING_COUNT_INFINITE;
    esp_ping_callbacks_t callbacks{};
    callbacks.cb_args = this;
    callbacks.on_ping_success = [](esp_ping_handle_t, void *arg) {
      auto *self = static_cast<Diagnostics *>(arg);
      self->pings++;
      self->lost_in_a_row = 0;
    };
    callbacks.on_ping_timeout = [](esp_ping_handle_t, void *arg) {
      auto *self = static_cast<Diagnostics *>(arg);
      self->pings++;
      self->lost++;
      uint32_t row = ++self->lost_in_a_row;
      self->worst_row = std::max(self->worst_row.load(), row);
    };
    if (esp_ping_new_session(&config, &callbacks, &session) == ESP_OK)
      esp_ping_start(session);
  }

  // Call every 100 ms. A cut is more than 300 ms without sound while the player says that it plays.
  void check(uint32_t now, bool playing, uint32_t last_sound) {
    if (last_check != 0)
      worst_block = std::max(worst_block, now - last_check);
    last_check = now;
    if (!playing) {
      silent_since = now;
      cutting = false;
      return;
    }
    if (int32_t(last_sound - silent_since) > 0) {
      silent_since = last_sound;
      cutting = false;
    }
    // The speaker task can update last_sound after now was read.
    int32_t silence = int32_t(now - silent_since);
    if (silence < 300)
      return;
    if (!cutting)
      cuts++;
    cutting = true;
    worst_cut = std::max(worst_cut, uint32_t(silence));
  }
};

inline Diagnostics diagnostics;
