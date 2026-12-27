#include <unity.h>
#include "../../src/Alarm.h"

void setUp() {}
void tearDown() {}

// December 2026: the 28th is a Monday.
static tm at(int day, int hour, int minute, int second = 0) {
    tm t = {};
    t.tm_year = 126;
    t.tm_mon = 11;
    t.tm_mday = day;
    t.tm_hour = hour;
    t.tm_min = minute;
    t.tm_sec = second;
    mktime(&t);
    return t;
}

static void assertNext(Alarm &alarm, const tm &now, int day, int hour, int minute) {
    const tm next = alarm.getNextAlarm(now);
    TEST_ASSERT_EQUAL_INT(day, next.tm_mday);
    TEST_ASSERT_EQUAL_INT(hour, next.tm_hour);
    TEST_ASSERT_EQUAL_INT(minute, next.tm_min);
}

void test_next_alarm_is_today_when_only_the_hour_is_later() {
    Alarm alarm(8, 0);
    assertNext(alarm, at(28, 7, 30), 28, 8, 0);
}

void test_next_alarm_is_today_when_only_the_minute_is_later() {
    Alarm alarm(7, 45);
    assertNext(alarm, at(28, 7, 30), 28, 7, 45);
}

void test_next_alarm_is_tomorrow_when_time_has_passed() {
    Alarm alarm(6, 45);
    assertNext(alarm, at(28, 7, 30), 29, 6, 45);
}

void test_next_alarm_skips_disabled_weekdays() {
    Alarm alarm(8, 0);
    alarm.setWeekday(0b00100000); // Friday only
    assertNext(alarm, at(28, 7, 30), 1, 8, 0);
}

void test_alarm_rings_only_in_its_first_seconds() {
    Alarm alarm(7, 30);
    TEST_ASSERT_TRUE(alarm.isActive(at(28, 7, 30, 0)));
    TEST_ASSERT_TRUE(alarm.isActive(at(28, 7, 30, 5)));
    TEST_ASSERT_FALSE(alarm.isActive(at(28, 7, 30, 6)));
    TEST_ASSERT_FALSE(alarm.isActive(at(28, 7, 31, 0)));
}

void test_alarm_stays_silent_when_disabled_or_on_another_day() {
    Alarm alarm(7, 30);
    alarm.setWeekday(0b01000001); // weekend
    TEST_ASSERT_FALSE(alarm.isActive(at(28, 7, 30)));
    TEST_ASSERT_TRUE(alarm.isActive(at(27, 7, 30)));
    alarm.disable();
    TEST_ASSERT_FALSE(alarm.isActive(at(27, 7, 30)));
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_next_alarm_is_today_when_only_the_hour_is_later);
    RUN_TEST(test_next_alarm_is_today_when_only_the_minute_is_later);
    RUN_TEST(test_next_alarm_is_tomorrow_when_time_has_passed);
    RUN_TEST(test_next_alarm_skips_disabled_weekdays);
    RUN_TEST(test_alarm_rings_only_in_its_first_seconds);
    RUN_TEST(test_alarm_stays_silent_when_disabled_or_on_another_day);
    return UNITY_END();
}
