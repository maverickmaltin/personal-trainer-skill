#!/usr/bin/env python3
"""Build a 90-day workout plan around your goal, the equipment you have and your week.

  python3 plan.py --goal lose --equipment "dumbbells, bench" --days mon,wed,fri --minutes 30 --time 6:30am --level new
  python3 plan.py --goal muscle --equipment gym --days 4 --minutes 60 --level some --avoid "left knee"
  python3 plan.py --goal fit --equipment none --days 3 --minutes 20

Every exercise is picked from what you actually have. The sets are fitted into your minutes,
moves that load a sore knee, back, shoulder, wrist or hip are swapped out, and the plan runs
13 weeks (90 days) with lighter weeks 4, 8 and 12. It writes plan.md and plan.json to
~/.claude/personal-trainer/ (--out to change), which /workout-calendar and /body-forecast read.
Plain Python 3.9+, nothing to install.
"""
import argparse
import json
import os
import re
import sys
from datetime import date, datetime, timedelta

HOME = os.path.expanduser(os.environ.get("PT_HOME", "~/.claude/personal-trainer"))
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
LONG = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
LEVELS = {"new": 0, "some": 1, "experienced": 2}
GOAL_NAMES = {"lose": "Lose fat", "tone": "Tone up", "muscle": "Build muscle",
              "strength": "Get stronger", "fit": "Get fit"}
WEEKS = 13
LIGHT_WEEKS = [4, 8, 12]


def ex(name, needs="", flags="", level="new", cue="", easier="", harder="", spec="", uni=False, only=""):
    alts = [frozenset(a.split("+")) for a in needs.split("|")] if needs else [frozenset()]
    return {"name": name, "needs": alts, "flags": set(flags.split()), "level": LEVELS[level], "cue": cue,
            "easier": easier, "harder": harder, "spec": spec, "uni": uni, "only": set(only.split())}


# Each list is in order of preference: the first one you have the gear for (and that doesn't
# load a sore spot) wins. "a+b" needs both, "a|b" needs either, "" needs nothing.
LIB = {
    "squat": [
        ex("Back squat", "barbell", "knee hip back", "some", "Brace, sit down between your hips, knees out over your toes, chest up", "Goblet squat", "Pause squat (2 s at the bottom)"),
        ex("Goblet squat", "dumbbells|kettlebell", "knee hip", "new", "Weight at your chest, sit down between your heels, elbows inside your knees", "Squat to a bench", "3-second lowering"),
        ex("Leg press", "machines", "knee hip", "new", "Feet shoulder-width, lower until your lower back starts to lift, don't lock your knees", "Shorter range", "Pause at the bottom"),
        ex("Bodyweight squat", "", "knee hip", "new", "Arms forward, sit back and down, heels flat", "Squat to a chair", "3-second lowering, or hold a backpack"),
        ex("Band squat", "bands", "knee hip", "new", "Stand on the band, handles at your shoulders, sit back and down", "Squat to a chair", "Thicker band"),
        ex("Squat to a bench", "", "", "new", "Sit back to a bench or chair at a height that doesn't hurt, stand straight back up", "Higher seat", "Lower seat, or hold a weight"),
    ],
    "hinge": [
        ex("Deadlift", "barbell", "back", "some", "Bar over mid-foot, flat back, push the floor away, stand tall", "Romanian deadlift", "Pause just off the floor", only="strength"),
        ex("Romanian deadlift", "barbell", "back", "some", "Soft knees, push your hips back, bar close to your legs, flat back", "Dumbbell Romanian deadlift", "3-second lowering"),
        ex("Dumbbell Romanian deadlift", "dumbbells", "back", "new", "Soft knees, push your hips back, weights close to your legs, flat back, stop when your hamstrings feel tight", "Lighter, shorter range", "Single-leg version"),
        ex("Kettlebell swing", "kettlebell", "back", "some", "Hike it back between your legs, snap your hips forward, arms just guide it", "Kettlebell deadlift", "Heavier bell"),
        ex("Kettlebell deadlift", "kettlebell", "back", "new", "Bell between your feet, flat back, push the floor away, stand tall", "Lighter bell", "Kettlebell swing"),
        ex("Cable pull-through", "cable", "", "new", "Face away from the cable, rope between your legs, hinge back and stand tall", "Lighter", "Pause at the top"),
        ex("Band good morning", "bands", "back", "new", "Band under your feet and behind your neck, soft knees, hinge forward with a flat back", "Lighter band", "Thicker band"),
        ex("Glute bridge", "", "", "new", "Feet flat, push through your heels, squeeze your glutes for 1 s at the top", "Smaller range", "Single-leg glute bridge"),
    ],
    "glute": [
        ex("Hip thrust", "bench+barbell|bench+dumbbells", "", "new", "Upper back on the bench, chin tucked, drive through your heels, squeeze 1 s at the top", "Glute bridge", "Single-leg hip thrust"),
        ex("Cable pull-through", "cable", "", "new", "Face away from the cable, rope between your legs, hinge back and stand tall", "Lighter", "Pause at the top"),
        ex("Dumbbell glute bridge", "dumbbells|kettlebell", "", "new", "Weight on your hips, feet flat, push through your heels, squeeze at the top", "No weight", "Pause 2 s at the top"),
        ex("Band pull-through", "bands", "", "new", "Band anchored low behind you, hinge back, stand tall squeezing your glutes", "Lighter band", "Thicker band"),
        ex("Glute bridge", "", "", "new", "Feet flat, push through your heels, squeeze your glutes for 1 s at the top", "Smaller range", "Single-leg glute bridge"),
        ex("Single-leg Romanian deadlift", "dumbbells|kettlebell", "back", "new", "Weight in the hand opposite the standing leg, hinge forward as the back leg lifts, hips square, flat back", "Hold a wall with your free hand", "Heavier, no wall", uni=True),
        ex("Single-leg glute bridge", "", "", "new", "One foot flat, other leg up, push through the heel, squeeze at the top", "Two legs", "Pause 2 s at the top", uni=True),
    ],
    "hpush": [
        ex("Bench press", "barbell+bench", "shoulder wrist", "some", "Feet planted, shoulder blades pinched, lower to mid-chest, press up", "Dumbbell bench press", "Pause on your chest"),
        ex("Dumbbell bench press", "dumbbells+bench", "", "new", "Palms facing in if your shoulders are touchy, lower to chest level, press up", "Lighter", "3-second lowering"),
        ex("Machine chest press", "machines", "", "new", "Handles at mid-chest, press out, control it back", "Lighter", "Pause at your chest"),
        ex("Push-up", "", "wrist", "new", "Body in a straight line, elbows at about 45 degrees, chest to fist height", "Incline push-up (hands on a bench or counter)", "Feet-elevated push-up"),
        ex("Dumbbell floor press", "dumbbells", "", "new", "Lie on the floor, lower until your elbows touch, press up", "Lighter", "Pause with your elbows down"),
        ex("Band chest press", "bands", "", "new", "Band behind your back or anchored, press forward to straight arms", "Lighter band", "Thicker band"),
        ex("Push-up on your fists", "", "", "new", "Fists under your shoulders so your wrists stay straight, body in a line", "On your knees", "Slower lowering"),
    ],
    "hpull": [
        ex("Barbell row", "barbell", "back", "some", "Hinge to about 45 degrees, flat back, pull the bar to your belly button", "Chest-supported dumbbell row", "Pause at the top"),
        ex("Chest-supported dumbbell row", "dumbbells+bench", "", "new", "Chest on an incline bench, pull your elbows back toward your pockets", "Lighter", "Pause 1 s at the top"),
        ex("Seated cable row", "cable", "", "new", "Sit tall, pull the handle to your stomach, squeeze your shoulder blades", "Lighter", "Pause 1 s"),
        ex("One-arm dumbbell row", "dumbbells", "", "new", "One hand and knee on a bench or chair, flat back, pull the weight to your hip", "Lighter", "3-second lowering", uni=True),
        ex("Inverted row", "barbell|suspension", "", "new", "Under a bar or straps at hip height, body straight, pull your chest up", "More upright", "Feet on a bench"),
        ex("Kettlebell row", "kettlebell", "", "new", "Hand on a chair, flat back, pull the bell to your hip", "Lighter", "Pause at the top", uni=True),
        ex("Band row", "bands", "", "new", "Band anchored at chest height, pull your elbows back, squeeze your shoulder blades", "Step closer", "Step back, or a thicker band"),
        ex("Prone Y-T raise", "", "", "new", "Lie face down, thumbs up, lift your arms in a Y then a T, squeeze between your shoulder blades", "Smaller range", "Hold 2 s at the top"),
    ],
    "vpush": [
        ex("Overhead press", "barbell", "shoulder back", "some", "Squeeze your glutes, press straight up, head through at the top", "Seated dumbbell shoulder press", "Pause at the top"),
        ex("Seated dumbbell shoulder press", "dumbbells+bench", "shoulder", "new", "Back against the bench, palms facing in, press up", "Lighter", "3-second lowering"),
        ex("Landmine press", "barbell", "", "new", "One end of the bar in a corner, press the other end up and forward", "Two hands", "One arm, kneeling"),
        ex("Machine shoulder press", "machines", "shoulder", "new", "Handles at shoulder height, press up, control it down", "Lighter", "Pause at the top"),
        ex("Standing dumbbell shoulder press", "dumbbells", "shoulder", "new", "Squeeze your glutes, press straight up, don't lean back", "Seated", "3-second lowering"),
        ex("Kettlebell press", "kettlebell", "shoulder", "new", "Bell resting on the back of your wrist, press up one arm at a time", "Lighter", "Pause at the top", uni=True),
        ex("Band overhead press", "bands", "shoulder", "new", "Stand on the band, press the handles overhead", "Lighter band", "Thicker band"),
        ex("Pike push-up", "", "shoulder wrist", "new", "Hips high in an upside-down V, lower your head toward the floor between your hands", "Hands on a bench", "Feet on a bench"),
        ex("Incline push-up", "", "wrist", "new", "Hands on a bench or counter, body straight, chest to the edge", "Higher surface", "Lower surface"),
        ex("Wall slide", "", "", "new", "Back and arms against a wall, slide your arms up from a W to a Y", "Smaller range", "Lift your hands off the wall at the top"),
    ],
    "vpull": [
        ex("Pull-up", "pullup", "shoulder", "some", "Hands just outside your shoulders, pull your chest to the bar, lower all the way", "Band-assisted, or slow lowering", "Add weight"),
        ex("Lat pulldown", "cable|machines", "", "new", "Pull the bar to your upper chest, elbows down and in", "Lighter", "3-second lowering"),
        ex("Pull-up negatives", "pullup", "shoulder", "new", "Jump or step up to the top, lower yourself slowly for 3 to 5 s", "Use a band", "Slower (5 s)"),
        ex("Band lat pulldown", "bands", "", "new", "Band anchored high (top of a door), kneel, pull your elbows down to your ribs", "Lighter band", "Thicker band"),
        ex("Dumbbell pullover", "dumbbells+bench", "shoulder", "new", "Lie on a bench, weight over your chest, lower it behind your head with soft elbows, pull it back", "Lighter", "3-second lowering"),
        ex("Superman pull", "", "", "new", "Lie face down, arms overhead, lift your chest a little and pull your elbows down to your ribs", "Smaller range", "Hold 2 s"),
    ],
    "single": [
        ex("Dumbbell reverse lunge", "dumbbells", "knee hip", "new", "Step back, lower your back knee toward the floor, front shin fairly upright", "No weights", "Heavier", uni=True),
        ex("Bulgarian split squat", "", "knee hip", "some", "Back foot on a bench or chair, lower straight down, front heel flat", "Split squat (back foot on the floor)", "Hold weights", uni=True),
        ex("Reverse lunge", "", "knee hip", "new", "Step back, lower your back knee toward the floor, push up through your front heel", "Hold a chair", "Hold weights", uni=True),
        ex("Step-up", "", "knee hip", "new", "Whole foot on a sturdy step or bench, drive up through your heel", "Lower step", "Hold weights", uni=True),
        ex("Single-leg Romanian deadlift", "dumbbells|kettlebell", "back", "new", "Weight in the hand opposite the standing leg, hinge forward as the back leg lifts, hips square, flat back", "Hold a wall with your free hand", "Heavier, no wall", uni=True),
        ex("Single-leg glute bridge", "", "", "new", "One foot flat, other leg up, push through the heel, squeeze at the top", "Two legs", "Pause 2 s at the top", uni=True),
    ],
    "core": [
        ex("Dead bug", "", "", "new", "Low back pressed into the floor, slowly lower the opposite arm and leg", "Move just your legs", "Hold a light weight", spec="8 each side"),
        ex("Plank", "", "", "new", "Elbows under your shoulders, squeeze your glutes, don't let your hips sag", "On your knees", "Lift one foot", spec="30-45 s"),
        ex("Pallof press", "bands|cable", "", "new", "Side-on to the anchor, press your hands straight out and don't let them twist", "Step closer", "Step further away", spec="10 each side"),
        ex("Side plank", "", "shoulder", "new", "Elbow under your shoulder, body in a line, hips high", "Knees bent", "Lift your top leg", spec="20-30 s each side"),
        ex("Bird dog", "", "", "new", "On hands and knees, reach the opposite arm and leg long, hips level", "Just your legs", "Pause 2 s", spec="8 each side"),
        ex("Hanging knee raise", "pullup", "shoulder", "some", "Hang still, lift your knees to your chest without swinging", "Lying knee raise", "Straight legs", spec="8-12"),
        ex("Farmer carry", "dumbbells|kettlebell", "", "new", "Heavy weights at your sides, stand tall, walk slowly", "Lighter", "Heavier", spec="30-40 s"),
    ],
    "biceps": [
        ex("Dumbbell curl", "dumbbells", "", "new", "Elbows at your sides, curl up, lower slowly", "Lighter", "3-second lowering"),
        ex("Cable curl", "cable", "", "new", "Elbows at your sides, curl up, lower slowly", "Lighter", "Pause at the top"),
        ex("Band curl", "bands", "", "new", "Stand on the band, elbows at your sides, curl up", "Lighter band", "Thicker band"),
        ex("Kettlebell curl", "kettlebell", "", "new", "Hold the handle, elbows at your sides, curl up", "Lighter", "3-second lowering"),
        ex("Chin-up", "pullup", "shoulder", "some", "Palms facing you, pull your chest to the bar", "Slow lowering only", "Add weight"),
    ],
    "triceps": [
        ex("Cable pushdown", "cable", "", "new", "Elbows pinned at your sides, push down to straight arms", "Lighter", "Pause at the bottom"),
        ex("Band pushdown", "bands", "", "new", "Band anchored high, elbows at your sides, push down", "Lighter band", "Thicker band"),
        ex("Overhead dumbbell extension", "dumbbells", "shoulder", "new", "One dumbbell overhead in both hands, lower it behind your head, press up", "Lighter", "3-second lowering"),
        ex("Close-grip push-up", "", "wrist", "new", "Hands under your shoulders, elbows brushing your sides", "Incline or on your knees", "Feet raised"),
        ex("Bench dip", "", "shoulder wrist", "new", "Hands on a bench or chair behind you, lower until your elbows bend to 90 degrees", "Knees bent", "Legs straight"),
    ],
    "lateral": [
        ex("Dumbbell lateral raise", "dumbbells", "shoulder", "new", "Slight bend in your elbows, raise to shoulder height, lower slowly", "Lighter", "Pause at the top"),
        ex("Cable lateral raise", "cable", "shoulder", "new", "Side-on to the cable, raise to shoulder height", "Lighter", "Pause at the top"),
        ex("Band lateral raise", "bands", "shoulder", "new", "Stand on the band, raise your hands out to shoulder height", "Lighter band", "Thicker band"),
    ],
    "rear": [
        ex("Face pull", "cable|bands", "", "new", "Pull the rope or band to your forehead, elbows high, squeeze your shoulder blades", "Lighter", "Pause 1 s"),
        ex("Rear-delt fly", "dumbbells", "", "new", "Hinge forward, soft elbows, raise the weights out to the sides", "Lighter", "Pause at the top"),
        ex("Prone Y-T raise", "", "", "new", "Lie face down, thumbs up, lift your arms in a Y then a T", "Smaller range", "Hold 2 s at the top"),
    ],
    "hamcurl": [
        ex("Leg curl", "machines", "", "new", "Curl your heels toward you, lower slowly", "Lighter", "Pause at the top"),
        ex("Sliding leg curl", "", "", "new", "On your back, heels on a towel on a smooth floor, lift your hips and slide your heels in and out", "Hips down", "One leg at a time"),
        ex("Glute bridge", "", "", "new", "Feet flat, push through your heels, squeeze your glutes for 1 s at the top", "Smaller range", "Single-leg glute bridge"),
    ],
    "calf": [
        ex("Calf raise", "", "", "new", "On the edge of a step if you have one, rise all the way up, lower slowly", "Both feet on a flat floor", "One foot, or hold a weight", spec="12-20"),
    ],
}
FALLBACK = {"biceps": "hpull", "triceps": "hpush", "lateral": "vpush", "rear": "hpull", "hamcurl": "hinge",
            "vpull": "hpull", "single": "hinge", "calf": "core"}

TEMPLATES = {
    "Full body A": ["squat:0", "hpush:0", "hinge:0", "hpull:0", "single:0", "core:0"],
    "Full body B": ["glute:0", "vpush:0", "single:1", "vpull:0", "core:1", "calf:0"],
    "Full body C": ["squat:1", "hpush:1", "hinge:1", "hpull:1", "core:2", "rear:0"],
    "Upper A": ["hpush:0", "hpull:0", "vpush:0", "vpull:0", "biceps:0", "triceps:0"],
    "Upper B": ["vpush:1", "hpull:1", "hpush:1", "vpull:1", "lateral:0", "rear:0"],
    "Lower A": ["squat:0", "hinge:0", "single:0", "hamcurl:0", "calf:0", "core:0"],
    "Lower B": ["glute:0", "squat:1", "single:1", "hamcurl:0", "core:1", "calf:0"],
    "Push A": ["hpush:0", "vpush:0", "hpush:1", "triceps:0", "lateral:0", "core:0"],
    "Pull A": ["vpull:0", "hpull:0", "hpull:1", "rear:0", "biceps:0", "core:1"],
    "Legs A": ["squat:0", "hinge:0", "single:0", "hamcurl:0", "calf:0", "core:2"],
    "Push B": ["vpush:1", "hpush:1", "hpush:2", "triceps:1", "lateral:0", "core:1"],
    "Pull B": ["hpull:1", "vpull:1", "hpull:2", "rear:1", "biceps:1", "core:2"],
    "Legs B": ["glute:0", "squat:1", "single:1", "hamcurl:1", "calf:0", "core:0"],
}
# For "get stronger", each day leads with one heavy lift.
STRENGTH_MAIN = {"Full body A": "squat", "Full body B": "hinge", "Full body C": "hpush", "Upper A": "hpush",
                 "Upper B": "vpush", "Lower A": "squat", "Lower B": "hinge", "Push A": "hpush", "Push B": "vpush",
                 "Pull A": "vpull", "Pull B": "hpull", "Legs A": "squat", "Legs B": "hinge"}
LOADED_FIRST = {"squat", "hinge", "glute", "hpush", "hpull", "vpush", "vpull", "single", "hamcurl"}
ROUND = {"lose": 2.5, "tone": 2.5, "fit": 2.5, "muscle": 3.0, "strength": 3.2}
MAXSETS = {"lose": 4, "tone": 4, "fit": 3, "muscle": 4, "strength": 4}
GEAR_NAMES = {"pullup": "pull-up bar", "cardio": "cardio machine", "suspension": "TRX or rings"}
SPLITS = {
    1: ["Full body A"],
    2: ["Full body A", "Full body B"],
    3: ["Full body A", "Full body B", "Full body C"],
    4: ["Upper A", "Lower A", "Upper B", "Lower B"],
    5: ["Upper A", "Lower A", "Conditioning and core", "Upper B", "Lower B"],
    6: ["Push A", "Pull A", "Legs A", "Push B", "Pull B", "Legs B"],
}
DEFAULT_DAYS = {1: [2], 2: [0, 3], 3: [0, 2, 4], 4: [0, 1, 3, 4], 5: [0, 1, 2, 3, 4], 6: [0, 1, 2, 3, 4, 5]}
REPS = {"lose": "10-15", "tone": "10-12", "muscle": "8-12", "strength": "8-10", "fit": "10-12"}
REST = {"lose": "45-60 s", "tone": "60 s", "muscle": "60-90 s", "strength": "90 s", "fit": "45 s"}

EQUIP_WORDS = [
    ("gym", r"gym|fitness (centre|center|club)|planet fitness|ymca|leisure cent"),
    ("barbell", r"barbell|squat rack|power rack|\brack\b|olympic bar|plates"),
    ("dumbbells", r"dumb ?bells?|\bdbs?\b|adjustable"),
    ("kettlebell", r"kettle ?bells?|\bkbs?\b"),
    ("bench", r"bench"),
    ("bands", r"\bbands?\b|resistance|loop|tubes?"),
    ("pullup", r"pull[- ]?up|chin[- ]?up|doorway bar"),
    ("cable", r"cable"),
    ("machines", r"machine"),
    ("cardio", r"bike|peloton|treadmill|rower|rowing|elliptical|stair ?master|spin|assault|cross ?trainer"),
    ("suspension", r"trx|rings|suspension"),
]
ALL_GYM = {"barbell", "dumbbells", "kettlebell", "bench", "bands", "pullup", "cable", "machines", "cardio"}
BODY_WORDS = [("knee", r"knee|acl|mcl|menisc|patell|ankle"), ("back", r"back|spine|disc|sciatic|lumbar"),
              ("shoulder", r"shoulder|rotator|neck"), ("wrist", r"wrist|carpal|elbow"), ("hip", r"hip")]


def parse_goal(text):
    t = (text or "").lower()
    for key, pat in [("strength", r"strong|strength|power|heav"), ("tone", r"tone|toned|recomp"),
                     ("muscle", r"muscle|build|bulk|size|gain|bigger|hypertroph"),
                     ("lose", r"lose|loss|fat|weight|lean|cut|slim|shred"),
                     ("fit", r"fit|health|energy|general|active|cardio|stamina|endurance|run|move")]:
        if re.search(pat, t):
            return key
    return "fit"


def parse_equipment(text):
    t = (text or "").lower()
    if re.search(r"\b(none|nothing|no equipment|bodyweight|body weight|just me)\b", t) and not re.search(r"band|bell|bench|bar", t):
        return set()
    have = set()
    for key, pat in EQUIP_WORDS:
        if re.search(pat, t):
            have |= ALL_GYM if key == "gym" else {key}
    return have


def parse_avoid(text):
    t = (text or "").lower()
    flags, names, shown = set(), [], []
    for key, pat in BODY_WORDS:
        if re.search(pat, t):
            flags.add(key)
    for word in re.split(r"[,;/]| and | or ", t):
        w = re.sub(r"\b(no|avoid|hate|bad|sore|left|right|my|i|don't|dont|like|can't|cant|do|any|more)\b", " ", word).strip()
        if not w or any(re.search(p, w) for _, p in BODY_WORDS):
            continue
        stem = re.sub(r"(ing|ees|es|s)$", "", w)
        stem = {"burp": "burpee", "lung": "lunge", "squatt": "squat", "jump": "jump"}.get(stem, stem)
        if len(stem) >= 3:
            names.append(stem)
            shown.append(w)
    return flags, names, shown


def parse_days(text):
    t = (text or "").lower().strip()
    if re.fullmatch(r"\d+", t):
        n = max(1, min(6, int(t)))
        return DEFAULT_DAYS[n], int(t)
    if "weekday" in t:
        return [0, 1, 2, 3, 4], 5
    if "every day" in t or "everyday" in t or "daily" in t:
        return [0, 1, 2, 3, 4, 5], 7
    picked = []
    for i, d in enumerate(["mo", "tu", "we", "th", "fr", "sa", "su"]):
        if re.search(r"\b" + d, t):
            picked.append(i)
    if "weekend" in t:
        picked += [5, 6]
    picked = sorted(set(picked))
    return picked, len(picked)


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
    if not ap and 1 <= h <= 5:  # "5:30" with no am/pm almost always means evening for a workout
        h += 12
    return "%02d:%02d" % (h % 24, mi)


def fmt_time(hhmm):
    h, m = map(int, hhmm.split(":"))
    ap = "am" if h < 12 else "pm"
    h12 = h % 12 or 12
    return ("%d:%02d %s" % (h12, m, ap)) if m else ("%d %s" % (h12, ap))


def fmt_date(d):
    return "%s %s %d" % (DAYS[d.weekday()], d.strftime("%b"), d.day)


def usable(e, have, flags, names, level, goal, main=False):
    if e["only"] and (goal not in e["only"] or not main):
        return False
    if e["level"] > level or (e["flags"] & flags):
        return False
    if any(n in e["name"].lower() for n in names):
        return False
    return any(req <= have for req in e["needs"])


def pick(pattern, variant, have, flags, names, level, goal, used, main=False):
    seen = set()
    while pattern and pattern not in seen:
        seen.add(pattern)
        options = [e for e in LIB[pattern] if usable(e, have, flags, names, level, goal, main)]
        fresh = [e for e in options if e["name"] not in used]
        if pattern in LOADED_FIRST and have:
            loaded = [e for e in fresh if any(req for req in e["needs"])]
            if loaded:
                # you own the gear, so day B rotates between weighted moves, not down to bodyweight
                fresh = loaded
            elif FALLBACK.get(pattern) in LIB:
                # no weighted version of this move: a weighted move for the same muscles beats bodyweight
                alt = [e for e in LIB[FALLBACK[pattern]] if usable(e, have, flags, names, level, goal, main)
                       and e["name"] not in used and any(req for req in e["needs"])]
                if alt:
                    return alt[variant % len(alt)]
        if fresh:
            return fresh[variant % len(fresh)]
        pattern = FALLBACK.get(pattern)
    return None


def scheme(minutes, goal):
    """How the minutes are spent: a circuit, or a main lift, supersets and a finisher."""
    if minutes < 26:
        rounds = max(2, min(4, (minutes - 5) // 4))
        return {"circuit": True, "slots": 4, "rounds": rounds, "minutes": 5 + rounds * 4}
    short, mid = minutes < 38, minutes < 53
    main, main_time = None, 0
    if goal == "strength":
        main = "3 x 5" if short else "4 x 5" if mid else "5 x 5"
        main_time = {"3 x 5": 11, "4 x 5": 14, "5 x 5": 17}[main]
        pairs = 1 if short else 2
    elif goal == "fit":
        pairs = 2 if minutes < 53 else 3
    else:
        pairs = 2 if short else 3
    fin = {"lose": (6, 10, 12), "tone": (5, 6, 8), "fit": (8, 15, 20), "muscle": (0, 0, 6), "strength": (0, 0, 0)}[goal]
    fin = fin[0] if short else fin[1] if mid else fin[2]
    r = ROUND[goal]

    def fit_sets(fin_min):
        return int((minutes - 5 - main_time - fin_min - 2 * pairs) // (pairs * r))

    sets = fit_sets(fin)
    if sets < 3 and fin > 5:
        fin = max(5, int(minutes - 5 - main_time - 2 * pairs - 3 * pairs * r))
        sets = fit_sets(fin)
    if sets < 3 and pairs > 2:
        pairs -= 1
        sets = fit_sets(fin)
    sets = max(2, min(MAXSETS[goal], sets))
    total = 5 + main_time + pairs * (sets * r + 2) + fin
    spare = minutes - total
    if goal in ("lose", "tone", "fit") and spare >= 3:
        add = min(int(spare), 20 - fin) if fin < 20 else 0
        fin += max(0, add)
        total += max(0, add)
    return {"circuit": False, "main": main, "main_time": main_time, "pairs": pairs, "sets": sets,
            "finisher": fin, "slots": (1 if main else 0) + pairs * 2, "minutes": int(round(total)),
            "spare": int(minutes - total)}


def finisher(minutes, have, flags, names, goal, level=1):
    if not minutes:
        return None
    if "cardio" in have:
        what = "Bike or rower" if ("knee" in flags or "hip" in flags) else "Bike, rower or treadmill"
        if goal == "fit" and minutes >= 15:
            return "%s, %d min: steady, at a pace where you can talk but not sing" % (what, minutes)
        return "%s, %d min: 30 s hard, 60 s easy, again and again" % (what, minutes)
    if "kettlebell" in have and "back" not in flags and goal != "fit" and level >= 1 and not any("swing" in n for n in names):
        if minutes <= 12:
            return "Kettlebell swings, %d min: 15 swings at the top of every minute, rest the remainder" % minutes
        return ("Kettlebell swings, 10 min: 15 swings at the top of every minute. Then a brisk walk, %d min"
                % (minutes - 10))
    if goal == "fit" and minutes >= 12:
        return "Brisk walk, %d min: at a pace where you can talk but not sing" % minutes
    moves = ["fast march in place", "glute bridges" if ("knee" in flags or "hip" in flags) else "squats to a chair",
             "shadow boxing", "dead bug" if ("wrist" in flags or "shoulder" in flags) else "plank"]
    spare = ["dead bug", "standing knee drives", "glute bridges", "wall push-ups", "step jacks"]
    for i, m in enumerate(moves):
        if any(n and n in m for n in names):  # a move they said to leave out
            swap = [x for x in spare if x not in moves and not any(n and n in x for n in names)]
            moves[i] = swap[0] if swap else None
    moves = [m for m in moves if m]
    return "Low-impact circuit, %d min: 40 s on, 20 s off, cycling through %s" % (minutes, ", ".join(moves))


def rep_text(e, goal, sets):
    reps = e["spec"] or REPS[goal]
    if e["uni"] and "each" not in reps:
        reps += " each side"
    return "%d x %s" % (sets, reps)


def build_day(name, have, flags, names, level, goal, minutes):
    day = {"name": name, "blocks": []}
    if name == "Conditioning and core":
        cond_goal = "lose" if goal in ("lose", "tone") else "fit"
        cond = finisher(max(10, minutes - 15), have, flags, names, cond_goal, level)
        day["blocks"].append({"label": "Cardio", "kind": "finisher", "text": cond})
        used = set()
        for i in range(3):
            e = pick("core", i, have, flags, names, level, goal, used)
            if e:
                used.add(e["name"])
                day["blocks"].append({"label": "C%d" % (i + 1), "kind": "lift", "ex": e, "dose": rep_text(e, goal, 3), "rest": "30 s"})
        day["minutes"] = minutes
        return day
    sc = scheme(minutes, goal)
    used, picks, main_pattern, main_dose = set(), [], None, None
    if not sc["circuit"] and sc["main"]:
        order = [STRENGTH_MAIN[name]] + [x for x in ("squat", "hinge", "hpush", "vpush", "hpull", "vpull") if x != STRENGTH_MAIN[name]]
        for pat in order:
            e = pick(pat, 0, have, flags, names, level, goal, used, main=True)
            if e and any(req for req in e["needs"]):
                barbell = any("barbell" in req for req in e["needs"])
                main_pattern = pat
                main_dose = sc["main"] if barbell else sc["main"].replace("x 5", "x 6-8")
                used.add(e["name"])
                picks.append(e)
                break
        if not picks:  # nothing heavy to lift: train it like muscle, with more reps
            sc = scheme(minutes, "muscle")
    for slot in TEMPLATES[name]:
        if len(picks) >= sc["slots"]:
            break
        pattern, var = slot.split(":")
        if pattern == main_pattern:
            continue
        e = pick(pattern, int(var), have, flags, names, level, goal, used)
        if e:
            used.add(e["name"])
            picks.append(e)
    day["minutes"] = sc["minutes"]
    if sc["circuit"]:
        for i, e in enumerate(picks):
            reps = rep_text(e, goal, 1).split(" x ", 1)[1]
            day["blocks"].append({"label": str(i + 1), "kind": "lift", "ex": e, "dose": reps, "rest": "-"})
        day["how"] = "Circuit: do 1 to %d back to back, rest 60-90 s, repeat. %d rounds." % (len(picks), sc["rounds"])
        return day
    i = 0
    if main_dose and picks:
        day["blocks"].append({"label": "A", "kind": "lift", "ex": picks[0], "dose": main_dose, "rest": "2-3 min"})
        i = 1
    letters = "BCD" if main_dose else "ABC"
    for p in range(sc["pairs"]):
        pair = picks[i:i + 2]
        i += 2
        for j, e in enumerate(pair):
            rest = "-" if j == 0 and len(pair) == 2 else REST[goal]
            day["blocks"].append({"label": "%s%d" % (letters[p], j + 1), "kind": "lift", "ex": e,
                                  "dose": rep_text(e, goal, sc["sets"]), "rest": rest})
    first_pair = letters[0]
    day["how"] = ("Pairs: do %s1 then %s2 back to back, rest, and repeat until the sets are done. Then the next pair."
                  % (first_pair, first_pair))
    fin = finisher(sc["finisher"], have, flags, names, goal, level)
    if fin:
        day["blocks"].append({"label": "Finish", "kind": "finisher", "text": fin})
    elif sc.get("spare", 0) >= 8:
        day["blocks"].append({"label": "Spare", "kind": "finisher",
                              "text": "%d min left: easy cardio or stretching, if you want it" % sc["spare"]})
    return day


def lift_line(b, with_cues=False):
    e = b["ex"]
    line = "%-6s %-32s %-22s %s" % (b["label"], e["name"], b["dose"], ("rest " + b["rest"]) if b["rest"] != "-" else "")
    if with_cues:
        line += "\n       How: %s.\n       Easier: %s. Harder: %s." % (e["cue"], e["easier"], e["harder"])
    return line


def main():
    ap = argparse.ArgumentParser(description="Build a 90-day workout plan.")
    ap.add_argument("--goal", required=True, help="lose fat, tone up, build muscle, get stronger, get fit")
    ap.add_argument("--equipment", default="none", help='what they have: "gym", "dumbbells, bench", "bands", "none"')
    ap.add_argument("--days", default="3", help='"mon,wed,fri" or a number')
    ap.add_argument("--minutes", type=int, default=45)
    ap.add_argument("--time", default="", help='usual start time: "6:30am", "18:00", "lunch"')
    ap.add_argument("--level", default="new", help="new, some, experienced")
    ap.add_argument("--avoid", default="", help='sore spots or moves to skip: "left knee, burpees"')
    ap.add_argument("--start", default="", help="first day (YYYY-MM-DD); default next Monday")
    ap.add_argument("--units", default="kg", choices=["kg", "lb"])
    ap.add_argument("--out", default=HOME, help="where plan.md and plan.json go")
    a = ap.parse_args()

    goal = parse_goal(a.goal)
    have = parse_equipment(a.equipment)
    flags, names, shown = parse_avoid(a.avoid)
    level = LEVELS.get(a.level.lower().split()[0] if a.level else "new", None)
    if level is None:
        level = 0 if re.search(r"new|begin|never|first", a.level.lower()) else 2 if re.search(r"year|advanc|experi", a.level.lower()) else 1
    days, asked = parse_days(a.days)
    if not days:
        sys.exit("Couldn't read the days. Pass --days mon,wed,fri or --days 3.")
    notes = []
    if asked >= 7 or len(days) > 6:
        days = days[:6]
        notes.append("Capped at 6 workouts a week: the 7th day is a walk or a rest. Muscles grow on rest days.")
    minutes = max(15, min(120, a.minutes))
    hhmm = parse_time(a.time)
    split = SPLITS[len(days)]
    if len(days) <= 3:
        for x, y in zip(days, days[1:] + [days[0] + 7]):
            if y - x == 1 and len(days) > 1:
                notes.append("%s and %s are back to back, so the same muscles work 2 days running. "
                             "Mon/Wed/Fri style spacing is better; keep the second one easy if you can't move it."
                             % (LONG[x % 7], LONG[y % 7]))
                break
    if minutes < 20:
        notes.append("Under 20 minutes is fine to start. Add 5 minutes every couple of weeks if you can.")

    today = date.today()
    if a.start:
        start = datetime.strptime(a.start, "%Y-%m-%d").date()
    else:
        start = today + timedelta(days=(7 - today.weekday()) % 7 or 7)
    week1 = start - timedelta(days=start.weekday())
    day90 = start + timedelta(days=89)

    plan_days = []
    for wd, name in zip(days, split):
        d = build_day(name, have, flags, names, level, goal, minutes)
        d["weekday"] = wd
        plan_days.append(d)

    gear = ", ".join(GEAR_NAMES.get(g, g) for g in sorted(have)) if have else "no equipment"
    if have >= ALL_GYM:
        gear = "full gym"
    head = "%s · %d day%s a week · %d min · %s · %s" % (
        GOAL_NAMES[goal], len(days), "" if len(days) == 1 else "s", minutes, gear,
        {0: "new to this", 1: "some experience", 2: "experienced"}[level])
    out = ["YOUR PLAN   " + head]
    for i, d in enumerate(plan_days):
        when = (" " + fmt_time(hhmm)) if hhmm else ""
        out.append(("WEEK        " if i == 0 else "            ") + "%s%s  %s (about %d min)" % (DAYS[d["weekday"]], when, d["name"], d["minutes"]))
    out.append("STARTS      %s · 13 weeks · day 90 is %s" % (fmt_date(start), fmt_date(day90)))
    lw = [week1 + timedelta(weeks=w - 1) for w in LIGHT_WEEKS]
    out.append("LIGHTER     Weeks 4, 8 and 12 (from %s): half the sets, same weights" % ", ".join(fmt_date(x) for x in lw))
    if flags:
        out.append("AVOIDING    moves that load your %s" % " or ".join(sorted(flags)))
    if shown:
        out.append("LEFT OUT    " + ", ".join(shown))
    for n in notes:
        out.append("NOTE        " + n)

    md = ["# Your 90-day plan", "", "**%s**" % head, "",
          "Starts %s. Day 90 is %s. Lighter weeks: 4, 8 and 12." % (fmt_date(start), fmt_date(day90)), ""]
    md.append("## Your week\n")
    for d in plan_days:
        md.append("- **%s%s:** %s (about %d min)" % (LONG[d["weekday"]], (" at " + fmt_time(hhmm)) if hhmm else "", d["name"], d["minutes"]))
    md.append("- **Every other day:** walk. Rest days are when you get stronger.\n")

    for d in plan_days:
        out.append("")
        out.append("%s (%s) · about %d min" % (d["name"].upper(), DAYS[d["weekday"]], d["minutes"]))
        out.append("Warm up  5 min easy cardio, then a light set of the first move")
        md.append("## %s (%s, about %d min)\n" % (d["name"], LONG[d["weekday"]], d["minutes"]))
        md.append("Warm up: 5 minutes of easy cardio, then a light set of the first move.\n")
        if d.get("how"):
            out.append(d["how"])
            md.append(d["how"] + "\n")
        md.append("| | Exercise | Sets x reps | Rest | How | Easier / harder |")
        md.append("|---|---|---|---|---|---|")
        lines = []
        for b in d["blocks"]:
            if b["kind"] == "finisher":
                out.append("%-8s %s" % (b["label"], b["text"]))
                lines.append("%s: %s" % (b["label"], b["text"]))
                continue
            e = b["ex"]
            out.append(lift_line(b))
            md.append("| %s | %s | %s | %s | %s | %s / %s |" % (b["label"], e["name"], b["dose"], "" if b["rest"] == "-" else b["rest"], e["cue"], e["easier"], e["harder"]))
            lines.append("%s %s: %s (%s)" % (b["label"], e["name"], b["dose"], e["cue"]))
        fins = [b for b in d["blocks"] if b["kind"] == "finisher"]
        if fins:
            md.append("\n**%s:** %s" % (fins[0]["label"], fins[0]["text"]))
        md.append("")
        d["lines"] = lines

    jump = "2.5 kg" if a.units == "kg" else "5 lb"
    small = "1-2 kg" if a.units == "kg" else "2.5-5 lb"
    rules = [
        ("Pick weights you could lift 2 more times at the end of each set. Write them down." if have else
         "Pick the version (easier or harder) where the last 2 reps are hard but clean."),
        "Hit the top of the reps on every set? Next time add the smallest jump: about %s for legs, %s for upper body. Bodyweight moves: add reps, then switch to the harder version." % (jump, small),
        "Lighter weeks (4, 8, 12): half the sets, same weights. You come back stronger.",
        "Something hurts (sharp, not just hard work)? Stop that move and use the easier version. If it keeps hurting, see a physio or doctor.",
    ]
    if level == 0:
        counts = sorted({int(m.group(1)) for d in plan_days for blk in d["blocks"] if blk["kind"] != "finisher"
                         for m in [re.match(r"(\d+) x", blk.get("dose", ""))] if m})
        if minutes < 26:
            rules.insert(0, "Weeks 1 and 2: do one round fewer than written while you learn the moves.")
        elif len(counts) == 1 and counts[0] > 1:
            rules.insert(0, "Weeks 1 and 2: do %d sets instead of %d while you learn the moves." % (counts[0] - 1, counts[0]))
        else:
            rules.insert(0, "Weeks 1 and 2: do one set fewer than written while you learn the moves.")
    if goal in ("lose", "tone", "fit"):
        rules.append("Steps: add 500 a day each week until you're at 10,000. Walks on rest days count.")
    if goal == "strength":
        rules.append("Main lift (A): rest 2-3 minutes. When all 5 reps on every set move well, add weight next time.")
    out.append("")
    out.append("HOW TO PROGRESS")
    out += ["- " + r for r in rules]
    md.append("## How to progress\n")
    md += ["- " + r for r in rules]
    md.append("\n## The 13 weeks\n")
    phases = [("1-3", "Build: add a rep or a little weight each week."), ("4", "Lighter: half the sets."),
              ("5-7", "Build."), ("8", "Lighter."), ("9-11", "Build: beat your week-1 numbers."),
              ("12", "Lighter."), ("13", "Check-in: redo your first workout and see how far you've come. Day 90: same photo, same spot, same light. Weigh in and measure your waist.")]
    for wk, txt in phases:
        first = int(wk.split("-")[0])
        md.append("- **Week %s** (from %s): %s" % (wk, fmt_date(week1 + timedelta(weeks=first - 1)), txt))
    md.append("\nNot medical advice. If you have a heart condition, are pregnant, or have had recent surgery or an injury, check with your doctor before you start.")

    os.makedirs(a.out, exist_ok=True)
    plan_json = {
        "made": today.isoformat(), "goal": goal, "goal_name": GOAL_NAMES[goal], "level": level,
        "equipment": sorted(have), "avoid": sorted(flags) + shown, "minutes": minutes, "time": hhmm,
        "units": a.units, "start": start.isoformat(), "week1": week1.isoformat(), "weeks": WEEKS,
        "light_weeks": LIGHT_WEEKS, "day90": day90.isoformat(),
        "days": [{"weekday": DAYS[d["weekday"]], "name": d["name"], "minutes": d["minutes"], "lines": d["lines"]} for d in plan_days],
        "rules": rules,
    }
    with open(os.path.join(a.out, "plan.json"), "w") as f:
        json.dump(plan_json, f, indent=2)
    with open(os.path.join(a.out, "plan.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    out.append("")
    out.append("SAVED       %s and plan.json" % os.path.join(a.out, "plan.md").replace(os.path.expanduser("~"), "~"))
    print("\n".join(x.rstrip() for x in out))


if __name__ == "__main__":
    main()
