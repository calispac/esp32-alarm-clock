//
// Created by alispach on 18.01.25.
//

#ifndef ALARM_H
#define ALARM_H

#endif //ALARM_H

#include <ctime>

class Alarm {

  public:
    int hour;
    int minute;
    unsigned char weekday; // One byte to select weekday e.g. 0000011 will enable alarm on Monday and Sunday
    bool enabled;

    Alarm(const int &hours, const int &minutes);

    bool isActive(const tm &currentTime);
    void enable();
    void disable();
    void toggle();
    void setTime(const int &hour, const int &minute);
    void setWeekday(const unsigned char &weekday);
    bool isToday(const tm &currentTime);
    tm getNextAlarm(const tm &currentTime);

 private:


};

