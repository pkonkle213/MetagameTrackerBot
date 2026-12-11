---
name: Discord task time zones
description: Use correct IANA timezone behavior for discord.py scheduled task times.
---

Use `zoneinfo.ZoneInfo` for timezone-aware `discord.ext.tasks.loop(time=...)` schedules. Do not attach a `pytz` timezone directly to a `datetime.time` object.

**Why:** Directly attaching a `pytz` zone can use its historical local-mean-time offset (for example, `-04:56` for New York), causing discord.py clock-drift warnings.

**How to apply:** Use an IANA zone such as `America/New_York`; it supplies the correct EST/EDT offset based on the date.
