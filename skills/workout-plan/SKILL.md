---
name: workout-plan
description: "Build a 90-day workout plan around the user's goal, the equipment they actually have, the days and minutes they can train, and anything that hurts: every exercise with sets, reps, rest, how to do it, and an easier and a harder version, plus lighter weeks and how to progress. Use for /workout-plan, \"build me a workout plan\", \"I want to lose weight / build muscle / get stronger\", \"I only have dumbbells\", \"home workout\", \"gym program\", \"I have 30 minutes\"."
argument-hint: "[your goal, your equipment, and the days you can train]"
---

# /workout-plan

A good trainer does three things before writing a single exercise: finds out what you want, what
you've got, and what hurts. Then they write a plan you can actually do on a Tuesday when you're
tired. This skill does the same: 13 weeks, built around the user's goal, gear, days and body.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/plan.py" --goal "lose fat" --equipment "dumbbells, bench" \
  --days "mon wed fri" --minutes 30 --time 6:30am --level new --avoid "left knee"
```

If `${CLAUDE_SKILL_DIR}` isn't filled in, the folder is `~/.claude/skills/workout-plan/`. Python 3,
nothing else. It saves `plan.md` (the full plan to read and print) and `plan.json` (for
`/workout-calendar`, `/meal-plan` and `/body-forecast`) in `~/.claude/personal-trainer/`.

## Ask first, in one message

Read `~/.claude/personal-trainer/profile.md` first: anything already there, don't ask again. Then
ask only what's missing, all together, short:

1. **Goal:** lose fat, tone up, build muscle, get stronger, or just get fit.
2. **Equipment:** a gym, or exactly what's at home (dumbbells, a bench, a kettlebell, bands, a
   pull-up bar, a bike or treadmill, nothing).
3. **Days and time:** which days, how many minutes, and roughly when ("Mon Wed Fri, 30 min, 6:30
   am").
4. **Experience:** new to lifting, some, or years of it.
5. **Anything that hurts,** or a move they hate (bad knee, sore lower back, "no burpees").

If they've already said it in their message, use it. If they say "just make me something", use 3
days, 45 minutes, whatever they have at home, and say what you assumed.

Save their answers to `~/.claude/personal-trainer/profile.md` (goal, equipment, days, time,
level, sore spots, units) so the other skills don't ask again.

**Stop and point to a doctor instead** if they mention chest pain, fainting, a heart condition,
being pregnant, or surgery or an injury in the last few months. Say a doctor or physio should
clear them first; the plan can come after. A spot that only aches on certain moves (a knee on
deep squats, a shoulder on overhead presses) isn't a stop: pass it as `--avoid` and work around it.

## Run it and check it

Map their words to the flags (`--level new|some|experienced`, `--units lb` for pounds), run the
tool, then read the panel before you hand it back:

- Every exercise is something they can do with what they said they have.
- Nothing loads a sore spot. The tool swaps the obvious ones (squats for a bad knee, overhead
  presses for a bad shoulder). If the user named a specific move that hurts, check it isn't in
  there.
- The minutes on each day roughly match what they asked for. The tool writes `NOTE` lines when
  something doesn't fit, like back-to-back days for the same muscles: pass those on.
- Explain each swap for a sore spot in one line. For a knee, "Squat to a bench" is the
  knee-friendly squat on purpose: a seat at a height that doesn't hurt keeps the legs strong
  without the deep bend. If even that aches, it's the hip thrust or glute bridge instead.

## What to hand back

The tool's panel, as it prints it, starting:

```
YOUR PLAN   Lose fat · 3 days a week · 30 min · bench, dumbbells · new to this
WEEK        Mon 6:30 am  Full body A (about 30 min)
            Wed 6:30 am  Full body B (about 30 min)
            Fri 6:30 am  Full body C (about 30 min)
STARTS      Mon Dec 21 · 13 weeks · day 90 is Sat Mar 20
LIGHTER     Weeks 4, 8 and 12 (from Mon Jan 11, Mon Feb 8, Mon Mar 8): half the sets, same weights
AVOIDING    moves that load your knee

FULL BODY A (Mon) · about 30 min
Warm up  5 min easy cardio, then a light set of the first move
A1     Squat to a bench                 3 x 10-15
A2     Dumbbell bench press             3 x 10-15              rest 45-60 s
...
```

then the other days and the progression rules. Show it in a code block so the columns line up. After the panel, in plain words:

1. **How to pick the weight:** the last 2 reps of every set should be hard but clean. Too easy,
   go up next time; form breaks, go down.
2. **The full plan is saved** in `plan.md`, with how to do each move and the easier and harder
   versions.
3. **What's next:** `/meal-plan` for the food side, `/workout-calendar` to put it all in their
   calendar, `/form-check` with a photo of any lift they're unsure about.

If they named a number ("lose 10 kg"), add one honest line on pace: a safe rate is about 0.5 to 1%
of body weight a week, so it usually takes longer than people hope, and the food does more of it
than the workouts. `/body-forecast` shows their own 90 days.

## Changing it

When they want a change ("no lunges", "Tuesdays instead", "only 20 minutes now", "I joined a
gym"), update the profile and run the tool again with the change. Don't edit the plan by hand:
the calendar and the forecast read `plan.json`.

## The fine print to keep

Not medical advice. If something hurts (sharp pain, not effort), stop that move and swap it for
the easier version; if it keeps hurting, see a doctor or physio. Every exercise has an easier
version: there's always a way to do something today.

## The gate

The plan is saved locally; nothing goes anywhere. The last line of every run is the question:
**want to change anything, or should I put it in your calendar?**
