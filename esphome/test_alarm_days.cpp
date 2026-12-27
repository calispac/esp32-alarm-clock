// Run on a computer: g++ esphome/test_alarm_days.cpp -o /tmp/test && /tmp/test
#undef NDEBUG
#include <cassert>
#include "alarm_days.h"

int main() {
  const int SUNDAY = 1, MONDAY = 2, WEDNESDAY = 4, FRIDAY = 6, SATURDAY = 7;
  const uint8_t WORK = 0b00111110, WEEKEND = 0b01000001, WEDNESDAYS = 0b00001000;
  for (int day = SUNDAY; day <= SATURDAY; day++) {
    bool work = day >= MONDAY && day <= FRIDAY;
    assert(alarm_rings_on(WORK, day) == work);
    assert(alarm_rings_on(WEEKEND, day) == !work);
    assert(alarm_rings_on(WEDNESDAYS, day) == (day == WEDNESDAY));
    assert(!alarm_rings_on(0, day));
  }

  const int AT_6 = 6 * 60, AT_7 = 7 * 60, AT_22 = 22 * 60;
  assert(alarm_rings_soon(WORK, AT_7, FRIDAY, AT_6));
  assert(!alarm_rings_soon(WORK, AT_7, FRIDAY, AT_7));  // it just rang: next one on Monday
  assert(!alarm_rings_soon(WORK, AT_7, FRIDAY, AT_22));
  assert(alarm_rings_soon(WEEKEND, AT_7, FRIDAY, AT_22));
  assert(alarm_rings_soon(WEEKEND, AT_7, SATURDAY, AT_22));
  assert(!alarm_rings_soon(WEEKEND, AT_7, SUNDAY, AT_22));

  assert(alarm_day_bit(0) == 1 << 1);  // Monday
  assert(alarm_day_bit(5) == 1 << 6);  // Saturday
  assert(alarm_day_bit(6) == 1 << 0);  // Sunday
}
