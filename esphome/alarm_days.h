#pragma once
#include <cstdint>

// The days of an alarm are a bit mask: bit 0 is Sunday, bit 6 is Saturday.
// ESPTime::day_of_week goes from 1 (Sunday) to 7 (Saturday).
inline bool alarm_rings_on(uint8_t days, int day_of_week) { return days >> (day_of_week - 1) & 1; }

// Will an alarm that is switched on ring in the next 24 hours? Times are in minutes after midnight.
inline bool alarm_rings_soon(uint8_t days, int alarm_time, int day_of_week, int now) {
  return alarm_rings_on(days, alarm_time > now ? day_of_week : day_of_week % 7 + 1);
}

// The screen shows Monday first: bit of the day at this position, from 0 to 6.
inline uint8_t alarm_day_bit(int position) { return 1 << (position + 1) % 7; }
