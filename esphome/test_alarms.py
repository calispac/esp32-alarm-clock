"""Rings the alarms on a computer: esphome compile test_alarms.yaml && python test_alarms.py"""

import asyncio
import datetime
from pathlib import Path
import subprocess
import tempfile

from aioesphomeapi import APIClient, LogLevel

PROGRAM = next(p for p in Path(".esphome/build/test-alarms").rglob("program") if p.is_file())


async def main():
    api = APIClient("127.0.0.1", 6053, None)
    for _ in range(50):
        try:
            await api.connect()
            break
        except Exception:
            await asyncio.sleep(0.2)

    keys, states, sounds = {}, {}, []
    for entity in (await api.list_entities_services())[0]:
        keys[entity.name] = entity.key
    names = {key: name for name, key in keys.items()}
    api.subscribe_states(lambda state: states.update({names[state.key]: state}))

    def log(message):
        text = message.message.decode()
        if "SOUND " in text:
            sounds.append(text.split("SOUND ")[1].split("\x1b")[0].strip())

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

    await asyncio.sleep(1)
    weekend = datetime.date.today().weekday() >= 5
    today, other = ("Weekend alarm", "Weekday alarm")[:: 1 if weekend else -1]

    # Off, or for the other days: silent.
    api.switch_command(keys[other], True)
    ring_in_2_seconds(f"{other} time")
    ring_in_2_seconds(f"{today} time")
    await asyncio.sleep(4)
    await expect(within=0)

    # Rings, snoozes, rings again, stops.
    api.switch_command(keys[today], True)
    ring_in_2_seconds(f"{today} time")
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
    ring_in_2_seconds(f"{today} time")
    await expect("radio", within=4)
    press("Set")
    await expect("stop", within=1)
    press("Stop alarm")
    await expect("stop", within=1)
    await asyncio.sleep(3)
    await expect(within=0)

    # The radio stops working while it rings: beeps, again and again.
    ring_in_2_seconds(f"{today} time")
    await expect("radio", within=4)
    await asyncio.sleep(4)
    await expect(within=0)
    api.switch_command(keys["Radio works"], False)
    await expect("beep", "beep", "beep", within=10)
    press("Stop alarm")
    await expect("stop", within=1)

    # Settings with the buttons: one press of Set for the weekday alarm, two for the weekend.
    api.time_command(keys["Weekday alarm time"], 23, 0, 0)
    api.time_command(keys["Weekend alarm time"], 12, 0, 0)
    press("Set")
    press("Hour up")
    press("Minute down")
    await asyncio.sleep(0.5)
    assert alarm_time("Weekday alarm time") == (23, 59)
    press("Set")
    before = states["Weekend alarm"].state
    press("Toggle")
    press("Hold minute down")
    await asyncio.sleep(2)
    hour, minute = alarm_time("Weekend alarm time")
    assert hour == 11 and 52 <= minute <= 58, (hour, minute)
    assert states["Weekend alarm"].state is not before
    assert alarm_time("Weekday alarm time") == (23, 59)
    print("Alarm tests passed")


# An empty home folder, because saved settings go there.
with tempfile.TemporaryDirectory() as home:
    clock = subprocess.Popen([PROGRAM], env={"HOME": home}, stdout=subprocess.DEVNULL)
    try:
        asyncio.run(main())
    finally:
        clock.kill()
