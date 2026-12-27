// Run on a computer: g++ esphome/test_alarm_days.cpp -o /tmp/test && /tmp/test
#undef NDEBUG
#include <cassert>
#include "alarm_days.h"

int main() {
  const int SUNDAY = 1, MONDAY = 2, FRIDAY = 6, SATURDAY = 7;
  for (int day = MONDAY; day <= FRIDAY; day++)
    assert(alarm_rings_on(false, day) && !alarm_rings_on(true, day));
  for (int day = SATURDAY; day; day = day == SATURDAY ? SUNDAY : 0)
    assert(alarm_rings_on(true, day) && !alarm_rings_on(false, day));

  const int AT_7 = 7 * 60, AT_6 = 6 * 60, AT_22 = 22 * 60;
  assert(alarm_rings_soon(false, AT_7, FRIDAY, AT_6));
  assert(!alarm_rings_soon(false, AT_7, FRIDAY, AT_7));  // it just rang: next one on Monday
  assert(!alarm_rings_soon(false, AT_7, FRIDAY, AT_22));
  assert(alarm_rings_soon(true, AT_7, FRIDAY, AT_22));
  assert(alarm_rings_soon(true, AT_7, SATURDAY, AT_22));
  assert(!alarm_rings_soon(true, AT_7, SUNDAY, AT_22));
  assert(alarm_rings_soon(false, AT_7, SUNDAY, AT_22));
}
