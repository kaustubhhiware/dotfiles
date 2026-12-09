---
name: commute
description: "INVOKE WHEN: User asks to create commute calendar events for given days and start times, or runs /commute, for example `/commute Wed 10, next Thu 11:30, 19 10`. COVERS: Creating one Google Calendar commute event per entry (50 minutes by default, or the length given). The title is the emoji 🚂 and the color is Graphite. DO NOT INVOKE FOR: Other calendar events or events with attendees."
---

Create one Google Calendar commute event for each entry in the arguments:

> $ARGUMENTS

## Event format

Use the same values for every event:

- Title: `🚂`
- Length: 50 minutes by default, or the entry's duration. End time = start time + length.
- Color: Graphite (`colorId` `8`)
- Attendees, description, and location: none
- Reminders: calendar defaults (do not set reminder fields)

## Parse the arguments

Split the arguments on commas. Each entry has this form: `[next] <day> <time> [<minutes>]`.

Day:

- A number (`19`) is the day of the current month.
- A weekday name (`Wed`, `Wednesday`) is a day of the current week or the next week. The week runs Monday to Sunday. If that weekday is today or later in the current week, use the current week. If the weekday already passed this week, use the next week.
- `next` before a weekday (`next Thu`) is that weekday in the next week.
- A month name and a number (`Dec 3`, `3 Dec`) is that date. Use the next year if the date already passed this year.

Time:

- Use the 24-hour clock. `10` is 10:00 and `11:30` is 11:30. `18` is 18:00.
- If the entry has `am` or `pm` (`6pm`), use it.

Duration (optional):

- A last number after the time is the length in minutes. `Dec 3 7pm 30` is 19:00 to 19:30. `19 10 30` is 10:00 to 10:30.
- If it is missing, the length is 50 minutes.

## Steps

1. Run `date +"%F %a"` to get today's date and weekday. Use this date for all calculations. Do not guess the date.
2. Resolve each entry to a full date and start time. Write the resolved date in `YYYY-MM-DDTHH:MM:SS` form.
3. If an entry is unclear, stop and ask. Do not guess. Also ask if a day-of-month number is before today or does not exist in the current month.
4. If the schema of `mcp__claude_ai_Google_Calendar__create_event` is not loaded, load it with ToolSearch first.
5. Call `mcp__claude_ai_Google_Calendar__create_event` once per entry, all calls in the same turn. Pass `summary`, `startTime`, `endTime`, and `colorId`. Give the times with no UTC offset and no trailing `Z`. Do not set `timeZone`.
6. Reply with one line per created event: the weekday, the date, the time range, and the link. If a call failed, say so and name the entry.

## Examples

Assume today is Thursday 12 November.

- `/commute 19 10`: 19 November, 10:00 to 10:50.
- `/commute Fri 9`: 13 November (this week), 09:00 to 09:50.
- `/commute Wed 10`: 18 November (next week, because Wednesday already passed), 10:00 to 10:50.
- `/commute next Thu 10`: 19 November, 10:00 to 10:50.
- `/commute Dec 3 7pm 30`: 3 December, 19:00 to 19:30 (30 minutes).
- `/commute Wed 10 20`: 18 November, 10:00 to 10:20 (20 minutes).
- `/commute Wed 10, Fri 11:30`: two events, 18 November 10:00 and 13 November 11:30.
