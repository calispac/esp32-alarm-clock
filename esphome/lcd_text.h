#pragma once
#include <string>

// The LCD has no accented letters: replaces them in UTF-8 text by plain ones, and anything else it can't show by '?'.
inline std::string lcd_text(const std::string &utf8) {
  // Letters U+00C0 to U+00FF, in order.
  static const char LATIN[] = "AAAAAAACEEEEIIIIDNOOOOOxOUUUUYTsaaaaaaaceeeeiiiidnooooo/ouuuuyty";
  std::string out;
  for (size_t i = 0; i < utf8.size();) {
    unsigned char c = utf8[i++];
    if (c < 0x80) {
      out += c < 0x20 ? ' ' : char(c);
      continue;
    }
    unsigned code = c >= 0xF0 ? c & 0x07 : c >= 0xE0 ? c & 0x0F : c & 0x1F;
    while (i < utf8.size() && (utf8[i] & 0xC0) == 0x80)
      code = code << 6 | (utf8[i++] & 0x3F);
    if (code >= 0xC0 && code <= 0xFF)
      out += LATIN[code - 0xC0];
    else if (code == 0x2018 || code == 0x2019)  // curly apostrophes
      out += '\'';
    else if (code == 0x2013 || code == 0x2014)  // long dashes
      out += '-';
    else if (code == 0x152 || code == 0x153)  // OE ligature
      out += code == 0x152 ? "OE" : "oe";
    else
      out += '?';
  }
  return out;
}
