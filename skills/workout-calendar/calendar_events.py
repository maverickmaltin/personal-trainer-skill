#!/usr/bin/env python3
"""Turn your 90-day plan into calendar events: every workout, the lighter weeks and the day-90 check-in.

  python3 calendar_events.py                       # what would go in the calendar, from your saved plan
  python3 calendar_events.py --events              # the same events as JSON, for the Google Calendar connector
  python3 calendar_events.py --ics workouts.ics    # a file to double-click into Apple Calendar or Outlook
  python3 calendar_events.py --time 6:30am --start 2027-01-04 --reminder 30

Each workout day is one weekly repeating event with the whole workout written inside it, so the
reminder on your phone shows exactly what to do. Reads ~/.claude/personal-trainer/plan.json
(made by /workout-plan; --plan to point elsewhere). Plain Python 3.9+, nothing to install.
"""
import argparse
import json
import os
import re
import sys
import uuid
from datetime import date, datetime, timedelta

HOME = os.path.expanduser(os.environ.get("PT_HOME", "~/.claude/personal-trainer"))
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
LONG = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def parse_time(text):
    t = (text or "").lower().strip()
    if not t:
        return None
    named = {"morning": "07:00", "lunch": "12:15", "noon": "12:00", "afternoon": "16:00", "after work": "18:00",
             "evening": "18:00", "night": "19:30"}
    for k, v in named.items():
        if k in t and not re.search(r"\d", t):
            return v
    m = re.search(r"(\d{1,2})(?:[:.](\d{2}))?\s*(am|pm|a\.m\.|p\.m\.)?", t)
    if not m:
        return None
    h, mi, ap = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").replace(".", "")
    if ap == "pm" and h < 12:
        h += 12
    if ap == "am" and h == 12:
        h = 0
    if not ap and 1 <= h <= 5:
        h += 12
    return "%02d:%02d" % (h % 24, mi)


def fmt_time(hhmm):
    h, m = map(int, hhmm.split(":"))
    ap = "am" if h < 12 else "pm"
    return ("%d:%02d %s" % (h % 12 or 12, m, ap)) if m else ("%d %s" % (h % 12 or 12, ap))


def fmt_date(d):
    return "%s %s %d" % (DAYS[d.weekday()], d.strftime("%b"), d.day)


def esc(text):
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def fold(line):
    out, b = [], line.encode("utf-8")
    while len(b) > 75:
        cut = 75 if not out else 74
        while cut > 0 and (b[cut] & 0xC0) == 0x80:  # don't split a character
            cut -= 1
        out.append(b[:cut].decode("utf-8"))
        b = b[cut:]
    out.append(b.decode("utf-8"))
    return "\r\n ".join(out)


def main():
    ap = argparse.ArgumentParser(description="Put your 90-day plan in your calendar.")
    ap.add_argument("--plan", default=os.path.join(HOME, "plan.json"))
    ap.add_argument("--time", default="", help='start time if the plan has none: "6:30am", "18:00"')
    ap.add_argument("--start", default="", help="first day (YYYY-MM-DD); default the plan's start, or the next workout day")
    ap.add_argument("--reminder", type=int, default=30, help="minutes before each workout (0 for none)")
    ap.add_argument("--events", action="store_true", help="print the events as JSON for the Google Calendar connector")
    ap.add_argument("--ics", default="", help="write a calendar file")
    a = ap.parse_args()

    if not os.path.exists(a.plan):
        sys.exit("No plan yet at %s. Make one with /workout-plan first." % a.plan)
    plan = json.load(open(a.plan))
    hhmm = parse_time(a.time) or plan.get("time")
    if not hhmm:
        sys.exit("No workout time yet. Pass --time (for example --time 6:30am).")
    today = date.today()
    start = datetime.strptime(a.start, "%Y-%m-%d").date() if a.start else datetime.strptime(plan["start"], "%Y-%m-%d").date()
    if start < today:
        start = today + timedelta(days=1)
    week1 = datetime.strptime(plan["week1"], "%Y-%m-%d").date()
    day90 = datetime.strptime(plan["day90"], "%Y-%m-%d").date()
    if a.start:  # a new start date moves the whole 90 days
        week1 = start - timedelta(days=start.weekday())
        day90 = start + timedelta(days=89)
    h, m = map(int, hhmm.split(":"))
    light = [week1 + timedelta(weeks=w - 1) for w in plan.get("light_weeks", [4, 8, 12])]
    light_txt = ", ".join(fmt_date(x) for x in light)

    events, panel = [], []
    total = 0
    for d in plan["days"]:
        wd = DAYS.index(d["weekday"])
        first = start + timedelta(days=(wd - start.weekday()) % 7)
        count = ((day90 - first).days // 7) + 1 if first <= day90 else 0
        if count <= 0:
            continue
        total += count
        mins = int(5 * -(-d["minutes"] // 5))
        begin = datetime(first.year, first.month, first.day, h, m)
        end = begin + timedelta(minutes=mins)
        desc = [d["name"] + " (about %d min)" % d["minutes"], "",
                "Warm up: 5 min easy cardio, then a light set of the first move."]
        desc += d["lines"]
        desc += ["", "Lighter weeks start %s: half the sets, same weights." % light_txt,
                 "Too hard or too easy? Every move has an easier and a harder version in your plan."]
        ev = {"summary": "Workout: %s" % d["name"], "startTime": begin.strftime("%Y-%m-%dT%H:%M:00"),
              "endTime": end.strftime("%Y-%m-%dT%H:%M:00"), "recurrenceData": ["RRULE:FREQ=WEEKLY;COUNT=%d" % count],
              "description": "\n".join(desc)}
        if a.reminder > 0:
            ev["overrideReminders"] = [{"method": "popup", "minutes": a.reminder}]
        else:
            ev["useDefaultReminders"] = False
        events.append(ev)
        panel.append("            %s %s  %-24s %d min · every week, %d times (%s to %s)" % (
            DAYS[wd], fmt_time(hhmm), d["name"], mins, count, fmt_date(first),
            fmt_date(first + timedelta(weeks=count - 1))))
    for i, wk in enumerate(light):
        if wk + timedelta(days=6) < start:
            continue
        events.append({"summary": "Lighter week: half the sets", "allDay": True,
                       "startTime": wk.strftime("%Y-%m-%dT00:00:00"),
                       "endTime": (wk + timedelta(days=7)).strftime("%Y-%m-%dT00:00:00"),
                       "availability": "AVAILABILITY_FREE",
                       "description": "Week %d of 13. Same moves and weights, half the sets. You come back stronger next week."
                                      % plan.get("light_weeks", [4, 8, 12])[i]})
    check = datetime(day90.year, day90.month, day90.day, h, m)
    events.append({"summary": "Day 90 check-in", "startTime": check.strftime("%Y-%m-%dT%H:%M:00"),
                   "endTime": (check + timedelta(minutes=15)).strftime("%Y-%m-%dT%H:%M:00"),
                   "description": "Same photo, same spot, same light, same clothes as day 1. Weigh in and measure your waist. "
                                  "Then run /body-forecast again to see how close you got to your forecast.",
                   "overrideReminders": [{"method": "popup", "minutes": 60 * 12}]})

    if a.events:
        print(json.dumps(events, indent=2))
        return

    out = ["CALENDAR    %d workouts, %s to %s, plus %d lighter-week banners and a day-90 check-in" % (
        total, fmt_date(start), fmt_date(day90), sum(1 for e in events if e.get("allDay")))]
    out.append("WORKOUTS" + panel[0][8:] if panel else "WORKOUTS    none")
    out += panel[1:]
    out.append("LIGHTER     Weeks starting %s (all-day banners, they don't block your time)" % light_txt)
    eve = check - timedelta(hours=12)
    out.append("DAY 90      %s %s: photo, weigh-in, waist (reminder %s %s)" % (
        fmt_date(day90), fmt_time(hhmm), fmt_date(eve.date()), fmt_time(eve.strftime("%H:%M"))))
    out.append("REMINDER    %s" % ("%d min before each workout" % a.reminder if a.reminder > 0 else "none"))
    holidays = []
    for d in plan["days"]:
        wd = DAYS.index(d["weekday"])
        day = start + timedelta(days=(wd - start.weekday()) % 7)
        while day <= day90:
            if (day.month, day.day) in ((12, 25), (1, 1), (12, 31), (12, 24)):
                holidays.append("%s (%s)" % (fmt_date(day), {(12, 25): "Christmas Day", (1, 1): "New Year's Day",
                                                            (12, 31): "New Year's Eve", (12, 24): "Christmas Eve"}[(day.month, day.day)]))
            day += timedelta(days=7)
    if holidays:
        out.append("HEADS-UP    Workouts land on %s. Move or delete those ones in your calendar if you're off." % ", ".join(sorted(holidays)))
    out.append("EVENTS      %d to create (%d repeating workouts, %d banners, 1 check-in)" % (
        len(events), len(panel), sum(1 for e in events if e.get("allDay"))))

    if a.ics:
        stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
        lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//personal-trainer-skill//EN", "CALSCALE:GREGORIAN"]
        for ev in events:
            lines += ["BEGIN:VEVENT", "UID:%s@personal-trainer-skill" % uuid.uuid4(), "DTSTAMP:" + stamp]
            if ev.get("allDay"):
                lines.append("DTSTART;VALUE=DATE:" + ev["startTime"][:10].replace("-", ""))
                lines.append("DTEND;VALUE=DATE:" + ev["endTime"][:10].replace("-", ""))
                lines.append("TRANSP:TRANSPARENT")
            else:
                lines.append("DTSTART:" + ev["startTime"].replace("-", "").replace(":", ""))
                lines.append("DTEND:" + ev["endTime"].replace("-", "").replace(":", ""))
            for r in ev.get("recurrenceData", []):
                lines.append(r)
            lines.append("SUMMARY:" + esc(ev["summary"]))
            lines.append("DESCRIPTION:" + esc(ev["description"]))
            for rem in ev.get("overrideReminders", []):
                lines += ["BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:" + esc(ev["summary"]),
                          "TRIGGER:-PT%dM" % rem["minutes"], "END:VALARM"]
            lines.append("END:VEVENT")
        lines.append("END:VCALENDAR")
        with open(a.ics, "w", newline="") as f:
            f.write("\r\n".join(fold(x) for x in lines) + "\r\n")
        out.append("FILE        %s: double-click it to add everything to Apple Calendar or Outlook" % a.ics)
    print("\n".join(out))


if __name__ == "__main__":
    main()
