// Run on a computer: g++ esphome/test_lcd_text.cpp -o /tmp/test && /tmp/test
#undef NDEBUG
#include <cassert>
#include "lcd_text.h"

int main() {
  assert(lcd_text("Song 1") == "Song 1");
  assert(lcd_text("Été à Zürich, garçon ÿ") == "Ete a Zurich, garcon y");
  assert(lcd_text("L’œuvre – ×÷") == "L'oeuvre - x/");
  assert(lcd_text("日本 🎵") == "?? ?");
  assert(lcd_text("cut \xC3") == "cut ?");
  assert(lcd_text("").empty());
}
