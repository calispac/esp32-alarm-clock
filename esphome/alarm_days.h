#pragma once

// Days as in ESPTime::day_of_week: 1 is Sunday, 7 is Saturday.
inline bool alarm_rings_on(bool weekend, int day) { return weekend == (day == 1 || day == 7); }

// Will an alarm that is switched on ring in the next 24 hours? Times are in minutes after midnight.
inline bool alarm_rings_soon(bool weekend, int alarm_time, int day, int now) {
  return alarm_rings_on(weekend, alarm_time > now ? day : day % 7 + 1);
}
