//
// Created by alispach on 18.01.25.
//
#include "Alarm.h"
#include "time.h"

Alarm::Alarm(const int &hour, const int &minute) {

  this->hour = hour;
  this->minute = minute;
  this->weekday = 0b11111111;
  this->enabled = true;

};

void Alarm::setTime(const int &hour, const int &minute) {

  this->hour = hour;
  this->minute = minute;

}

void Alarm::setWeekday(const unsigned char &weekday) {

  this->weekday = weekday;
}

void Alarm::enable() {

  this->enabled = true;
}


void Alarm::disable() {

  this->enabled = false;
}

void Alarm::toggle() {

 this->enabled = !this->enabled;
}

bool Alarm::isToday(const tm &currentTime) {

     bool today = (this->weekday) & (1 << currentTime.tm_wday);

     return today;

}

tm Alarm::getNextAlarm(const tm &currentTime) {

  tm nextAlarm = currentTime;
  nextAlarm.tm_hour = (this->hour);
  nextAlarm.tm_min = (this->minute);
  nextAlarm.tm_sec = 0;
  mktime(&nextAlarm);

  if ((this->isToday(currentTime)) &
    ((this->hour) > currentTime.tm_hour) &
    ((this->minute) > currentTime.tm_min)) {
          return nextAlarm;
      }

  else {
    for (int i = 0; i < 7; i++) {
      nextAlarm.tm_mday += 1;
      mktime(&nextAlarm);
      if (this->isToday(nextAlarm)) {
        return nextAlarm;
      }
    }

  }

  nextAlarm = {0};
  nextAlarm.tm_year = 70;  // Year since 1900 (1970 - 1900 = 70)
  nextAlarm.tm_mon = 0;    // January (0-based, 0 = January)
  nextAlarm.tm_mday = 1;   // Day of the month
  nextAlarm.tm_hour = 0;   // Midnight
  nextAlarm.tm_min = 0;    // Zero minutes
  nextAlarm.tm_sec = 0;    // Zero seconds

  return nextAlarm;
}



bool Alarm::isActive(const tm &currentTime) {

  if (this->enabled) {

    if (this->isToday(currentTime)){

      if (currentTime.tm_hour == (this->hour) and
          currentTime.tm_min == (this->minute) and
          currentTime.tm_sec >=0 and
          currentTime.tm_sec <=5) {

        return true;
      }

    }

  }

  return false;


};