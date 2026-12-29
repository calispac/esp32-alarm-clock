"""Rings the alarms on a computer: esphome compile test_alarms.yaml && python test_alarms.py"""

import asyncio
import datetime
from pathlib import Path
import subprocess
import tempfile

from aioesphomeapi import APIClient, LogLevel

PROGRAM = next(p for p in Path(".esphome/build/test-alarms").rglob("program") if p.is_file())

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


async def main():
    api = APIClient("127.0.0.1", 6053, None)
    for _ in range(50):
        try:
            await api.connect()
            break
        except Exception:
            await asyncio.sleep(0.2)

    keys, states, sounds, volumes = {}, {}, [], []
    for entity in (await api.list_entities_services())[0]:
        keys[entity.name] = entity.key
    names = {key: name for name, key in keys.items()}
    api.subscribe_states(lambda state: states.update({names[state.key]: state}))

    def log(message):
        text = message.message.decode()
        if "SOUND " in text:
            sounds.append(text.split("SOUND ")[1].split("\x1b")[0].strip())
        if "VOLUME " in text:
            volumes.append(int(text.split("VOLUME ")[1].split("\x1b")[0]))

    api.subscribe_logs(log, log_level=LogLevel.LOG_LEVEL_DEBUG)

    def press(name):
        api.button_command(keys[name])

    async def expect(*expected, within):
        """The clock makes exactly these sounds, the last one within this many seconds."""
        for _ in range(int(within * 10)):
            if len(sounds) >= len(expected):
                break
            await asyncio.sleep(0.1)
        assert tuple(sounds) == expected, f"{sounds} instead of {expected}"
        sounds.clear()

    async def ringing(expected):
        await asyncio.sleep(0.5)
        assert states["Alarm ringing"].state is expected

    def ring_in_2_seconds(alarm):
        t = datetime.datetime.now() + datetime.timedelta(seconds=2)
        api.time_command(keys[alarm], t.hour, t.minute, t.second)

    def alarm_time(alarm):
        return states[alarm].hour, states[alarm].minute

    def alarm_days(alarm):
        return [name for name in DAYS if states[f"Alarm {alarm} {name}"].state]

    await asyncio.sleep(1)
    day = datetime.date.today().strftime("%A")

    # Alarm 1 rings every day but today, alarm 2 today only. Off, or not today: silent.
    for name in DAYS:
        api.switch_command(keys[f"Alarm 1 {name}"], name != day)
        api.switch_command(keys[f"Alarm 2 {name}"], name == day)
    api.switch_command(keys["Alarm 1"], True)
    ring_in_2_seconds("Alarm 1 time")
    ring_in_2_seconds("Alarm 2 time")
    await asyncio.sleep(4)
    await expect(within=0)

    # Rings, snoozes, rings again, stops.
    api.switch_command(keys["Alarm 2"], True)
    ring_in_2_seconds("Alarm 2 time")
    await expect("radio", within=4)
    await ringing(True)
    press("Snooze alarm")
    await expect("stop", within=1)
    await ringing(False)
    await expect("radio", within=3)
    press("Hour up")  # any button snoozes, and leaves the alarm time alone
    await expect("stop", within=1)
    await expect("radio", within=3)
    press("Stop alarm")
    await expect("stop", within=1)
    await ringing(False)
    await asyncio.sleep(3)
    await expect(within=0)

    # Stopped during the snooze: stays silent.
    ring_in_2_seconds("Alarm 2 time")
    await expect("radio", within=4)
    press("Set")
    await expect("stop", within=1)
    press("Stop alarm")
    await expect("stop", within=1)
    await asyncio.sleep(3)
    await expect(within=0)

    # Brightness: six levels. From a level set in Home Assistant, the next one below.
    async def brightness():
        await asyncio.sleep(0.3)
        light = states["Backlight"]
        return round(light.brightness * 100) if light.state else 0

    async def press_brightness():
        press("Brightness")
        return await brightness()

    assert await brightness() == 100
    assert [await press_brightness() for _ in range(7)] == [80, 60, 40, 20, 0, 100, 80]
    api.light_command(keys["Backlight"], state=True, brightness=0.5)
    assert await brightness() == 50
    assert await press_brightness() == 40

    # Full brightness while an alarm rings, then the level from before, also during a snooze.
    ring_in_2_seconds("Alarm 2 time")
    await expect("radio", within=4)
    assert await brightness() == 100
    press("Snooze alarm")
    assert await brightness() == 40
    await expect("stop", "radio", within=4)
    assert await brightness() == 100
    press("Snooze alarm")
    assert await brightness() == 40
    # Changed during the snooze: stopping the alarm keeps the new level.
    assert await press_brightness() == 20
    press("Stop alarm")
    assert await brightness() == 20
    await expect("stop", "stop", within=1)
    # Off before the alarm: off again after it.
    assert await press_brightness() == 0
    ring_in_2_seconds("Alarm 2 time")
    await expect("radio", within=4)
    assert await brightness() == 100
    press("Stop alarm")
    assert await brightness() == 0
    await expect("stop", within=1)

    # The RGB light: a sunrise from red to warm white while an alarm rings, then the light from before.
    async def rgb():
        await asyncio.sleep(0.3)
        light = states["RGB light"]
        color = light.red, light.green, light.blue, light.brightness
        return tuple(round(c * 100) for c in color) if light.state else "off"

    assert await rgb() == "off"
    ring_in_2_seconds("Alarm 2 time")
    await expect("radio", within=4)
    assert await rgb() == (100, 0, 0, 30)
    await asyncio.sleep(1.7)
    assert await rgb() == (100, 35, 0, 60)
    await asyncio.sleep(1.7)
    assert await rgb() == (100, 70, 35, 100)
    press("Snooze alarm")
    assert await rgb() == "off"
    # Changed during the snooze: the next stop goes back to this colour, also in the middle of the sunrise.
    api.light_command(keys["RGB light"], state=True, rgb=(0, 0, 1), brightness=0.5)
    assert await rgb() == (0, 0, 100, 50)
    await expect("stop", "radio", within=4)
    assert await rgb() == (100, 0, 0, 30)
    press("Stop alarm")
    await asyncio.sleep(2)
    assert await rgb() == (0, 0, 100, 50)
    await expect("stop", within=1)

    # The sound rises to the alarm volume (50 %), and starts again from the bottom after a snooze.
    await asyncio.sleep(2)
    volumes.clear()
    ring_in_2_seconds("Alarm 2 time")
    await expect("radio", within=4)
    await asyncio.sleep(6)
    assert volumes == [0, 10, 20, 30, 40, 50], volumes
    volumes.clear()
    press("Snooze alarm")
    await expect("stop", "radio", within=4)
    await asyncio.sleep(1.5)
    assert volumes == [0, 10, 20], volumes
    # Stopped early: the radio gets the alarm volume back.
    press("Stop alarm")
    await expect("stop", within=1)
    await asyncio.sleep(2.5)
    assert volumes == [0, 10, 20, 50], volumes

    # The radio stops working while it rings: beeps, again and again.
    ring_in_2_seconds("Alarm 2 time")
    await expect("radio", within=4)
    await asyncio.sleep(4)
    await expect(within=0)
    api.switch_command(keys["Radio works"], False)
    await expect("beep", "beep", "beep", within=10)
    press("Stop alarm")
    await expect("stop", within=1)

    # Settings with the buttons. Set shows the time then the days of alarm 1, then the same for alarm 2.
    api.time_command(keys["Alarm 1 time"], 23, 0, 0)
    api.time_command(keys["Alarm 2 time"], 12, 0, 0)
    for name in DAYS:
        api.switch_command(keys[f"Alarm 1 {name}"], name == "Monday")
        api.switch_command(keys[f"Alarm 2 {name}"], False)
    await asyncio.sleep(0.5)
    press("Set")
    press("Hour up")
    press("Minute down")
    press("Set")
    press("Toggle")  # Monday
    press("Minute down")
    press("Toggle")  # Sunday
    press("Hour up")  # does nothing here
    await asyncio.sleep(0.5)
    assert alarm_time("Alarm 1 time") == (23, 59)
    assert alarm_days(1) == ["Sunday"]
    press("Set")
    press("Toggle")
    press("Hold minute down")
    await asyncio.sleep(2)
    hour, minute = alarm_time("Alarm 2 time")
    assert hour == 11 and 52 <= minute <= 58, (hour, minute)
    assert states["Alarm 1"].state and not states["Alarm 2"].state
    press("Set")
    press("Toggle")
    await asyncio.sleep(0.5)
    assert alarm_days(2) == ["Monday"]
    assert alarm_days(1) == ["Sunday"]
    assert alarm_time("Alarm 1 time") == (23, 59)

    # The usual choices of days, in both directions.
    async def days_choice():
        await asyncio.sleep(1.5)
        return states["Alarm 2 days"].state

    assert await days_choice() == "Custom"
    for choice, days in ("Every day", DAYS), ("Monday to Friday", DAYS[:5]), ("Weekend", DAYS[5:]):
        api.select_command(keys["Alarm 2 days"], choice)
        assert await days_choice() == choice
        assert alarm_days(2) == days
    api.switch_command(keys["Alarm 2 Friday"], True)
    assert await days_choice() == "Custom"
    print("Alarm tests passed")


# An empty home folder, because saved settings go there.
with tempfile.TemporaryDirectory() as home:
    clock = subprocess.Popen([PROGRAM], env={"HOME": home}, stdout=subprocess.DEVNULL)
    try:
        asyncio.run(main())
    finally:
        clock.kill()
