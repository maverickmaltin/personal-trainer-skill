---
name: workout-calendar
description: "Put every workout from the user's 90-day plan into their calendar: each workout day as a weekly event at their time with the whole workout written inside it and a reminder, plus the lighter weeks and a day-90 check-in. Adds them to Google Calendar after a yes, or makes a file for Apple Calendar and Outlook. Use for /workout-calendar, \"put my workouts in my calendar\", \"schedule my workouts\", \"remind me to train\", \"add it to Google Calendar\"."
argument-hint: "[the time you train, if it's changed]"
---

# /workout-calendar

The plan only works if it happens, and what's in the calendar happens. This puts all 13 weeks in
at once: every workout day as a weekly event at the time they train, with the whole workout
inside it, so the reminder on their phone says exactly what to do today.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/calendar_events.py"                   # what would go in, from the saved plan
python3 "${CLAUDE_SKILL_DIR}/calendar_events.py" --events          # the same events as JSON, for Google Calendar
python3 "${CLAUDE_SKILL_DIR}/calendar_events.py" --ics workouts.ics   # a file for Apple Calendar or Outlook
```

If `${CLAUDE_SKILL_DIR}` isn't filled in, the folder is `~/.claude/skills/workout-calendar/`.
Python 3, nothing else. It reads `~/.claude/personal-trainer/plan.json`, from `/workout-plan`.
`--time 6:30am` changes the time, `--start 2027-01-04` moves the whole 90 days, and
`--reminder 60` changes the reminder (minutes before; 0 for none).

## Before you run it

1. **No plan yet?** Run `/workout-plan` first. The calendar comes from it.
2. **Which calendar.** If a Google Calendar connector is connected in this chat (its tools include
   `create_event`), use it. Otherwise make the `.ics` file. Don't ask which if only one works.
3. **The time:** use the plan's. If it has none, ask once ("what time do you usually train?").

## Show it, then ask

Run the tool and show its panel in a code block:

```
CALENDAR    39 workouts, Mon Dec 21 to Sat Mar 20, plus 3 lighter-week banners and a day-90 check-in
WORKOUTS    Mon 6:30 am  Full body A              30 min · every week, 13 times (Mon Dec 21 to Mon Mar 15)
            Wed 6:30 am  Full body B              30 min · every week, 13 times (Wed Dec 23 to Wed Mar 17)
            Fri 6:30 am  Full body C              30 min · every week, 13 times (Fri Dec 25 to Fri Mar 19)
LIGHTER     Weeks starting Mon Jan 11, Mon Feb 8, Mon Mar 8 (all-day banners, they don't block your time)
DAY 90      Sat Mar 20 6:30 am: photo, weigh-in, waist (reminder Fri Mar 19 6:30 pm)
REMINDER    30 min before each workout
HEADS-UP    Workouts land on Fri Dec 25 (Christmas Day), Fri Jan 1 (New Year's Day). ...
EVENTS      7 to create (3 repeating workouts, 3 banners, 1 check-in)
```

**With Google Calendar connected,** check the first two weeks for clashes: list their events at
those times (read only) and name any ("Wed Dec 23 6:30 am clashes with 'Dentist'"). Then ask, in
its own line, with the numbers: **"Add these 7 events (39 workouts) to your Google Calendar?"**
Nothing goes in their calendar until they say yes.

## After a yes: Google Calendar

Run the tool with `--events` and create each event with the connector's `create_event`, passing
each field as it is (`summary`, `startTime`, `endTime`, `recurrenceData`, `description`,
`overrideReminders` or `useDefaultReminders`, `allDay`, `availability`). Leave `timeZone` out: the
times are the user's own local times, and the calendar fills in their time zone. Create them on
their main calendar unless they named another.

Save what you made to `~/.claude/personal-trainer/calendar.json` (each event's id, summary and
start), so "move my workouts" or "take them out" can find them later. Then say how many went in,
and that they'll show on their phone too.

If one fails, say which, and don't create it twice. If the connector isn't working, make the
`.ics` file instead.

## Without it: the calendar file

Run the tool with `--ics` and write the file to the user's current folder (`workouts.ics`). Then:

- **Mac (Apple Calendar):** double-click the file, pick a calendar, click OK. Pick an iCloud
  calendar and the workouts show on their iPhone too.
- **Outlook:** double-click it, or File, Open and Export, Import/Export.
- **Google Calendar on the web:** the gear icon, Settings, Import and export, Import, select the
  file, then Import.

Nothing's added until they open the file.

## Changing it

- **New time or days:** run `/workout-plan` again if the days changed, then this again. If you
  made Google events before, ask before changing them: delete the old ones from `calendar.json`
  (after a yes) and add the new ones.
- **A busy week:** move or delete just those days in their calendar app. The series stays.
- **Take it all out:** delete the events in `calendar.json`, after a yes that names how many.

## The gate

Nothing goes into anyone's calendar without a yes to the exact list. The last line of every run
is the question: **add them, or change the time first?** (With the file, nothing needs a yes,
so ask instead: **is that time right, or want it changed?**)
