// Run on a computer: g++ esphome/test_radio_title.cpp -o /tmp/test && /tmp/test
#undef NDEBUG
#include <cassert>
#include "radio_title.h"

static std::string block(std::string text) {
  text.resize((text.size() + 15) / 16 * 16);
  return char(text.size() / 16) + text;
}

int main() {
  const std::string stream = "0123456789" + block("StreamTitle='L'été - Clover';StreamUrl='';") + "abcdefghij" + block("") +
                             "ABCDEFGHIJ" + block("StreamTitle='" + std::string(4000, 'x') + "';") + "klm";
  // The network can cut the stream anywhere.
  for (size_t step = 1; step <= stream.size(); step++) {
    RadioTitle radio;
    radio.start(10);
    std::string sound;
    for (size_t i = 0; i < stream.size(); i += step) {
      std::string part = stream.substr(i, step);
      sound.append(part.data(), radio.filter(part.data(), part.size()));
      if (sound.size() > 10 && sound.size() < 30)
        assert(radio.get() == "L'été - Clover");
    }
    assert(sound == "0123456789abcdefghijABCDEFGHIJklm");
    assert(radio.get() == std::string(243, 'x'));
    radio.start(0);
    assert(radio.get().empty());
  }

  // Without titles, the sound does not change.
  RadioTitle radio;
  std::string sound = "0123456789";
  assert(radio.filter(sound.data(), sound.size()) == 10 && sound == "0123456789");

  // An empty title, and other text without a title.
  radio.start(1);
  std::string empty = "0" + block("StreamTitle='';");
  assert(radio.filter(empty.data(), empty.size()) == 1 && radio.get().empty());
  std::string other = "0" + block("StreamUrl='x';");
  assert(radio.filter(other.data(), other.size()) == 1 && radio.get().empty());
}
